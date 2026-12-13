"""Story 1.2 — Every guide becomes cited sections (P2–P7).

Run after `python3 -m kb build` (P1 and guides):
    python3 -m unittest tests.test_guides -v

Expected values are read from the raw PDFs with poppler directly (outline, pdfinfo) and
from toc.htm, so the build's reading and the test's reading check each other. The fixture
builds use a temp raw dir holding only P7 (146 pages, the smallest guide).
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from kb.build import pdf_sections as ps
from kb.build.guides import GUIDES
from kb.build.report import entry_for
from kb.paths import AREAS, DATABASES, PUBLIC_INDEX, PUBLIC_RAW, PUBLIC_WORK, REPO
from kb.query.show import show
from kb.query.sql import run_sql

DB = DATABASES["pub_guides"][0]
P1_DB = DATABASES["pub_model"][0]
REPORT = PUBLIC_INDEX / "build-report.json"
QUEUE = PUBLIC_WORK / "ai-queue.jsonl"
BY_DOC = {g.doc_id: g for g in GUIDES}
P7 = BY_DOC["p7-fahex"]


def q(sql: str) -> list[tuple]:
    cols, rows, truncated = run_sql(sql, max_rows=10**7)
    return rows


def kb_cli(*args: str) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, "-m", "kb", *args], cwd=REPO, capture_output=True,
                          text=True, timeout=900)
    return proc.returncode, proc.stdout, proc.stderr


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pdf_path(doc_id: str) -> Path:
    g = BY_DOC[doc_id]
    return PUBLIC_RAW / g.folder / g.file


def outline_titles(doc_id: str) -> list[tuple[str, int]]:
    """(title, page) of every bookmark in document order, read with a regex (not the build)."""
    out = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "-q", "-f", "1", "-l", "1",
                          str(pdf_path(doc_id))], capture_output=True, text=True).stdout
    return [(re.sub(r"\s+", " ", html.unescape(t)).strip(), int(p))
            for p, t in re.findall(r'<item page="(\d+)">(.*?)</item>', out, re.S)]


def pdfinfo_pages(path: Path) -> int:
    out = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", out, re.M).group(1))


def anchors_in_order(titles: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for t in titles:
        base = "-".join(re.findall(r"[a-z0-9]+", t.lower())) or "untitled"
        seen[base] = seen.get(base, 0) + 1
        out.append(base if seen[base] == 1 else f"{base}-{seen[base]}")
    return out


def section(sid: str) -> dict:
    cols, rows, _ = run_sql(f"SELECT * FROM pub_guides.sections WHERE section_id = "
                            f"'{sid}' ORDER BY section_id")
    assert len(rows) == 1, sid
    return dict(zip(cols, rows[0]))


class BuiltDBTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DB.exists() or not REPORT.exists() or not QUEUE.exists():
            raise RuntimeError("no guides database: run `python3 -m kb build --source guides`")
        cls.report = entry_for(json.loads(REPORT.read_text(encoding="utf-8")),
                               "public-guides.db")
        cls.queue = [json.loads(l) for l in QUEUE.read_text(encoding="utf-8").splitlines()]


# ------------------------------------------------------------------------------ CAP-3 sections


class TestSections(BuiltDBTest):
    def test_bookmark_section_source_keys(self):
        s = section("p2-fahdl#source-keys")
        self.assertEqual(s["heading_path"],
                         "HCM Data Loader > Introduction to HCM Data Loader > Source Keys")
        marks = outline_titles("p2-fahdl")
        k = [t for t, _ in marks].index("Source Keys")
        self.assertEqual(s["page_from"], marks[k][1])
        self.assertGreaterEqual(s["page_to"], s["page_from"])
        self.assertTrue(s["text"].startswith("Source Keys\n"))
        nxt = marks[k + 1][0]  # text runs to the next bookmark only
        self.assertNotIn("\n" + nxt + "\n", "\n" + s["text"] + "\n")
        self.assertIn(nxt, section("p2-fahdl#" + anchors_in_order([t for t, _ in marks])[k + 1])
                      ["text"].split("\n")[0])
        self.assertEqual((s["method"], s["zone"], s["area"]), ("parsed", "public", "other"))

    def test_same_page_bookmarks_lose_and_duplicate_nothing(self):
        """P7: sections in outline order hold exactly the page text, in order."""
        titles = [t for t, _ in outline_titles("p7-fahex")]
        anchors = anchors_in_order(titles)
        rows = dict(q("SELECT anchor, text FROM pub_guides.sections WHERE doc_id = 'p7-fahex' "
                      "ORDER BY section_id"))
        self.assertEqual(sorted(rows), sorted(anchors))
        from_sections = [l for a in anchors for l in rows[a].split("\n") if l]
        pdf = pdf_path("p7-fahex")
        raw = ps.read_layout_pages(pdf, pdfinfo_pages(pdf))
        from_pages = [l for t in raw for l in ps.strip_page(t, "fusion", P7.head).lines if l]
        self.assertEqual(from_sections, from_pages)
        same = q("SELECT anchor, text FROM pub_guides.sections WHERE doc_id = 'p7-fahex' AND "
                 "page_from = 44 ORDER BY section_id")
        self.assertEqual(len(same), 3)
        for anchor, text in same:
            title = titles[anchors.index(anchor)]
            self.assertEqual(text.split("\n")[0], title)

    def test_parent_holds_only_text_before_first_child(self):
        parent = section("p2-fahdl#introduction-to-hcm-data-loader")
        child = section("p2-fahdl#overview-of-hcm-data-loader")
        self.assertTrue(parent["text"].startswith("1 Introduction to HCM Data Loader"))
        self.assertNotIn("Overview of HCM Data Loader", parent["text"])
        self.assertLessEqual(parent["page_to"], child["page_from"])
        self.assertTrue(child["text"].startswith("Overview of HCM Data Loader"))

    def test_repeated_title(self):
        rows = q("SELECT anchor, page_from FROM pub_guides.sections WHERE doc_id = 'p2-fahdl' "
                 "AND title = 'HCM Spreadsheet Data Loader Templates' ORDER BY section_id")
        self.assertEqual([r[0] for r in rows], ["hcm-spreadsheet-data-loader-templates",
                                                "hcm-spreadsheet-data-loader-templates-2"])
        self.assertLessEqual(rows[0][1], rows[1][1])
        # anchors follow the outline order for every guide with an outline
        for g in GUIDES:
            if g.family == "p6":
                continue
            # an untitled bookmark with no text of its own gets no section (e59059 p. 729)
            expected = sorted(a for a in anchors_in_order([t for t, _ in outline_titles(g.doc_id)])
                              if not (g.doc_id == "p5-e59059" and a == "untitled"))
            got = [r[0] for r in q(f"SELECT anchor FROM pub_guides.sections WHERE doc_id = "
                                   f"'{g.doc_id}' ORDER BY anchor")]
            self.assertEqual(got, expected, g.doc_id)

    def test_no_book_title_as_section_text(self):
        self.assertEqual(q("SELECT count(*) FROM pub_guides.sections WHERE section_id = "
                           "'p5-e59059#untitled'"), [(0,)])
        (n,), = q("SELECT count(*) FROM pub_guides.sections s JOIN pub_guides.documents d ON "
                  "d.doc_id = s.doc_id WHERE s.text = d.title AND s.title <> d.title")
        self.assertEqual(n, 0)

    def test_every_row_carries_citation_and_area(self):
        allowed = set(tomllib.loads(AREAS.read_text(encoding="utf-8"))["areas"])
        for t in ("sections", "hdl_examples"):
            (bad,), = q(f"SELECT count(*) FROM pub_guides.{t} WHERE section_id IS NULL OR "
                        f"method <> 'parsed' OR zone <> 'public' OR area IS NULL")
            self.assertEqual(bad, 0, t)
            areas = {r[0] for r in q(f"SELECT DISTINCT area FROM pub_guides.{t} ORDER BY area")}
            self.assertLessEqual(areas, allowed, t)
        (orphans,), = q("SELECT count(*) FROM pub_guides.hdl_examples h WHERE NOT EXISTS "
                        "(SELECT 1 FROM pub_guides.sections s WHERE s.section_id = h.section_id)")
        self.assertEqual(orphans, 0)

    def test_area_chapter_rule_and_default(self):
        self.assertEqual(section("p3-fahbo#loading-payroll-relationships")["area"], "payroll")
        self.assertEqual(section("p3-fahbo#loading-workers")["area"], "core-hr")  # default
        self.assertEqual(section("p5-e59055#leave-and-absence-management")["area"], "absence")
        (n,), = q("SELECT count(*) FROM pub_guides.sections WHERE doc_id = 'p3-fahbo' AND "
                  "heading_path LIKE 'HCM Data Loading Business Objects > Loading Benefits "
                  "Objects%' AND area <> 'benefits'")
        self.assertEqual(n, 0)


class TestP6(BuiltDBTest):
    def toc(self) -> list[tuple[int, str]]:
        src = (PUBLIC_RAW / BY_DOC["p6-e20378"].folder / "e20378/toc.htm").read_text(
            encoding="utf-8", errors="replace")
        found = re.findall(r'<A HREF="[^"]+">(\d+) ([^<]+)</a>', src, re.I)
        return [(int(n), re.sub(r"\s+", " ", t).strip()) for n, t in found]

    def test_chapters_match_toc_htm(self):
        toc = self.toc()
        self.assertEqual(len(toc), 22)
        rows = q("SELECT title, heading_path FROM pub_guides.sections WHERE doc_id = 'p6-e20378'"
                 " ORDER BY section_id")
        chapters = {t for t, hp in rows if hp.count(" > ") == 1}
        for _no, title in toc:
            self.assertIn(title, chapters)
        self.assertEqual(self.report_source("p6-e20378")["counts"]["queued"], 0)

    def report_source(self, doc_id: str) -> dict:
        return [s for s in self.report["sources"] if s["doc_id"] == doc_id][0]

    def test_contents_entry_section(self):
        s = section("p6-e20378#mapping-oracle-e-business-suite-hrms-data-for-hcm-coexistence-"
                    "explained")
        self.assertEqual(s["heading_path"],
                         "Oracle Fusion Applications Coexistence for HCM Implementation Guide > "
                         "Define Data Mapping for Coexistence > Mapping Oracle E-Business Suite "
                         "HRMS Data for HCM Coexistence: Explained")
        self.assertEqual(" ".join(s["text"].split("\n")[:2]),  # heading wrapped on the page
                         "Mapping Oracle E-Business Suite HRMS Data for HCM Coexistence: Explained")
        # Contents says 10-3: the physical page printing footer label 10-3
        pdf = pdf_path("p6-e20378")
        out = subprocess.run(["pdftotext", "-layout", "-f", str(s["page_from"]), "-l",
                              str(s["page_from"]), str(pdf), "-"], capture_output=True,
                             text=True).stdout
        self.assertRegex(out.strip().splitlines()[-1], r"\b10-3$")

    def test_toc_mismatch_queues_chapter_pages(self):
        g = BY_DOC["p6-e20378"]
        pdf = pdf_path(g.doc_id)
        pages = [ps.strip_page(t, "p6") for t in ps.read_layout_pages(pdf, pdfinfo_pages(pdf))]
        toc = [(n, "Something Else" if n == 8 else t) for n, t in self.toc()]
        marks, mismatched, notes = ps.p6_outline(pages, book_title=g.title, contents=g.contents,
                                                 toc=toc)
        self.assertEqual(sorted(mismatched), [8])
        first, last = mismatched[8]["pages"]
        per_page = [m for m in marks if m.chapter == "Define Lookups"]
        self.assertEqual([m.page for m in per_page], list(range(first, last + 1)))
        self.assertTrue(all(m.title == f"Define Lookups (page {m.page})" for m in per_page))
        self.assertTrue(any("toc.htm has 'Something Else'" in n for n in notes))
        with self.assertRaisesRegex(ps.PdfError, "toc.htm chapter 23 'Extra' not in the printed"):
            ps.p6_outline(pages, book_title=g.title, contents=g.contents,
                          toc=self.toc() + [(23, "Extra")])
        no_label = [ps.PageText(lines=p.lines, label=None if p.label == "8-1" else p.label)
                    for p in pages]
        with self.assertRaisesRegex(ps.PdfError, "chapter 8 'Define Lookups': no page labelled"):
            ps.p6_outline(no_label, book_title=g.title, contents=g.contents, toc=self.toc())


# ------------------------------------------------------------------------------ queue + report


class TestQueueAndReport(BuiltDBTest):
    def test_heading_not_found_is_queued(self):
        s = section("p5-e59055#interim-coverage-advanced-benefits")
        jobs = [j for j in self.queue if j["section_id"] == s["section_id"]]
        self.assertEqual([j["kind"] for j in jobs], ["section-start"])
        self.assertEqual(jobs[0]["page"], s["page_from"])
        self.assertEqual(s["page_from"], 668)
        starts = sum(1 for j in self.queue if j["kind"] == "section-start")
        self.assertEqual(starts, sum(x["section_start_jobs"] for x in self.report["sources"]))
        self.assertGreater(starts, 0)

    def test_e59061_kept_and_every_page_queued(self):
        rows = q("SELECT count(*) FROM pub_guides.sections WHERE doc_id = 'p5-e59061'")
        self.assertEqual(rows, [(len(outline_titles("p5-e59061")),)])
        self.assertEqual(rows, [(4,)])
        jobs = [j for j in self.queue if j["doc_id"] == "p5-e59061"]
        self.assertEqual(sorted(j["page"] for j in jobs), list(range(1, 265)))
        self.assertEqual({j["kind"] for j in jobs}, {"section-split"})
        self.assertTrue(all(j["section_id"].startswith("p5-e59061#") for j in jobs))
        # the job names the section holding the page top (two sections start on page 15)
        by_page = {j["page"]: j["section_id"] for j in jobs}
        self.assertEqual(by_page[15], "p5-e59061#window-navigation-and-reports")
        self.assertEqual(by_page[16], "p5-e59061#window-navigation-and-reports-2")
        src = [s for s in self.report["sources"] if s["doc_id"] == "p5-e59061"][0]
        self.assertEqual(src["counts"]["queued"], 264)
        # still searchable
        hits = q("SELECT s.section_id FROM pub_guides.sections s JOIN pub_guides.sections_fts f "
                 "ON f.rowid = s.section_no WHERE sections_fts MATCH 'navigation' AND "
                 "s.doc_id = 'p5-e59061' ORDER BY s.section_id")
        self.assertTrue(hits)

    def test_every_page_of_13_pdfs_accounted_for(self):
        self.assertEqual(self.report["status"], "ok")
        srcs = self.report["sources"]
        self.assertEqual(sorted(s["doc_id"] for s in srcs), sorted(BY_DOC))
        for s in srcs:
            c = s["counts"]
            expected = pdfinfo_pages(REPO / s["raw"])
            self.assertEqual(c["pdfinfo_pages"], expected, s["doc_id"])
            self.assertEqual(c["in_sections"] + c["blank"] + c["queued"], expected, s["doc_id"])
            self.assertEqual(c["total"], expected, s["doc_id"])
            self.assertEqual(s["failures"], [], s["doc_id"])
        self.assertEqual(sum(s["counts"]["total"] for s in srcs), 6582)
        md = (PUBLIC_INDEX / "build-report.md").read_text(encoding="utf-8")
        self.assertIn("## public-guides.db", md)
        self.assertIn("## public-fusion-model.db", md)  # the other database's entry is kept
        self.assertIn("| **6,582** |", md)

    def test_queue_sorted_and_counted(self):
        keys = [(j["doc_id"], j["page"], j["kind"], j["section_id"] or "") for j in self.queue]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(self.queue), self.report["ai_queue"])
        for j in self.queue:
            self.assertEqual(set(j), {"source", "doc_id", "file", "page", "kind", "section_id",
                                      "why", "job_id", "tier"})

    def test_database_size(self):
        self.assertLessEqual(DB.stat().st_size, 45_000_000)


# ------------------------------------------------------------------------------ HDL examples


class TestHDL(BuiltDBTest):
    def test_wrapped_metadata_and_merge_lines(self):
        rows = q("SELECT position, object, line_kind, line_text, area FROM pub_guides.hdl_examples "
                 "WHERE section_id = 'p3-fahbo#example-of-adding-an-assignment-with-a-shared-"
                 "employment-contract' ORDER BY position")
        self.assertEqual(rows[0][:4], (1, "Worker", "METADATA",
                         "METADATA|Worker|PersonNumber|DateOfBirth|StartDate|EffectiveStartDate|"
                         "EffectiveEndDate|ActionCode|SourceSystemId|SourceSystemOwner"))
        self.assertEqual(rows[1][:4], (2, "Worker", "MERGE",
                         "MERGE|Worker|202001001_DB08|1953/11/01|2020/01/01|2020/01/01|"
                         "4712/12/31|ADD_ASSIGN|PERSON_202001001_DB08|VISION"))
        self.assertEqual(rows[0][4], "core-hr")
        self.assertEqual(rows[0][3].count("|"), rows[1][3].count("|"))

    def test_data_line_wrapped_at_space_in_last_field(self):
        rows = q("SELECT line_text FROM pub_guides.hdl_examples WHERE section_id = "
                 "'p3-fahbo#example-of-creating-earnings-element-for-payroll' AND position = 15")
        self.assertTrue(rows[0][0].startswith("MERGE|PayrollElementQuestionnaire|Base Salary|"))
        self.assertIn("|Prorate this earning across all periods during which it was earned,",
                      rows[0][0])

    def test_line_rejoined_over_page_break(self):
        sid = "p3-fahbo#example-of-loading-a-tax-reporting-unit-for-a-worker"
        s = section(sid)
        self.assertLessEqual(s["page_from"], 110)
        self.assertGreaterEqual(s["page_to"], 111)
        rows = q(f"SELECT line_text FROM pub_guides.hdl_examples WHERE section_id = '{sid}' AND "
                 f"line_kind = 'METADATA' AND object = 'WorkTerms' AND line_text LIKE "
                 f"'%|AssignmentNumber|AssignmentName|%' ORDER BY position")
        self.assertEqual(len(rows), 1)
        text = rows[0][0]
        self.assertIn("|AssignmentNumber|AssignmentName|", text)  # page 110
        self.assertIn("|PeriodOfServiceId(SourceSystemId)|PersonTypeCode|", text)  # page 111
        self.assertNotIn("Oracle Fusion Cloud", text)
        self.assertNotIn("HCM Data Loading Business Objects", text)
        self.assertNotIn("\n", text)

    def test_kinds(self):
        kinds = {r[0] for r in q("SELECT DISTINCT line_kind FROM pub_guides.hdl_examples "
                                  "ORDER BY line_kind")}
        self.assertEqual(kinds, {"COMMENT", "DELETE", "MERGE", "METADATA", "SET"})
        self.assertEqual(q("SELECT count(*) FROM pub_guides.hdl_examples WHERE line_kind IN "
                           "('SET', 'COMMENT') AND object IS NOT NULL"), [(0,)])


# ------------------------------------------------------------------------------ acceptance


class TestAcceptance(BuiltDBTest):
    def test_cap3_fts_query(self):
        code, out, err = kb_cli(
            "sql", "select section_id, heading_path, page_from from pub_guides.sections s join "
                   "pub_guides.sections_fts f on f.rowid = s.section_no where sections_fts match "
                   "'\"source key\"' and s.doc_id='p2-fahdl' order by s.section_id")
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertEqual(lines[0], "section_id\theading_path\tpage_from")
        body = lines[1:-1]
        self.assertGreater(len(body), 3)
        for line in body:
            sid, hp, page = line.split("\t")
            self.assertTrue(sid.startswith("p2-fahdl#"))
            self.assertTrue(hp.startswith("HCM Data Loader > "))
            self.assertTrue(page.isdigit())
            self.assertRegex(section(sid)["text"].lower(), r"source[\s-]+keys?\b")
        self.assertIn("p2-fahdl#source-keys", [l.split("\t")[0] for l in body])

    def test_cap1_show(self):
        code, out, err = kb_cli("show", "p2-fahdl#source-keys")
        self.assertEqual(code, 0, err)
        for s in ("document: HCM Data Loader (p2-fahdl)", "part number: G34704-05",
                  "release: FA Latest", "pages: ", "zone: public",
                  "heading: HCM Data Loader > Introduction to HCM Data Loader > Source Keys"):
            self.assertIn(s, out)
        out = show("p5-e59060#payrolls-overview")
        self.assertIn("part number: E59060-18", out)
        self.assertIn("release: 12.2", out)


# ------------------------------------------------------------------------------ P1 areas


class TestP1Area(unittest.TestCase):
    def test_no_null_area_in_p1(self):
        dbs = {"pub_model": (P1_DB, "public")}
        for t in ("fusion_tables", "fusion_columns", "fusion_keys", "fusion_indexes",
                  "fusion_view_sql", "section_rows"):
            _, rows, _ = run_sql(f"SELECT count(*) FROM {t} WHERE area IS NULL", databases=dbs)
            self.assertEqual(rows, [(0,)], t)
        _, rows, _ = run_sql("SELECT area FROM fusion_tables WHERE table_name = "
                             "'PER_ALL_PEOPLE_F' ORDER BY table_name", databases=dbs)
        self.assertEqual(rows, [("core-hr",)])
        _, rows, _ = run_sql("SELECT DISTINCT t.owner, t.area, s.area FROM fusion_tables t JOIN "
                             "section_rows s ON s.section_id = t.section_id ORDER BY t.owner",
                             databases=dbs)
        owners = tomllib.loads(AREAS.read_text(encoding="utf-8"))["p1"]["owners"]
        self.assertEqual(len(owners), 34)
        for owner, area, sec_area in rows:
            self.assertEqual((area, sec_area), (owners[owner], owners[owner]), owner)


# ------------------------------------------------------------------------------ fixture builds


class TestBuildBehaviour(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kb-guides-test-"))
        self.raw = self.tmp / "raw"
        (self.raw / P7.folder).mkdir(parents=True)
        shutil.copy(pdf_path("p7-fahex"), self.raw / P7.folder / P7.file)
        self.index = self.tmp / "index"
        self.work = self.tmp / "work"
        self.db = self.index / "public-guides.db"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self) -> tuple[int, str, str]:
        return kb_cli("build", "--source", "guides", "--doc", "p7-fahex", "--raw-dir",
                      str(self.raw), "--index-dir", str(self.index), "--work-dir", str(self.work))

    def query(self) -> str:
        dbs = {"pub_guides": (self.db, "public")}
        out = []
        for sql in ("SELECT s.section_id, s.heading_path, s.page_from, s.page_to, s.area "
                    "FROM pub_guides.sections s JOIN pub_guides.sections_fts f ON f.rowid = "
                    "s.section_no WHERE sections_fts MATCH 'extract' ORDER BY s.section_id",
                    "SELECT * FROM pub_guides.sections ORDER BY section_id",
                    "SELECT * FROM pub_guides.documents ORDER BY doc_id"):
            out.append(repr(run_sql(sql, max_rows=10**7, databases=dbs)))
        return "\n".join(out)

    def test_build_twice_same_rows_and_queue(self):
        code, out, err = self.build()
        self.assertEqual(code, 0, err)
        first, queue = self.query(), (self.work / "ai-queue.jsonl").read_bytes()
        report1 = (self.index / "build-report.json").read_bytes()
        code, out, err = self.build()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.query(), first)
        self.assertEqual((self.work / "ai-queue.jsonl").read_bytes(), queue)
        self.assertEqual((self.index / "build-report.json").read_bytes(), report1)
        self.assertFalse(list(self.index.glob("*.tmp")))
        self.assertIn("P7 p7-fahex: 146 pages", out)

    def test_unreadable_pdf_fails_and_keeps_old_db(self):
        code, _, err = self.build()
        self.assertEqual(code, 0, err)
        before = sha256(self.db)
        queue_before = (self.work / "ai-queue.jsonl").read_bytes()
        (self.raw / P7.folder / P7.file).write_bytes(b"%PDF-1.4\nnot really a pdf\n")
        code, out, err = self.build()
        self.assertNotEqual(code, 0)
        self.assertIn("hcm-extracts.pdf", err)
        self.assertEqual(sha256(self.db), before)
        self.assertEqual((self.work / "ai-queue.jsonl").read_bytes(), queue_before)
        self.assertFalse(list(self.index.glob("*.tmp")))
        report = entry_for(json.loads((self.index / "build-report.json").read_text("utf-8")),
                           "public-guides.db")
        self.assertEqual(report["status"], "failed")
        (failure,) = report["sources"][0]["failures"]
        self.assertEqual(failure["source"], "P7")
        self.assertTrue(failure["file"].endswith("oracle-hcm-extracts/hcm-extracts.pdf"))
        self.assertIn("page", failure)
        self.assertTrue(failure["reason"])

    def test_size_limit_fails_build(self):
        from kb.build import build_guides

        report = build_guides(raw_dir=self.raw, index_dir=self.index, work_dir=self.work,
                              max_bytes=1000, docs=["p7-fahex"])
        self.assertEqual(report["status"], "failed")
        self.assertFalse(self.db.exists())
        self.assertFalse((self.work / "ai-queue.jsonl").exists())
        self.assertFalse(list(self.index.glob("*.tmp")))


if __name__ == "__main__":
    unittest.main()
