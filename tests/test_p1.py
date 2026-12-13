"""Story 1.1 — Fusion data model is queryable (P1).

Run after `python3 -m kb build --source P1`:  python3 -m unittest tests.test_p1 -v

Expected values in tests/okr1-lookups.tsv and in the regex helpers below are read from the
raw pages without the kb parser, so the two readings check each other.
"""

from __future__ import annotations

import hashlib
import html
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from kb import cli
from kb.build.report import entry_for
from kb.paths import DATABASES, PUBLIC_INDEX, PUBLIC_RAW, REPO
from kb.query.show import MAX_CHARS, show
from kb.query.sql import MAX_ROWS, QueryError, run_sql, zone_label

P1_RAW = PUBLIC_RAW / "oracle-hcm-tables-and-views"
PAGES = P1_RAW / "pages"
DB = DATABASES["pub_model"][0]
REPORT = PUBLIC_INDEX / "build-report.json"
LOOKUPS = REPO / "tests" / "okr1-lookups.tsv"
OKR1_PASSABLE = 0.95


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def raw_grid(stem: str, summary: str) -> tuple[list[str], list[list[str]]]:
    src = (PAGES / f"{stem}.html").read_text(encoding="utf-8")
    m = re.search(r'<table[^>]*summary="%s".*?</table>' % re.escape(summary), src, re.S)
    if not m:
        return [], []
    t = m.group(0)
    heads = [_clean(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", t, re.S)]
    rows = [[_clean(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
            for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)]
    return heads, [r for r in rows if r]


def q(sql: str, params: tuple = ()) -> list[tuple]:
    """Run through the same read-only path as `kb sql` (values inlined, no params there)."""
    for p in params:
        sql = sql.replace("?", "'" + str(p).replace("'", "''") + "'", 1)
    cols, rows, truncated = run_sql(sql)
    assert not truncated, sql
    return rows


def kb_cli(*args: str) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, "-m", "kb", *args], cwd=REPO, capture_output=True,
                          text=True, timeout=600)
    return proc.returncode, proc.stdout, proc.stderr


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class BuiltDBTest(unittest.TestCase):
    """Tests that read the real P1 database and build report."""

    @classmethod
    def setUpClass(cls):
        if not DB.exists() or not REPORT.exists():
            raise RuntimeError("no P1 database: run `python3 -m kb build --source P1` first")


# ------------------------------------------------------------------------------ OKR-1


def check_lookup(kind: str, obj: str, item: str, expected: str, stem: str) -> str | None:
    """Return None when the lookup matches, else a description of the failure."""
    sid = f"p1-oedmh#{stem}"
    if kind == "column":
        rows = q("SELECT coalesce(data_type,'') || '|' || coalesce(length,'') || '|' || "
                 "coalesce(precision,'') || '|' || coalesce(not_null,''), section_id "
                 "FROM fusion_columns WHERE table_name = ? AND column_name = ? "
                 "ORDER BY position", (obj, item))
    elif kind == "pk":
        rows = q("SELECT column_list, section_id FROM fusion_keys WHERE table_name = ? AND "
                 "key_type = 'PK' AND key_name = ? ORDER BY position", (obj, item))
    elif kind == "index":
        rows = q("SELECT coalesce(uniqueness,'') || '|' || column_list, section_id "
                 "FROM fusion_indexes WHERE table_name = ? AND index_name = ? ORDER BY position",
                 (obj, item))
    elif kind == "fk":
        child, parent = item.split(">")
        rows = q("SELECT column_list, section_id FROM fusion_keys WHERE table_name = ? AND "
                 "key_type = 'FK' AND child_table = ? AND parent_table = ? ORDER BY position",
                 (obj, child, parent))
    elif kind == "view_base":
        rows = q("SELECT sql_text, v.section_id FROM fusion_view_sql v JOIN fusion_tables t "
                 "ON t.table_name = v.view_name WHERE v.view_name = ? AND t.object_type = 'VIEW' "
                 "ORDER BY v.view_name", (obj,))
        rows = [(m.group(1), s) for text, s in rows
                for m in [re.search(r"\bFROM\s+([A-Z0-9_$#]+)", text)] if m]
    else:
        return f"unknown lookup kind {kind!r}"
    if len(rows) != 1:
        return f"expected 1 row, got {len(rows)}: {rows[:3]}"
    got, got_sid = rows[0]
    if got != expected:
        return f"expected {expected!r}, got {got!r}"
    if got_sid != sid:
        return f"section_id {got_sid!r}, expected {sid!r}"
    return None


def load_lookups() -> list[list[str]]:
    lines = [l for l in LOOKUPS.read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.startswith("#")]
    return [l.split("\t") for l in lines]


class TestOKR1(BuiltDBTest):
    def test_lookup_set_has_50_lines(self):
        self.assertEqual(len(load_lookups()), 50)

    def test_okr1_pass_rate(self):
        lookups = load_lookups()
        failures = []
        for lid, kind, obj, item, expected, stem in lookups:
            problem = check_lookup(kind, obj, item, expected, stem)
            if problem:
                failures.append(f"{lid} {kind} {obj} {item}: {problem}")
        rate = (len(lookups) - len(failures)) / len(lookups)
        for f in failures:
            print(f"  OKR-1 FAIL {f}")
        print(f"  OKR-1 pass rate: {len(lookups) - len(failures)}/{len(lookups)} = {rate:.0%}")
        self.assertGreaterEqual(rate, OKR1_PASSABLE)


# ------------------------------------------------------------------------------ CAP-2


class TestFacts(BuiltDBTest):
    def test_golden_person_id(self):
        rows = q("SELECT data_type, length, precision, not_null, comments, section_id, method, "
                 "zone FROM fusion_columns WHERE table_name = 'PER_ALL_PEOPLE_F' AND "
                 "column_name = 'PERSON_ID' ORDER BY position")
        self.assertEqual(rows, [("NUMBER", None, "18", "Yes",
                                 "System generated part of the primary key. Surrogate key.",
                                 "p1-oedmh#perallpeoplef-17159", "parsed", "public")])

    def test_all_columns_in_page_order(self):
        heads, raw_rows = raw_grid("perallpeoplef-17159", "Columns")
        expected = [r[heads.index("Name")] for r in raw_rows]
        rows = q("SELECT column_name, section_id FROM fusion_columns "
                 "WHERE table_name = 'PER_ALL_PEOPLE_F' ORDER BY position")
        self.assertEqual([r[0] for r in rows], expected)
        self.assertEqual({r[1] for r in rows}, {"p1-oedmh#perallpeoplef-17159"})
        self.assertGreater(len(rows), 100)

    def test_cap2_query_through_cli(self):
        code, out, err = kb_cli("sql", "select column_name,data_type,section_id from "
                                "fusion_columns where table_name='PER_ALL_PEOPLE_F' order by position")
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertEqual(lines[0], "column_name\tdata_type\tsection_id")
        self.assertEqual(lines[1], "PERSON_ID\tNUMBER\tp1-oedmh#perallpeoplef-17159")
        self.assertEqual(lines[-1], f"-- {len(lines) - 2} rows; zone: {zone_label()}")
        self.assertIn("public (pub_model)", lines[-1])

    def test_keys_and_indexes_match_page(self):
        stem, table = "perallpeoplef-17159", "PER_ALL_PEOPLE_F"
        _, pk = raw_grid(stem, "Primary Key")
        self.assertEqual(q("SELECT key_name, column_list FROM fusion_keys WHERE table_name = ? "
                           "AND key_type = 'PK' ORDER BY position", (table,)),
                         [tuple(r) for r in pk])
        heads, idx = raw_grid(stem, "Indexes")
        self.assertEqual(
            q("SELECT index_name, uniqueness, column_list FROM fusion_indexes WHERE "
              "table_name = ? ORDER BY position", (table,)),
            [(r[heads.index("Index")], r[heads.index("Uniqueness")], r[heads.index("Columns")])
             for r in idx])
        self.assertIn(("PER_ALL_PEOPLE_F_N2",),
                      q("SELECT index_name FROM fusion_indexes WHERE column_list LIKE "
                        "'UPPER(\"PERSON_NUMBER\")%' AND table_name = ? ORDER BY position",
                        (table,)))

    def test_foreign_keys_match_page(self):
        stem, table = "benactntyp-25395", "BEN_ACTN_TYP"
        _, fk = raw_grid(stem, "Foreign Keys")
        self.assertTrue(fk)
        self.assertEqual(
            q("SELECT child_table, parent_table, column_list FROM fusion_keys WHERE "
              "table_name = ? AND key_type = 'FK' ORDER BY position", (table,)),
            [(a.upper(), b.upper(), c.upper()) for a, b, c in fk])
        edges = q("SELECT src, dst, detail FROM edges WHERE kind = 'foreign_key' AND "
                  "dst = 'fusion:table:BEN_ACTN_TYP' ORDER BY src, detail")
        self.assertIn(("fusion:table:BEN_PRTT_ENRT_ACTN", "fusion:table:BEN_ACTN_TYP",
                       "ACTN_TYP_ID"), edges)

    def test_view(self):
        self.assertEqual(
            q("SELECT object_type, section_id FROM fusion_tables WHERE table_name = "
              "'PER_ALL_PEOPLE_F_V' ORDER BY table_name"),
            [("VIEW", "p1-oedmh#perallpeoplefv-3687")])
        (sql_text,), = q("SELECT sql_text FROM fusion_view_sql WHERE view_name = "
                         "'PER_ALL_PEOPLE_F_V' ORDER BY view_name")
        self.assertTrue(sql_text.startswith("SELECT\nPERSON_ID,\n"))
        self.assertTrue(sql_text.endswith("\nFROM\nPER_ALL_PEOPLE_F"))
        heads, rows = raw_grid("perallpeoplefv-3687", "Columns")
        src = (PAGES / "perallpeoplefv-3687.html").read_text(encoding="utf-8")
        cols_html = re.search(r'summary="Columns".*?</table>', src, re.S).group(0)
        expected = [_clean(p) for p in re.findall(r'<p class="p">(.*?)</p>', cols_html, re.S)]
        got = [r[0] for r in q("SELECT column_name FROM fusion_columns WHERE table_name = "
                                "'PER_ALL_PEOPLE_F_V' ORDER BY position")]
        self.assertEqual(got, expected)

    def test_nodes_and_edges(self):
        self.assertEqual(q("SELECT kind, section_id FROM nodes WHERE node_id = "
                           "'fusion:column:PER_ALL_PEOPLE_F.PERSON_ID' ORDER BY node_id"),
                         [("column", "p1-oedmh#perallpeoplef-17159")])
        self.assertEqual(q("SELECT kind FROM nodes WHERE node_id = "
                           "'fusion:table:PER_ALL_PEOPLE_F_V' ORDER BY node_id"), [("view",)])
        self.assertIn(("fusion:column:PER_ALL_PEOPLE_F.BUSINESS_GROUP_ID",
                       "fusion:table:HR_ORGANIZATION_UNITS"),
                      q("SELECT src, dst FROM edges WHERE kind = 'mentions_fk' AND src LIKE "
                        "'fusion:column:PER_ALL_PEOPLE_F.%' ORDER BY src, dst"))
        (n,), = q("SELECT count(*) FROM edges WHERE kind = 'has_column' AND src = "
                  "'fusion:table:PER_ALL_PEOPLE_F'")
        (c,), = q("SELECT count(*) FROM fusion_columns WHERE table_name = 'PER_ALL_PEOPLE_F'")
        self.assertEqual(n, c)

    def test_fact_rows_carry_citation(self):
        for t in ("fusion_tables", "fusion_columns", "fusion_keys", "fusion_indexes",
                  "fusion_view_sql"):
            (bad,), = q(f"SELECT count(*) FROM {t} WHERE section_id NOT LIKE 'p1-oedmh#%' OR "
                        f"method <> 'parsed' OR zone <> 'public'")
            self.assertEqual(bad, 0, t)

    def test_section_text_and_fts(self):
        (text,), = q("SELECT text FROM sections WHERE section_id = "
                     "'p1-oedmh#perallpeoplef-17159' ORDER BY section_id")
        self.assertIn("System generated part of the primary key. Surrogate key.", text)
        self.assertIn("PER_PEOPLE_F_PK | PERSON_ID, EFFECTIVE_START_DATE, EFFECTIVE_END_DATE",
                      text)
        rows = q("SELECT s.section_id FROM sections_fts f JOIN sections s ON s.section_no = "
                 "f.rowid WHERE sections_fts MATCH '\"Surrogate key\" AND PER_PEOPLE_F_PK' "
                 "ORDER BY s.section_id")
        self.assertIn(("p1-oedmh#perallpeoplef-17159",), rows)


# ------------------------------------------------------------------------------ CAP-7


class TestReport(BuiltDBTest):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.report = entry_for(json.loads(REPORT.read_text(encoding="utf-8")),
                               "public-fusion-model.db")
        cls.src = cls.report["sources"][0]

    def test_every_page_accounted_for(self):
        c = self.src["counts"]
        pages = len(list(PAGES.glob("*.html")))
        self.assertEqual(pages, 5719)
        self.assertEqual(c["total"], pages)
        self.assertEqual(c["expected"], pages)
        self.assertEqual(c["loaded"] + c["audit_skipped"] + c["no_facts"] + c["failed"], pages)
        self.assertEqual(self.report["status"], "ok")
        self.assertEqual(c["failed"], 0)

    def test_audit_table_skipped_with_twin(self):
        self.assertEqual(q("SELECT count(*) FROM fusion_tables WHERE table_name LIKE '%\\_' "
                           "ESCAPE '\\'"), [(0,)])
        entry = [a for a in self.src["audit_skipped"] if a["title"] == "PER_ALL_PEOPLE_F_"]
        self.assertEqual(len(entry), 1)
        self.assertEqual(entry[0]["twin"], "PER_ALL_PEOPLE_F")
        self.assertEqual(entry[0]["page"], "perallpeoplef-10472.html")
        cut = [a for a in self.src["audit_skipped"]
               if a["title"] == "HRM_POOL_SEC_PROF_JOB_FAMILIE_"]
        self.assertEqual([a["twin"] for a in cut], ["HRM_POOL_SEC_PROF_JOB_FAMILIES"])
        md = (PUBLIC_INDEX / "build-report.md").read_text(encoding="utf-8")
        self.assertIn("| perallpeoplef-10472.html | PER_ALL_PEOPLE_F_ | PER_ALL_PEOPLE_F |", md)

    def test_pages_without_facts(self):
        pages = {n["page"] for n in self.src["no_facts"]}
        self.assertIn("index.html", pages)
        self.assertIn("get-help-FA.html", pages)

    def test_document_metadata(self):
        self.assertEqual(q("SELECT title, part_number, release FROM documents WHERE doc_id = "
                           "'p1-oedmh' ORDER BY doc_id"),
                         [("Tables and Views for HCM", "G34735-06", "FA Latest")])

    def test_database_size(self):
        self.assertLessEqual(DB.stat().st_size, 45_000_000)


# ------------------------------------------------------------------------------ AD-7


class TestQueryBounds(BuiltDBTest):
    def test_write_refused(self):
        before = sha256(DB)
        for stmt in ("delete from fusion_tables", "drop table fusion_tables",
                     "update fusion_tables set owner = 'X'", "create table x(a)",
                     "attach database 'x.db' as x", "pragma writable_schema = 1",
                     "select 1; delete from fusion_tables"):
            code, out, err = kb_cli("sql", stmt)
            self.assertNotEqual(code, 0, stmt)
            self.assertIn("refused", err, stmt)
            self.assertEqual(out, "", stmt)
        self.assertEqual(sha256(DB), before)
        code, out, err = kb_cli("sql", "select * from fusion_tables where table_name = ?")
        self.assertNotEqual(code, 0)
        self.assertIn("kb sql: error:", err)
        self.assertNotIn("one statement", err)

    def test_large_result_truncated(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(["sql", "select table_name, position, column_name from fusion_columns "
                                    "order by table_name, position"])
        self.assertEqual(code, 0)
        lines = buf.getvalue().splitlines()
        self.assertEqual(len(lines), 1 + MAX_ROWS + 1)
        self.assertIn("truncated", lines[-1])
        self.assertTrue(lines[-1].endswith(f"; zone: {zone_label()}"))

    def test_show(self):
        out = show("p1-oedmh#perallpeoplef-17159")
        self.assertLessEqual(len(out), MAX_CHARS + 1)
        for s in ("document: Tables and Views for HCM (p1-oedmh)", "part number: G34735-06",
                  "release: FA Latest", "zone: public", "PER_ALL_PEOPLE_F"):
            self.assertIn(s, out)
        parts = int(re.search(r"part: 1 of (\d+)", out).group(1))
        whole = "".join(show("p1-oedmh#perallpeoplef-17159", page=k).split("\n\n", 1)[1]
                        for k in range(1, parts + 1))
        self.assertIn("PER_PEOPLE_F_U1", whole)
        with self.assertRaises(QueryError):
            show("p1-oedmh#no-such-page")


# ------------------------------------------------------------------------------ build behaviour


def make_fixture(root: Path, stems: list[str]) -> Path:
    raw = root / "raw"
    (raw / "pages").mkdir(parents=True)
    for s in stems:
        shutil.copy(PAGES / f"{s}.html", raw / "pages" / f"{s}.html")
    (raw / "pages.txt").write_text("".join(f"{s}.html\n" for s in sorted(stems)), encoding="utf-8")
    return raw


FIXTURE = ["perallpeoplef-17159", "perallpeoplef-10472", "perallpeoplefv-3687",
           "benactntyp-25395", "index"]


class TestBuildBehaviour(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kb-test-"))
        self.raw = make_fixture(self.tmp, FIXTURE)
        self.index = self.tmp / "index"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def entry(self) -> dict:
        return entry_for(json.loads((self.index / "build-report.json").read_text(encoding="utf-8")),
                         "public-fusion-model.db")

    def build(self) -> tuple[int, str, str]:
        return kb_cli("build", "--source", "P1", "--jobs", "1", "--raw-dir", str(self.raw),
                      "--index-dir", str(self.index))

    def dump(self) -> str:
        db = self.index / "public-fusion-model.db"
        dbs = {"pub_model": (db, "public")}
        out = []
        for t, order in (("fusion_tables", "table_name"), ("fusion_columns", "table_name, position"),
                         ("fusion_keys", "table_name, key_type, position"),
                         ("fusion_indexes", "table_name, position"), ("fusion_view_sql", "view_name"),
                         ("sections", "section_id"), ("nodes", "node_id"),
                         ("edges", "src, dst, kind, detail, section_id"), ("documents", "doc_id")):
            cols, rows, _ = run_sql(f"SELECT * FROM {t} ORDER BY {order}", max_rows=10**7,
                                    databases=dbs)
            out.append(repr((t, cols, rows)))
        return "\n".join(out)

    def test_fixture_build_and_same_rows_twice(self):
        code, out, err = self.build()
        self.assertEqual(code, 0, err)
        first = self.dump()
        code, out, err = self.build()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.dump(), first)
        report = self.entry()
        c = report["sources"][0]["counts"]
        self.assertEqual((c["loaded"], c["audit_skipped"], c["no_facts"], c["failed"]), (3, 1, 1, 0))
        self.assertFalse(list(self.index.glob("*.tmp")))

    def test_unparsable_page_fails_and_keeps_old_db(self):
        code, _, err = self.build()
        self.assertEqual(code, 0, err)
        db = self.index / "public-fusion-model.db"
        before = sha256(db)
        bad = self.raw / "pages" / "benactntyp-25395.html"
        text = bad.read_text(encoding="utf-8")
        bad.write_text(text.replace(">Foreign Table</th>", ">Parent</th>"), encoding="utf-8")
        code, out, err = self.build()
        self.assertNotEqual(code, 0)
        self.assertIn("benactntyp-25395.html", err)
        self.assertIn("missing headers ['Foreign Table']", err)
        self.assertEqual(sha256(db), before)
        self.assertFalse(list(self.index.glob("*.tmp")))
        report = self.entry()
        self.assertEqual(report["status"], "failed")
        (failure,) = report["sources"][0]["failures"]
        self.assertEqual(failure["source"], "P1")
        self.assertTrue(failure["file"].endswith("pages/benactntyp-25395.html"))
        self.assertEqual(report["sources"][0]["counts"]["failed"], 1)

    def test_size_limit_fails_build(self):
        from kb.build import build_p1

        report = build_p1(raw_dir=self.raw, index_dir=self.index, max_bytes=1000, jobs=1)
        self.assertEqual(report["status"], "failed")
        self.assertFalse((self.index / "public-fusion-model.db").exists())
        self.assertFalse(list(self.index.glob("*.tmp")))


if __name__ == "__main__":
    unittest.main()
