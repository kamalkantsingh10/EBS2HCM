"""Story 1.4 — AI extraction, in full (CAP-4, CAP-7, INV-3b, OKR-3).

    python3 -m unittest tests.test_ai -v

Unit tests check the AD-8 row check and job outcomes on fixture rows. The fixture build
(temp raw dir with P6 only, temp extracted files) checks loading, requeueing, empty jobs,
cite-check and rebuild identity. The built-database tests run after `python3 -m kb build`
and the extraction run (the committed knowledge/public/extracted/ files).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from kb.build import ai_jobs, ai_load
from kb.build import code_facts
from kb.build import pdf_sections as ps
from kb.build.guides import GUIDES
from kb.build.report import entry_for
from kb.paths import DATABASES, MODELS, PUBLIC_EXTRACTED, PUBLIC_INDEX, PUBLIC_RAW, PUBLIC_WORK, REPO
from kb.query.cite import check
from kb.query.sql import run_sql

DB = DATABASES["pub_guides"][0]
REPORT = PUBLIC_INDEX / "build-report.json"
QUEUE = PUBLIC_WORK / "ai-queue.jsonl"
BY_DOC = {g.doc_id: g for g in GUIDES}
P3, P6 = BY_DOC["p3-fahbo"], BY_DOC["p6-e20378"]
MODEL = "test-model"


def pdf(g) -> Path:
    return PUBLIC_RAW / g.folder / g.file


def kb_cli(*args: str) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, "-m", "kb", *args], cwd=REPO, capture_output=True,
                          text=True, timeout=900)
    return proc.returncode, proc.stdout, proc.stderr


def variants(g, page: int) -> tuple[str, ...]:
    return ai_load.page_variants(ps.read_page(pdf(g), page), ps.read_page(pdf(g), page, True))


SEC_409 = "p3-fahbo#load-involuntary-deduction-cards-for-canada"


def p3_sections() -> dict[str, ai_load.SectionInfo]:
    _, rows, _ = run_sql("SELECT section_id, page_from, page_to, text, area FROM "
                         "pub_guides.sections WHERE doc_id = 'p3-fahbo' ORDER BY section_id",
                         max_rows=10**6)
    return {sid: ai_load.SectionInfo(sid, a, b, ai_load._cite_norm(t), area, k)
            for k, (sid, a, b, t, area) in enumerate(rows)}


def row409(**kw) -> dict:
    r = {"job_id": "p3-fahbo:409:p3-attributes", "section_id": SEC_409, "page": 409,
         "position": 1, "tier": "haiku", "model": MODEL, "extracted_on": "2026-12-13",
         "object": "CalculationCard", "attribute": "SourceSystemId",
         "alt_user_keys": "CardSequence, AssignmentNumber, DirCardDefinitionName, "
                          "LegislativeDataGroupName",
         "description": "A unique identifier for the Involuntary Deductions calculation card. "
                        "For new calculation card supply the source key attributes. You can "
                        "also identify calculation cards with the user key attributes."}
    r.update(kw)
    return r


# ------------------------------------------------------------------------------ AD-8 check


class TestRowCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DB.exists():
            raise RuntimeError("no guides database: run `python3 -m kb build --source guides`")
        cls.v409 = variants(P3, 409)
        cls.secs = p3_sections()

    def check(self, row):
        return ai_load.check_row("p3-attributes", row, 409, self.v409, self.secs)

    def test_cap4_row_passes(self):
        self.assertIsNone(self.check(row409()))
        # a value wrapped over lines in a table cell is contiguous in plain mode
        self.assertIsNone(self.check(row409(attribute="CardSeqeunce", alt_user_keys="N/A",
                                            description="Specify ‘1’. Not required when "
                                                        "source keys are used.")))

    def test_value_not_on_page_fails(self):
        reason = self.check(row409(description="A unique identifier for the card."))
        self.assertIn("description not on page 409", reason)
        self.assertIn("not on page", self.check(row409(object="PersonAddress")))
        self.assertIn("not on page", self.check(row409(extra={"UI Prompt": "Invented"})))
        # the column name of an extra value is checked too (AD-8: every name and value)
        self.assertIn("extra column name not on page",
                      self.check(row409(extra={"Invented Column": "SourceSystemId"})))

    def test_value_cut_inside_a_cell_fails(self):
        # "CardSequence, AssignmentNumber, …" wraps in its cell; a cut copy is on the page
        reason = self.check(row409(alt_user_keys="CardSequence,"))
        self.assertIn("stops inside a table cell", reason)
        self.assertIn("stops inside a table cell",
                      self.check(row409(alt_user_keys="CardSequence, AssignmentNumber,")))
        self.assertIn("starts inside a table cell", self.check(row409(
            description="calculation card supply the source key attributes.")))

    def test_section_must_hold_page_and_key(self):
        self.assertIn("not in this document", self.check(row409(section_id="p3-fahbo#nope")))
        other = "p3-fahbo#loading-payroll-localization-data-for-canada"
        if other in self.secs:
            self.assertIsNotNone(self.check(row409(section_id=other)))
        self.assertIn("not in the text of section",
                      self.check(row409(attribute="Chapter 28", object=None, alt_user_keys=None,
                                        description=None)))

    def test_shape_and_model(self):
        self.assertIn("unknown field", self.check(row409(colour="red")))
        self.assertIn("attribute missing", self.check(row409(attribute="")))
        self.assertEqual(self.check(row409(model=None)), "no model id")
        self.assertIn("not the job's page", self.check(row409(page=410)))


class TestOutcomes(unittest.TestCase):
    """evaluate(): loaded, empty, requeued at larger, failed after larger, pending."""

    def setUp(self):
        self.sec = ai_load.SectionInfo("d#s", 1, 2, "alpha beta gamma", "other", 0)
        self.jobs = [{"job_id": f"d:1:glossary", "doc_id": "d", "page": 1, "kind": "glossary"}]

    def run_eval(self, lines):
        res, stale = ai_load.evaluate(self.jobs, lines, lambda d, p: ("alpha means beta",) * 3,
                                      lambda d: {"d#s": self.sec})
        return res[0], stale

    def line(self, tier, term="alpha", definition="means beta", pos=1):
        return {"job_id": "d:1:glossary", "section_id": "d#s", "page": 1, "position": pos,
                "tier": tier, "model": MODEL, "term": term, "definition": definition}

    def test_pending_without_output(self):
        r, _ = self.run_eval([])
        self.assertEqual((r.status, r.tier), ("pending", "haiku"))

    def test_loaded(self):
        r, _ = self.run_eval([self.line("haiku")])
        self.assertEqual((r.status, len(r.rows)), ("loaded", 1))

    def test_empty_job(self):
        r, _ = self.run_eval([{"job_id": "d:1:glossary", "empty": True, "tier": "haiku",
                               "page": 1, "model": MODEL, "position": 1}])
        self.assertEqual((r.status, r.rows), ("empty", []))

    def test_failing_row_requeued_at_larger_then_failed(self):
        bad = self.line("haiku", definition="means delta", pos=2)
        r, _ = self.run_eval([self.line("haiku"), bad])
        self.assertEqual((r.status, r.tier, len(r.rows)), ("pending", "larger", 1))
        self.assertIn("definition not on page 1", r.failures[0]["reason"])
        # the larger tier's output counts; a failing row there is final (no third run)
        r, _ = self.run_eval([self.line("haiku"), bad, self.line("larger"),
                              self.line("larger", definition="means delta", pos=2)])
        self.assertEqual((r.status, r.tier, len(r.rows), len(r.failures)),
                         ("failed", "larger", 1, 1))
        r, _ = self.run_eval([self.line("haiku"), bad, self.line("larger")])
        self.assertEqual((r.status, r.tier), ("loaded", "larger"))

    def test_stale_lines_reported(self):
        stale_line = dict(self.line("haiku"), job_id="d:9:glossary")
        _, stale = self.run_eval([stale_line])
        self.assertEqual(stale, [stale_line])


class TestDetectors(unittest.TestCase):
    def test_header_shapes(self):
        page = ("Intro text.\n\n HCM Data Loader Attribute      Alternative User Key Attributes"
                "      Functional Description\n\n SourceSystemId    N/A    x\n")
        self.assertEqual(ai_jobs.attribute_table_headers(page),
                         ["HCM Data Loader Attribute | Alternative User Key Attributes | "
                          "Functional Description"])
        self.assertEqual(ai_jobs.attribute_table_headers(" Attribute          Value\n"),
                         ["Attribute | Value"])
        self.assertEqual(ai_jobs.attribute_table_headers("The Attribute    is set here.\n"), [])

    def test_table_column_regex(self):
        names = ai_jobs.table_column_names(
            "join PER_ALL_PEOPLE_F.PERSON_ID to x; not a.b, not FOO.BAR, HR_GENERAL.GET_X(1)")
        self.assertEqual(names, ["PER_ALL_PEOPLE_F.PERSON_ID"])

    def test_job_id(self):
        self.assertEqual(ai_jobs.job_id("p3-fahbo", 409, "p3-attributes"),
                         "p3-fahbo:409:p3-attributes")


class TestModelsConfig(unittest.TestCase):
    def test_tiers_and_ids(self):
        tiers = ai_load.load_models(MODELS)
        self.assertEqual(sorted(tiers), ["haiku", "larger"])
        for t in tiers.values():
            self.assertTrue(t["model_id"].startswith("claude-"), t)
        for kind in ai_jobs.KINDS:
            self.assertTrue((REPO / "kb" / "config" / "extraction" / f"{kind}.md").exists())


# ------------------------------------------------------------------------------ fixture build


def _p6_rows(job_page: int, kind: str, section: str, tier: str, rows: list[dict]) -> list[dict]:
    out = []
    for n, r in enumerate(rows, 1):
        out.append(dict({"job_id": f"p6-e20378:{job_page}:{kind}", "section_id": section,
                         "page": job_page, "position": n, "tier": tier, "model": MODEL,
                         "extracted_on": "2026-12-13"}, **r))
    return out


MAP_SEC = "p6-e20378#mapping-oracle-e-business-suite-hrms-data-for-hcm-coexistence-explained"


class TestFixtureBuild(unittest.TestCase):
    """P6 only: mapping rows loaded, a failing job requeued at larger, an empty job, a job
    failed at larger, glossary parsed by code; rebuild gives identical output."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="kb-ai-test-"))
        raw = cls.tmp / "raw" / P6.folder
        (raw / "e20378").mkdir(parents=True)
        shutil.copy(pdf(P6), raw / P6.file)
        shutil.copy(PUBLIC_RAW / P6.folder / P6.toc, raw / P6.toc)
        cls.raw, cls.index, cls.work = cls.tmp / "raw", cls.tmp / "index", cls.tmp / "work"
        cls.extracted = cls.tmp / "extracted"
        lines = []
        lines += _p6_rows(72, "p6-mappings", MAP_SEC, "haiku", [
            {"name": "Map business group defaults",
             "description": "For a specified business group, you select the name of a default "
                            "reference data set and a default legal employer."},
            {"name": "Map user defined lookups",
             "description": "For each lookup type in E-Business Suite HRMS, the Oracle Fusion "
                            "equivalent lookup type is preselected."}])
        lines += _p6_rows(73, "p6-mappings", MAP_SEC, "haiku", [
            {"name": "Map elements (for Oracle Fusion Workforce Compensation)",
             "description": "An invented description that is not on the page."}])
        lines.append({"job_id": "p6-e20378:13:p6-mappings", "empty": True, "page": 13,
                      "position": 1, "tier": "haiku", "model": MODEL,
                      "extracted_on": "2026-12-13"})
        bad = {"name": "Invented subtask", "description": "Not printed."}
        lines += _p6_rows(70, "p6-mappings", "p6-e20378#mapping-peoplesoft-hrms-data-for-hcm-"
                          "coexistence-explained", "haiku", [bad])
        lines += _p6_rows(70, "p6-mappings", "p6-e20378#mapping-peoplesoft-hrms-data-for-hcm-"
                          "coexistence-explained", "larger", [bad])
        ai_load.write_extracted(cls.extracted, lines)
        code, out, err = cls.build()
        if code != 0:
            raise RuntimeError(f"fixture build failed: {out}\n{err}")
        cls.out = out

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def build(cls):
        return kb_cli("build", "--source", "guides", "--doc", "p6-e20378", "--raw-dir",
                      str(cls.raw), "--index-dir", str(cls.index), "--work-dir", str(cls.work),
                      "--extracted-dir", str(cls.extracted))

    def dbs(self):
        return {"pub_guides": (self.index / "public-guides.db", "public")}

    def q(self, sql):
        return run_sql(sql, max_rows=10**7, databases=self.dbs())[1]

    def report(self):
        return entry_for(json.loads((self.index / "build-report.json").read_text("utf-8")),
                         "public-guides.db")

    def queue(self):
        return [json.loads(l) for l in (self.work / "ai-queue.jsonl").read_text().splitlines()]

    def test_cap4_mapping_rows_loaded(self):
        rows = self.q("SELECT section_id, page, position, kind, name, method, zone, area, model "
                      "FROM stated_mappings ORDER BY section_id, page, position")
        self.assertEqual([r[4] for r in rows], ["Map business group defaults",
                                                "Map user defined lookups"])
        for r in rows:
            self.assertEqual((r[0], r[1], r[3], r[5], r[6], r[8]),
                             (MAP_SEC, 72, "table", "ai-parsed", "public", MODEL))
            self.assertIsNotNone(r[7])

    def test_failing_job_requeued_at_larger(self):
        jobs = {j["job_id"]: j for j in self.queue()}
        self.assertEqual(jobs["p6-e20378:73:p6-mappings"]["tier"], "larger")
        self.assertNotIn("p6-e20378:72:p6-mappings", jobs)  # loaded: not queued
        self.assertNotIn("p6-e20378:13:p6-mappings", jobs)  # empty: not queued
        self.assertNotIn("p6-e20378:70:p6-mappings", jobs)  # failed at larger: not retried
        self.assertEqual(jobs["p6-e20378:61:p6-mappings"]["tier"], "haiku")  # no output yet
        for j in self.queue():
            self.assertEqual(j["job_id"], f"{j['doc_id']}:{j['page']}:{j['kind']}")

    def test_cap7_job_accounting(self):
        a = self.report()["ai_extraction"]
        c = a["by_kind"]["p6-mappings"]
        self.assertEqual((c["loaded"], c["empty"], c["failed"], c["pending_larger"]), (1, 1, 1, 1))
        self.assertEqual(c["jobs"], c["loaded"] + c["empty"] + c["failed"] + c["pending"])
        reasons = {(f["job_id"], f["tier"], f["job_status"]) for f in a["failed_rows"]}
        self.assertIn(("p6-e20378:70:p6-mappings", "larger", "failed"), reasons)
        self.assertIn(("p6-e20378:73:p6-mappings", "haiku", "pending"), reasons)
        md = (self.index / "build-report.md").read_text("utf-8")
        self.assertIn("### AI extraction", md)
        self.assertIn("not printed in any downloaded guide", md.lower())
        self.assertIn("Worker PersonAddress", md)

    def test_glossary_parsed_by_code(self):
        rows = self.q("SELECT term, definition, page, method, model FROM glossary WHERE "
                      "term = 'compa-ratio' ORDER BY section_id, page, position")
        self.assertEqual(rows, [("compa-ratio", "Salary as a percentage of salary range "
                                 "midpoint. 100 denotes salary at midpoint.", 214, "parsed",
                                 None)])

    def test_inv3b_cite_check_on_loaded_rows(self):
        cites = [(s, n) for s, n in self.q("SELECT section_id, name FROM stated_mappings "
                                           "ORDER BY section_id, page, position")]
        cites += self.q("SELECT section_id, term FROM glossary ORDER BY section_id, page, "
                        "position LIMIT 40")
        out, ok = check(cites, databases=self.dbs())
        self.assertTrue(ok, out)

    def test_okr3_rebuild_identical(self):
        def snapshot():
            return [repr(self.q(f"SELECT * FROM {t} ORDER BY section_id, page, method, "
                                f"position")) for t in ("hdl_attributes", "glossary")] + \
                [repr(self.q("SELECT * FROM stated_mappings ORDER BY section_id, page, method, "
                             "kind, position")),
                 (self.work / "ai-queue.jsonl").read_bytes(),
                 (self.index / "build-report.json").read_bytes()]
        first = snapshot()
        code, out, err = self.build()
        self.assertEqual(code, 0, err)
        self.assertEqual(snapshot(), first)


class TestCollect(unittest.TestCase):
    """kb ai-collect: shape and job checks, stamping, merge, resumable (no overwrite)."""

    def test_collect_merges_and_never_overwrites(self):
        from kb.build.ai_cli import ai_collect, ai_queue

        tmp = Path(tempfile.mkdtemp(prefix="kb-collect-test-"))
        try:
            queue = tmp / "q.jsonl"
            job = {"job_id": "p3-fahbo:409:p3-attributes", "doc_id": "p3-fahbo", "page": 409,
                   "kind": "p3-attributes", "tier": "haiku", "section_id": SEC_409,
                   "source": "P3", "file": "x", "why": "t"}
            queue.write_text(json.dumps(job) + "\n")
            out_dir, ext = tmp / "ai-out", tmp / "extracted"
            out_dir.mkdir()
            r = row409()
            for k in ("page", "position", "tier", "model", "extracted_on", "section_id"):
                del r[k]
            (out_dir / "c1.jsonl").write_text(
                json.dumps(r) + "\n" + json.dumps({"job_id": "nope:1:glossary", "empty": True})
                + "\n" + "not json\n")
            text, ok = ai_collect(tier="haiku", date="2026-12-13", queue_path=queue,
                                  extracted_dir=ext, out_dir=out_dir)
            self.assertFalse(ok)
            self.assertIn("1 line(s) accepted, 2 rejected", text)
            self.assertIn("LOADED", text)
            (line,) = ai_load.read_extracted(ext)
            self.assertEqual((line["tier"], line["page"], line["position"], line["section_id"],
                              line["extracted_on"]), ("haiku", 409, 1, SEC_409, "2026-12-13"))
            self.assertEqual(line["model"], ai_load.load_models(MODELS)["haiku"]["model_id"])
            self.assertTrue((out_dir / "c1.jsonl.collected").exists())
            self.assertEqual(ai_queue(list_ids=True, queue_path=queue, extracted_dir=ext), "")
            # a second output for the same job and tier is refused, the frozen line is kept
            (out_dir / "c2.jsonl").write_text(json.dumps(dict(r, description="x")) + "\n")
            text, ok = ai_collect(tier="haiku", queue_path=queue, extracted_dir=ext,
                                  out_dir=out_dir)
            self.assertFalse(ok)
            self.assertIn("already merged", text)
            self.assertEqual(ai_load.read_extracted(ext), [line])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_rejected_line_keeps_job_pending_and_null_extra_dropped(self):
        from kb.build.ai_cli import ai_collect

        tmp = Path(tempfile.mkdtemp(prefix="kb-collect-test-"))
        try:
            queue = tmp / "q.jsonl"
            job = {"job_id": "p3-fahbo:409:p3-attributes", "doc_id": "p3-fahbo", "page": 409,
                   "kind": "p3-attributes", "tier": "haiku", "section_id": SEC_409,
                   "source": "P3", "file": "x", "why": "t"}
            queue.write_text(json.dumps(job) + "\n")
            out_dir, ext = tmp / "ai-out", tmp / "extracted"
            out_dir.mkdir()
            r = row409()
            for k in ("page", "position", "tier", "model", "extracted_on"):
                del r[k]
            # one good line and one malformed line of the same job: nothing is merged
            (out_dir / "c1.jsonl").write_text(json.dumps(r) + "\n"
                                              + json.dumps(dict(r, extra=["x"])) + "\n")
            text, ok = ai_collect(tier="haiku", queue_path=queue, extracted_dir=ext,
                                  out_dir=out_dir, preview=False)
            self.assertFalse(ok)
            self.assertIn("NOT MERGED p3-fahbo:409:p3-attributes", text)
            self.assertEqual(ai_load.read_extracted(ext), [])
            # a JSON null inside extra (a blank cell) is dropped, not a rejection
            (out_dir / "c2.jsonl").write_text(json.dumps(dict(r, extra={"Notes": None})) + "\n")
            text, ok = ai_collect(tier="haiku", queue_path=queue, extracted_dir=ext,
                                  out_dir=out_dir, preview=False)
            self.assertTrue(ok, text)
            (line,) = ai_load.read_extracted(ext)
            self.assertFalse(line.get("extra"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_cli_kinds_match(self):
        from kb.cli import AI_KINDS
        self.assertEqual(AI_KINDS, ai_jobs.KINDS)


# ------------------------------------------------------------------------------ built database


class TestBuiltBank(unittest.TestCase):
    """After the extraction run and `python3 -m kb build --source guides`."""

    @classmethod
    def setUpClass(cls):
        if not DB.exists() or not REPORT.exists():
            raise RuntimeError("no guides database: run `python3 -m kb build --source guides`")
        cls.report = entry_for(json.loads(REPORT.read_text("utf-8")), "public-guides.db")
        cls.ai = cls.report["ai_extraction"]

    def q(self, sql):
        return run_sql(sql, max_rows=10**7)[1]

    def test_cap4_metadata_attributes_parsed(self):
        rows = self.q("SELECT DISTINCT attribute FROM pub_guides.hdl_attributes WHERE "
                      "object = 'CalculationCard' AND method = 'parsed' ORDER BY attribute")
        self.assertIn(("SourceSystemId",), rows)
        self.assertEqual(self.q("SELECT count(*) FROM pub_guides.hdl_attributes WHERE method = "
                                "'parsed' AND (model IS NOT NULL OR page IS NULL)"), [(0,)])

    def test_cap4_glossary_accrual_term(self):
        rows = self.q("SELECT section_id, definition, method FROM pub_guides.glossary WHERE "
                      "term = 'Accrual Term' AND section_id LIKE 'p5-e59060#%' "
                      "ORDER BY section_id, page, position")
        self.assertEqual(rows[0][0], "p5-e59060#hrms-glossary")
        self.assertTrue(rows[0][1].startswith("The period, such as one year, for which accruals"))
        self.assertEqual(rows[0][2], "parsed")

    def test_misfit_glossary_page_is_a_job(self):
        jobs = {j["job_id"] for j in ai_load.read_queue(QUEUE)} | {
            ln["job_id"] for ln in ai_load.read_extracted(PUBLIC_EXTRACTED)}
        self.assertIn("p5-e59060:216:glossary", jobs)

    def test_cap4_every_p3_job_settled(self):
        c = self.ai["by_kind"]["p3-attributes"]
        self.assertGreater(c["jobs"], 400)
        self.assertEqual(c["pending"], 0)
        self.assertEqual(c["jobs"], c["loaded"] + c["empty"] + c["failed"])
        failed_jobs = {f["job_id"] for f in self.ai["failed_rows"] if f["job_status"] == "failed"}
        self.assertEqual(len(failed_jobs), sum(k["failed"] for k in self.ai["by_kind"].values()))

    def test_cap4_calculation_card_409(self):
        rows = self.q("SELECT attribute, description, section_id, method FROM "
                      "pub_guides.hdl_attributes WHERE object = 'CalculationCard' AND page = 409 "
                      "AND method = 'ai-parsed' ORDER BY position")
        names = [r[0] for r in rows]
        self.assertEqual(names[0], "SourceSystemId")
        self.assertEqual(names[-1], "EffectiveStartDate")
        self.assertIn("AssignmentId(SourceSystemId)", names)
        for r in rows:
            self.assertTrue(r[1])
            self.assertEqual(r[2], SEC_409)

    def test_cap4_table_over_page_break(self):
        # the Canada involuntary-deductions tables run over pp. 409-414: rows from each page,
        # each citing its own page under the same section
        rows = self.q("SELECT DISTINCT page FROM pub_guides.hdl_attributes WHERE "
                      f"section_id = '{SEC_409}' AND method = 'ai-parsed' AND page IN (409, 410) "
                      "ORDER BY page")
        self.assertEqual(rows, [(409,), (410,)])

    def test_cap4_table_column_statement(self):
        rows = self.q("SELECT section_id, quote, method FROM pub_guides.stated_mappings WHERE "
                      "kind = 'statement' AND name = 'FND_SESSIONS.SESSION_ID' ORDER BY 1")
        self.assertTrue(rows)
        self.assertIn("FND_SESSIONS.SESSION_ID", rows[0][1])
        self.assertEqual(rows[0][2], "ai-parsed")

    def test_cap7_not_printed(self):
        self.assertEqual({n["object"] for n in self.ai["not_printed"]},
                         {"PersonAddress", "PersonEmail"})

    def test_inv3b_every_loaded_row_cites(self):
        cites = []
        for t, key in (("hdl_attributes", "attribute"), ("stated_mappings", "name"),
                       ("glossary", "term")):
            rows = self.q(f"SELECT DISTINCT section_id, {key} FROM pub_guides.{t} "
                          f"ORDER BY 1, 2")  # every loaded row: parsed and ai-parsed
            cites += rows
            bad = self.q(f"SELECT count(*) FROM pub_guides.{t} WHERE section_id IS NULL OR "
                         f"page IS NULL OR area IS NULL OR zone <> 'public' OR (method = "
                         f"'ai-parsed' AND model IS NULL)")
            self.assertEqual(bad, [(0,)], t)
        self.assertGreater(len(cites), 1000)
        for k in range(0, len(cites), 50):
            out, ok = check(cites[k:k + 50])
            self.assertTrue(ok, out)


if __name__ == "__main__":
    unittest.main()
