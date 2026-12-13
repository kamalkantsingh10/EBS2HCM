"""Story — Bounded query commands: search, path, cite-check, sql limits, OKR-2.

Run after `python3 -m kb build` (P1 and guides):  python3 -m unittest tests.test_query -v
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kb.paths import DATABASES, REPO, SCHEMA
from kb.query import cite as cite_mod
from kb.query import path as path_mod
from kb.query import search as search_mod
from kb.query import show as show_mod
from kb.query import sql as sql_mod
from kb.query.path import MAX_HOPS, NoPath, find_path
from kb.query.search import MAX_HITS, MAX_SNIPPET, search
from kb.query.sql import (CUT_MARK, MAX_CELL, MAX_OUTPUT, QueryError, format_blocks, format_tsv,
                          run_sql)
from tests import okr2

MODEL_DB = DATABASES["pub_model"][0]
GUIDES_DB = DATABASES["pub_guides"][0]


def kb_cli(*args: str, stdin: str | None = None) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, "-m", "kb", *args], cwd=REPO, capture_output=True,
                          text=True, input=stdin, timeout=600)
    return proc.returncode, proc.stdout, proc.stderr


def q(sql: str) -> list[tuple]:
    return run_sql(sql, max_rows=10**7)[1]


def blocks(out: str) -> list[dict]:
    """Parse 'key: value' blocks (search, path) into dicts; the footer block is dropped."""
    res = []
    for blk in out.rstrip("\n").split("\n\n"):
        if blk.startswith("--"):
            continue
        d = {}
        for line in blk.split("\n"):
            k, _, v = line.partition(": ")
            d[k] = v
        res.append(d)
    return res


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class BuiltDBTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not MODEL_DB.exists() or not GUIDES_DB.exists():
            raise unittest.SkipTest("no databases: run `python3 -m kb build` first")


# ------------------------------------------------------------------------------ CAP-3 search


class TestSearch(BuiltDBTest):
    def test_prose_search(self):
        code, out, err = kb_cli("search", "source key")
        self.assertEqual(code, 0, err)
        hits = blocks(out)
        self.assertEqual(len(hits), MAX_HITS)
        for h in hits:
            self.assertEqual(list(h), ["section_id", "zone", "document", "heading", "snippet"])
            self.assertRegex(h["zone"], r"^public \((pub_model|pub_guides)\)   area: [a-z-]+$")
            self.assertRegex(h["document"], r"\((p\d-[a-z0-9]+)\), pages (n/a|\d+(-\d+)?)$")
            self.assertLessEqual(len(h["snippet"]), MAX_SNIPPET)
            self.assertNotRegex(h["snippet"], r"\s\s")
        sids = [h["section_id"] for h in hits]
        self.assertTrue(any(s.startswith("p2-fahdl#") for s in sids), sids)
        self.assertIn("p2-fahdl#source-keys", sids)
        footer = out.rstrip("\n").split("\n")[-1]
        self.assertRegex(footer, r"^-- hits 1-10 of \d+; zone: public \(pub_guides\), "
                                 r"public \(pub_model\); next: --page 2$")

    def test_order_within_a_database(self):
        out = search("source key", doc="p2-fahdl")
        sids = [h["section_id"] for h in blocks(out)]
        expected = [r[0] for r in q(
            "SELECT s.section_id FROM pub_guides.sections_fts JOIN pub_guides.section_rows s "
            "ON s.section_no = sections_fts.rowid WHERE sections_fts MATCH '\"source\" AND "
            "\"key\"' AND s.doc_id = 'p2-fahdl' ORDER BY bm25(sections_fts), s.section_id "
            "LIMIT 10")]
        self.assertEqual(sids, expected)
        self.assertIn("zone: public (pub_guides)", out.split("\n")[-2])
        self.assertNotIn("pub_model", out)

    def test_filters_and_paging(self):
        out = search("source key", area="payroll")
        for h in blocks(out):
            self.assertTrue(h["zone"].endswith("area: payroll"), h)
        p1 = [h["section_id"] for h in blocks(search("source key", area="payroll"))]
        p2 = [h["section_id"] for h in blocks(search("source key", area="payroll", page=2))]
        with mock.patch.object(search_mod, "MAX_HITS", 2 * MAX_HITS):
            first20 = [h["section_id"] for h in blocks(search("source key", area="payroll"))]
        self.assertEqual(p1 + p2, first20)
        self.assertIn("-- hits 11-20 of ", search("source key", area="payroll", page=2))
        for h in blocks(search("source key", doc="p2-fahdl")):
            self.assertTrue(h["section_id"].startswith("p2-fahdl#"))

    def test_unknown_filter_refused(self):
        code, out, err = kb_cli("search", "key", "--area", "hr")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("core-hr, payroll", err)
        code, out, err = kb_cli("search", "key", "--doc", "p9-x")
        self.assertEqual(code, 2)
        self.assertIn("p1-oedmh, p2-fahdl", err)

    def test_raw_input(self):
        code, out, err = kb_cli("search", "PER_ALL_PEOPLE_F.PERSON_ID")
        self.assertEqual(code, 0, err)
        self.assertTrue(blocks(out))
        for h in blocks(out):
            self.assertRegex(h["snippet"], r"(?i)PER_ALL_PEOPLE_F\W+PERSON_ID")
        code, out, err = kb_cli("search", "--fts", "NEAR(source key, 3)", "--doc", "p2-fahdl")
        self.assertEqual(code, 0, err)
        self.assertTrue(blocks(out))
        code, out, err = kb_cli("search", "--fts", "source NEAR(")
        self.assertEqual(code, 2)
        self.assertIn("FTS5", err)
        code, out, err = kb_cli("search", "--fts", '"abc')  # unterminated string
        self.assertEqual(code, 2)
        self.assertIn("refused: bad FTS5 expression", err)
        self.assertEqual(search_mod.build_match("fts_text: NEAR(source key, 3)", raw=True)[1],
                         ["source", "key"])
        code, out, err = kb_cli("search", 'a "b')  # unbalanced quote: still a valid query
        self.assertEqual(code, 0, err)

    def test_no_hits(self):
        code, out, err = kb_cli("search", "zzqqxxnotaword")
        self.assertEqual(code, 0, err)
        self.assertTrue(out.startswith("-- 0 hits"))

    def test_snippet_window(self):
        text = "word " * 200 + "Target here " + "tail " * 200
        s = search_mod.snippet(text, ["target"])
        self.assertLessEqual(len(s), MAX_SNIPPET)
        self.assertTrue(s.startswith("…") and s.endswith("…"))
        self.assertIn("Target here", s)
        self.assertEqual(search_mod.snippet("a  b\n c", ["zz"]), "a b c")


# ------------------------------------------------------------------------------ CAP-2 path


class TestPath(BuiltDBTest):
    def test_path(self):
        code, out, err = kb_cli("path", "PER_ALL_ASSIGNMENTS_M", "PER_ALL_PEOPLE_F")
        self.assertEqual(code, 0, err)
        hops = blocks(out)
        self.assertTrue(1 <= len(hops) <= MAX_HOPS)
        self.assertEqual(hops[0]["src"], "fusion:table:PER_ALL_ASSIGNMENTS_M")
        self.assertEqual(hops[-1]["dst"], "fusion:table:PER_ALL_PEOPLE_F")
        for a, b in zip(hops, hops[1:]):
            self.assertEqual(a["dst"], b["src"])
        for h in hops:
            self.assertEqual(list(h), ["hop", "src", "dst", "kind", "detail", "section_id",
                                       "zone"])
            self.assertEqual(h["zone"], "public (pub_model)")
            kind, direction = re.match(r"(\S+)   direction: ([→←]) ", h["kind"]).groups()
            src, dst = (h["src"], h["dst"]) if direction == "→" else (h["dst"], h["src"])
            n = q(f"SELECT count(*) FROM pub_model.edges WHERE src = '{src}' AND dst = '{dst}' "
                  f"AND kind = '{kind}' AND section_id = '{h['section_id']}'")[0][0]
            self.assertGreaterEqual(n, 1, h)
        # shortest: nothing within one hop fewer
        with mock.patch.object(path_mod, "MAX_HOPS", len(hops) - 1):
            with self.assertRaises(NoPath):
                find_path("PER_ALL_ASSIGNMENTS_M", "PER_ALL_PEOPLE_F")

    def test_foreign_key_hops(self):
        out = path_mod.path("BEN_PRTT_ENRT_ACTN", "BEN_POPL_ACTN_TYP_F")
        hops = blocks(out)
        self.assertEqual([h["dst"] for h in hops],
                         ["fusion:table:BEN_ACTN_TYP", "fusion:table:BEN_POPL_ACTN_TYP_F"])
        self.assertTrue(hops[0]["kind"].startswith("foreign_key   direction: →"))
        self.assertTrue(hops[1]["kind"].startswith("foreign_key   direction: ←"))
        self.assertEqual(hops[0]["detail"], "ACTN_TYP_ID")

    def test_names(self):
        for a in ("PER_ALL_PEOPLE_F.PERSON_ID", "per_all_people_f.person_id",
                  "fusion:column:PER_ALL_PEOPLE_F.PERSON_ID"):
            start, end, hops = find_path(a, "PER_ALL_PEOPLE_F")
            self.assertEqual(start, "fusion:column:PER_ALL_PEOPLE_F.PERSON_ID")
            self.assertEqual(end, "fusion:table:PER_ALL_PEOPLE_F")
            self.assertEqual(len(hops), 1)
        code, out, err = kb_cli("path", "NO_SUCH_TABLE", "PER_ALL_PEOPLE_F")
        self.assertEqual(code, 2)
        self.assertIn("no node 'NO_SUCH_TABLE'", err)

    def test_ambiguous_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "x.db"
            con = sqlite3.connect(db)
            con.executescript(SCHEMA.read_text(encoding="utf-8"))
            con.execute("INSERT INTO fusion_tables (table_name, object_type, section_id, method, "
                        "zone) VALUES ('PER_X', 'TABLE', 'p1-x#perx', 'parsed', 'public')")
            con.execute("INSERT INTO node_rows VALUES ('ebs:table:PER_X', 'ebs', 'table', "
                        "'PER_X', 'p1-x#perx', 'parsed', 'public')")
            con.commit()
            con.close()
            with self.assertRaises(QueryError) as cm:
                find_path("per_x", "PER_X", databases={"pub_model": (db, "public")})
            self.assertIn("ebs:table:PER_X, fusion:table:PER_X", str(cm.exception))

    def test_no_path(self):
        code, out, err = kb_cli("path", "ANC_ABSENCE_AGREEMENTS_F", "PER_ALL_PEOPLE_F")
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith(f"-- no path within {MAX_HOPS} hops"))


# ------------------------------------------------------------------------------ INV-8c cite-check


class TestCiteCheck(BuiltDBTest):
    def test_quote_copied_from_show(self):
        for sid in ("p2-fahdl#source-keys", "p1-oedmh#perallpeoplef-17159"):
            body = show_mod.show(sid).split("\n\n", 1)[1]
            line = max(body.split("\n")[:40], key=len)
            code, out, err = kb_cli("cite-check", sid, line)
            self.assertEqual(code, 0, out + err)
            self.assertTrue(out.startswith(f"PASS {sid}; zone: public ("), out)
            words = line.split(" ")
            i = next(k for k, w in enumerate(words) if re.fullmatch(r"[A-Za-z]{3,}", w))
            words[i] = "zqxj" + words[i]
            code, out, err = kb_cli("cite-check", sid, " ".join(words))
            self.assertEqual(code, 1)
            self.assertIn("reason: quote not found", out)

    def test_quote_across_lines_and_curly_quotes(self):
        code, out, err = kb_cli(
            "cite-check", "p2-fahdl#source-keys",
            "Source keys are supported only for  integration-enabled business objects.")
        self.assertEqual(code, 0, out)
        self.assertEqual(cite_mod.normalise("You’re  ‘a’\n“b”"), "You're 'a' \"b\"")

    def test_input_forms_and_order(self):
        cites = ("p2-fahdl#no-such\tSource\n"
                 "p2-fahdl#source-keys\tA source key is the ID\n\n"
                 "p1-oedmh#perallpeoplef-17159\n")
        code, out, err = kb_cli("cite-check", stdin=cites)
        self.assertEqual(code, 1)
        lines = out.splitlines()
        self.assertEqual([l.split(";")[0] for l in lines[:3]],
                         ["FAIL p2-fahdl#no-such", "PASS p2-fahdl#source-keys",
                          "PASS p1-oedmh#perallpeoplef-17159"])
        self.assertIn("reason: no such section", lines[0])
        self.assertIn("section exists (no quote)", lines[2])
        self.assertEqual(lines[3], "-- 3 citations: 2 pass, 1 fail")
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", encoding="utf-8") as f:
            f.write(cites)
            f.flush()
            code2, out2, _ = kb_cli("cite-check", "--file", f.name)
        self.assertEqual((code2, out2), (code, out))

    def test_missing_database_is_refused(self):
        dbs = {"pub_model": (Path("/nonexistent/x.db"), "public")}
        with self.assertRaises(QueryError) as cm:
            cite_mod.check([("p2-fahdl#source-keys", "")], databases=dbs)
        self.assertIn("no database found", str(cm.exception))

    def test_too_many(self):
        code, out, err = kb_cli("cite-check", stdin="p2-fahdl#source-keys\n" * 51)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("at most 50", err)
        code, out, err = kb_cli("cite-check", stdin="p2-fahdl#source-keys\n" * 50)
        self.assertEqual(code, 0, err)


# ------------------------------------------------------------------------------ INV-8b sql limits


class TestSqlLimits(BuiltDBTest):
    def test_cell_and_output_caps(self):
        code, out, err = kb_cli("sql", "select * from fusion_view_sql order by view_name")
        self.assertEqual(code, 0, err)
        self.assertLessEqual(len(out), MAX_OUTPUT)
        lines = out.rstrip("\n").split("\n")
        self.assertRegex(lines[-1], r"^-- truncated: first \d+ rows shown \(output limit "
                                    r"48,000 chars\)")
        ncols = lines[0].count("\t")
        for line in lines[1:-1]:
            self.assertEqual(line.count("\t"), ncols)  # whole rows only
            for cell in line.split("\t"):
                m = re.search(r"…\[\+(\d+) chars; read it with kb show\]$", cell)
                if m:  # the cut is on the value; TSV escapes (\\n, \\t, \\\\) come after
                    value = re.sub(r"\\(.)", lambda e: {"n": "\n", "t": "\t"}.get(e.group(1),
                                                                               e.group(1)),
                                   cell[: -len(m.group(0))])
                    self.assertEqual(len(value), MAX_CELL)
        self.assertIn("read it with kb show]", out)
        code, out, err = kb_cli("sql", "--blocks", "select * from fusion_view_sql "
                                                   "order by view_name")
        self.assertEqual(code, 0, err)
        self.assertLessEqual(len(out), MAX_OUTPUT)
        self.assertIn("-- truncated:", out.splitlines()[-1])

    def test_wrong_column_lists_real_columns(self):
        code, out, err = kb_cli("sql", "select heading from pub_guides.sections s "
                                       "join pub_guides.hdl_examples h using (section_id)")
        self.assertEqual(code, 2)
        self.assertIn("no such column: heading", err)
        self.assertIn("columns of pub_guides.sections: section_no, section_id,", err)
        self.assertIn("columns of pub_guides.hdl_examples: section_id, position,", err)

    def test_formatters(self):
        long = "x" * (MAX_CELL + 5)
        out = format_tsv(["a"], [(long,)], False)
        self.assertEqual(out.split("\n")[1], "x" * MAX_CELL + CUT_MARK.format(n=5))
        out = format_blocks(["a"], [(long,)], False)
        self.assertTrue(out.startswith("a: " + "x" * MAX_CELL + "…[+5 chars"))
        rows = [("y" * 900,)] * 200
        for fmt in (format_tsv, format_blocks):
            out = fmt(["a"], rows, False)
            self.assertLessEqual(len(out), MAX_OUTPUT)
            self.assertIn("-- truncated: first ", out.splitlines()[-1])
        out = format_tsv(["a"], [("short",)], False, zones="public (pub_model)")
        self.assertEqual(out, "a\nshort\n-- 1 row; zone: public (pub_model)\n")


# ------------------------------------------------------------------------------ AD-7 read-only


class TestReadOnly(BuiltDBTest):
    def test_every_command_connection_refuses_writes(self):
        real = sql_mod.connect
        seen = []

        def checked(*a, **kw):
            con = real(*a, **kw)
            for stmt in ("DELETE FROM pub_model.fusion_tables",
                         "DELETE FROM pub_guides.section_rows",
                         "CREATE TABLE pub_guides.x (a)"):
                with self.assertRaises(sqlite3.DatabaseError):
                    con.execute(stmt)
            seen.append(1)
            return con

        before = (sha256(MODEL_DB), sha256(GUIDES_DB))
        with mock.patch.object(search_mod, "connect", checked), \
                mock.patch.object(path_mod, "connect", checked), \
                mock.patch.object(show_mod, "connect", checked):
            search("source key")
            path_mod.path("PER_ALL_PEOPLE_F.PERSON_ID", "PER_ALL_PEOPLE_F")
            cite_mod.check([("p2-fahdl#source-keys", "Source Keys")])
        self.assertEqual(len(seen), 3)
        self.assertEqual((sha256(MODEL_DB), sha256(GUIDES_DB)), before)

    def test_show_exit_codes(self):
        code, out, err = kb_cli("show", "p2-fahdl#source-keys", "--page", "99")
        self.assertEqual(code, 2)
        self.assertIn("out of range", err)
        self.assertEqual(kb_cli("show", "p1-oedmh#no-such-page")[0], 1)

    def test_help_lists_commands(self):
        code, out, err = kb_cli("--help")
        self.assertEqual(code, 0, err)
        cmds = re.search(r"\{([a-z,-]+)\}", out).group(1).split(",")
        self.assertEqual(cmds, ["build", "ai-queue", "ai-collect", "search", "show", "sql",
                                "path", "cite-check", "guide"])
        for c in ("search", "path", "cite-check", "sql"):
            code, out, err = kb_cli(c, "--help")
            self.assertEqual(code, 0, err)
        self.assertIn("48,000", kb_cli("sql", "--help")[1])
        self.assertIn("300", kb_cli("search", "--help")[1])
        self.assertIn("6 hops", kb_cli("path", "--help")[1])
        self.assertIn("50", kb_cli("cite-check", "--help")[1])


# ------------------------------------------------------------------------------ OKR-2


class TestOKR2(BuiltDBTest):
    def test_fixed_set_identical_and_bounded(self):
        lines = okr2.load_queries()
        self.assertEqual(len(lines), 30)
        cmds = [l.split()[0] for l in lines]
        self.assertEqual({c: cmds.count(c) for c in set(cmds)},
                         {"search": 8, "sql": 6, "show": 6, "path": 5, "cite-check": 5})
        runs = [okr2.run_all(lines) for _ in range(3)]
        self.assertEqual(okr2.compare(lines, runs), [])
        for rec in runs[0]:
            self.assertNotEqual(rec["stdout"] + rec["stderr"], b"", rec["line"])
            if rec["exit"]:
                self.assertIn(rec["exit"], (1, 2), rec["line"])

    def test_runner_names_differences(self):
        lines = ["search zzqqxxnotaword", "show p2-fahdl#source-keys"]
        runs = [okr2.run_all(lines), okr2.run_all(lines)]
        runs[1][1] = {**runs[1][1], "stdout": runs[1][1]["stdout"] + b"x"}
        self.assertEqual(okr2.compare(lines, runs),
                         ["DIFF #2 run 2 vs run 1: show p2-fahdl#source-keys"])
        saved = okr2._decode(okr2._encode(runs[0]))
        self.assertEqual(okr2.compare(lines, [runs[0]], saved), [])


if __name__ == "__main__":
    unittest.main()
