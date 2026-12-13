"""Story 1.5 — An agent that answers and cites: `kb guide` and the OKR-4 checker.

Run after `python3 -m kb build` (P1 and guides):  python3 -m unittest tests.test_guide -v
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kb import guide as guide_mod
from kb.guide import VIEWS, GuideError, card_examples, generate
from kb.paths import DATABASES, GUIDE, OUR_IMPLEMENTATION, REPO, SOURCES_MD
from kb.query.sql import run_sql
from tests import okr4

MODEL_DB = DATABASES["pub_model"][0]
GUIDES_DB = DATABASES["pub_guides"][0]
RECIPES = GUIDE / "recipes"


def kb_cli(*args: str) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, "-m", "kb", *args], cwd=REPO, capture_output=True,
                          text=True, timeout=600)
    return proc.returncode, proc.stdout, proc.stderr


def okr4_cli(*args: str) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, "-m", "tests.okr4", *args], cwd=REPO,
                          capture_output=True, text=True, timeout=600)
    return proc.returncode, proc.stdout, proc.stderr


class BuiltDBTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not MODEL_DB.exists() or not GUIDES_DB.exists():
            raise unittest.SkipTest("no databases: run `python3 -m kb build` first")


def scratch_guide(tmp: Path, impl: str | None = None) -> Path:
    """A guide dir with the real recipes and our-implementation.toml (or the text given)."""
    g = tmp / "guide"
    shutil.copytree(RECIPES, g / "recipes")
    if impl is None:
        shutil.copy(OUR_IMPLEMENTATION, g / "our-implementation.toml")
    else:
        (g / "our-implementation.toml").write_text(impl, encoding="utf-8")
    return g


# ---------------------------------------------------------------------------- kb guide


class TestGuide(BuiltDBTest):
    def test_opens_with_our_implementation_then_releases(self):  # INV-7a
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t))
            code, out, err = kb_cli("guide", "--guide-dir", str(g))
            self.assertEqual(code, 0, err)
            text = (g / "AGENT.md").read_text(encoding="utf-8")
        heads = re.findall(r"^## (.+)$", text, re.M)
        self.assertEqual(heads[0], "Our implementation")
        self.assertEqual(heads[1], "Releases of the public sources")
        first = text.split("\n## ")[1]
        for v in ("26D", "12.2", "PER PAY BEN OTA IRC SSP", "HDL SourceSystemOwner"):
            self.assertIn(v, first)
        self.assertIn("unconfirmed", first)
        rel = text.split("\n## ")[2]
        for sid in ("P1", "P2", "P3", "P4", "P5", "P6", "P7"):
            self.assertRegex(rel, rf"\*\*{sid} ")
        self.assertIn("11.1.7: differs from ours", rel)  # INV-7b: P6 is older

    def test_cards_and_rerun_identical(self):  # CAP-6
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t))
            self.assertEqual(kb_cli("guide", "--guide-dir", str(g))[0], 0)
            first = {p.name: p.read_bytes() for p in sorted(g.rglob("*.md"))}
            self.assertEqual(kb_cli("guide", "--guide-dir", str(g))[0], 0)
            second = {p.name: p.read_bytes() for p in sorted(g.rglob("*.md"))}
            self.assertEqual(first, second)
            self.assertEqual(sorted(p.name for p in (g / "sources").iterdir()),
                             [f"P{i}.md" for i in range(1, 8)])
            p3 = (g / "sources" / "P3.md").read_text(encoding="utf-8")
            self.assertFalse(list(g.rglob("*.tmp")))
        for want in ("G34705-18", "FA Latest", "Why it matters", "Preprocessing",
                     "hdl_attributes", "ai-parsed", "## Areas", "kb search", "p3-fahbo"):
            self.assertIn(want, p3)
        n = run_sql("SELECT count(*) FROM pub_guides.hdl_attributes WHERE method = 'ai-parsed'"
                    )[1][0][0]
        self.assertRegex(p3, rf"\| hdl_attributes \| [\d,]+ \| {n:,} \|")

    def test_committed_guide_is_current(self):  # a fresh run gives the committed bytes
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t))
            code, _out, err = kb_cli("guide", "--guide-dir", str(g))
            self.assertEqual(code, 0, err)
            fresh = {p.relative_to(g): p.read_bytes() for p in sorted(g.rglob("*.md"))}
        committed = {p.relative_to(GUIDE): p.read_bytes() for p in sorted(GUIDE.rglob("*.md"))}
        self.assertEqual(fresh, committed)

    def test_names_views_only_and_examples_run(self):
        texts = [GUIDE / "AGENT.md", *sorted((GUIDE / "sources").glob("*.md")),
                 *sorted(RECIPES.glob("*.md"))]
        for p in texts:
            text = p.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"\w+_rows\b", p)
            self.assertNotIn("sections_fts_content", text, p)
            self.assertNotIn("p1_section_text", text, p)
            for sql in card_examples(text):
                with self.subTest(file=p.name, sql=sql[:60]):
                    run_sql(sql)  # raises on an invalid example
        agent = (GUIDE / "AGENT.md").read_text(encoding="utf-8")
        for v in VIEWS:
            self.assertRegex(agent, rf"\*\*{v}\*\* \(", v)
        self.assertEqual(len(card_examples(agent)), len(VIEWS))

    def test_impl_missing_or_key_missing(self):  # INV-7a error rows
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t))
            (g / "our-implementation.toml").unlink()
            code, _out, err = kb_cli("guide", "--guide-dir", str(g))
            self.assertEqual(code, 2)
            self.assertIn("our-implementation.toml", err)
            self.assertFalse((g / "AGENT.md").exists())
        impl = OUR_IMPLEMENTATION.read_text(encoding="utf-8").replace(
            "[ebs_version]", "[ebs_versionX]")
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t), impl)
            code, _out, err = kb_cli("guide", "--guide-dir", str(g))
            self.assertEqual(code, 2)
            self.assertIn("ebs_version", err)
            self.assertFalse((g / "AGENT.md").exists())
            self.assertFalse((g / "sources").exists())

    def test_part_number_disagrees(self):  # CAP-6 error row
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t))
            src = Path(t) / "sources.md"
            src.write_text(SOURCES_MD.read_text(encoding="utf-8").replace(
                "(`fahbo`, G34705-18", "(`fahbo`, G34705-99"), encoding="utf-8")
            code, _out, err = kb_cli("guide", "--guide-dir", str(g), "--sources-md", str(src))
            self.assertEqual(code, 2)
            self.assertIn("P3", err)
            self.assertIn("G34705-99", err)
            self.assertFalse((g / "AGENT.md").exists())

    def test_size_limit_writes_nothing(self):  # INV-8d
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t))
            with mock.patch.object(guide_mod, "CARD_LIMIT", 1000):
                with self.assertRaises(GuideError) as cm:
                    generate(guide_dir=g)
            self.assertIn("P1.md", str(cm.exception))
            self.assertIn("characters", str(cm.exception))
            self.assertFalse((g / "AGENT.md").exists())
            self.assertFalse((g / "sources").exists())
            (g / "recipes" / "search.md").write_text("x" * 8001, encoding="utf-8")
            with self.assertRaises(GuideError) as cm:
                generate(guide_dir=g)
            self.assertIn("search.md", str(cm.exception))
            self.assertFalse((g / "AGENT.md").exists())

    # -- refused runs: exit 2, the error names the problem, existing files untouched

    def refused(self, mutate, want: str, sources_md: bool = False) -> None:
        """Generate once, apply `mutate(guide_dir, sources_md_path)`, rerun: exit 2, `want` in
        stderr, every existing file unchanged and no new file."""
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t))
            src = Path(t) / "sources.md"
            shutil.copy(SOURCES_MD, src)
            self.assertEqual(kb_cli("guide", "--guide-dir", str(g), "--sources-md", str(src))[0],
                             0)
            mutate(g, src)
            before = {p: p.read_bytes() for p in sorted(g.rglob("*")) if p.is_file()}
            code, _out, err = kb_cli("guide", "--guide-dir", str(g), "--sources-md", str(src))
            self.assertEqual(code, 2, err)
            self.assertIn(want, err)
            after = {p: p.read_bytes() for p in sorted(g.rglob("*")) if p.is_file()}
            self.assertEqual(before, after)

    @staticmethod
    def _edit(path: Path, old: str, new: str) -> None:
        text = path.read_text(encoding="utf-8")
        assert old in text, old
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_refused_invalid_toml(self):
        self.refused(lambda g, s: self._edit(g / "our-implementation.toml", 'value = "26D"',
                                             'value = "26D'), "not valid TOML")

    def test_refused_confirmed_not_boolean(self):
        self.refused(lambda g, s: self._edit(g / "our-implementation.toml",
                                             'value = "26D"\nconfirmed = false',
                                             'value = "26D"\nconfirmed = "no"'),
                     "fusion_release.confirmed must be true or false")

    def test_refused_sources_md_missing(self):
        self.refused(lambda g, s: s.unlink(), "missing")

    def test_refused_no_public_section(self):
        self.refused(lambda g, s: self._edit(s, "## Public", "## Published"),
                     "no '## Public' section")

    def test_refused_wrong_cell_count(self):
        self.refused(lambda g, s: self._edit(s, "| `oracle-hcm-extracts` |",
                                             "| `oracle-hcm-extracts` | extra |"),
                     "public row 'P7' has 7 cells, expected 6")

    def test_refused_source_not_listed(self):
        def drop_p7(g, s):
            lines = s.read_text(encoding="utf-8").splitlines(keepends=True)
            s.write_text("".join(l for l in lines if not l.startswith("| P7 |")),
                         encoding="utf-8")
        self.refused(drop_p7, "public source P7 that sources.md does not list")

    def test_refused_recipe_missing(self):
        self.refused(lambda g, s: (g / "recipes" / "fan-out.md").unlink(),
                     "fan-out.md: recipe missing")

    def test_refused_no_database(self):
        with tempfile.TemporaryDirectory() as t:
            g = scratch_guide(Path(t))
            empty = {a: (Path(t) / "none" / f"{a}.db", z) for a, (_p, z) in DATABASES.items()}
            with self.assertRaises(GuideError) as cm:
                generate(guide_dir=g, databases=empty)
            self.assertIn("no database found", str(cm.exception))
            self.assertFalse((g / "AGENT.md").exists())
            self.assertFalse((g / "sources").exists())

    def test_area_list_from_config(self):
        import tomllib
        areas = tomllib.loads((REPO / "kb" / "config" / "areas.toml").read_text())["areas"]
        agent = (GUIDE / "AGENT.md").read_text(encoding="utf-8")
        self.assertIn("`--area` one of " + ", ".join(areas) + ".", agent)

    def test_sizes(self):  # INV-8d on the committed files
        self.assertLessEqual(len((GUIDE / "AGENT.md").read_text(encoding="utf-8")), 24000)
        for p in (GUIDE / "sources").glob("*.md"):
            self.assertLessEqual(len(p.read_text(encoding="utf-8")), 6000, p)
        for p in RECIPES.glob("*.md"):
            self.assertLessEqual(len(p.read_text(encoding="utf-8")), 8000, p)

    def test_guide_imports_no_build_code(self):
        src = (REPO / "kb" / "guide.py").read_text(encoding="utf-8")
        self.assertNotRegex(src, r"kb\.build|from kb import build")
        self.assertNotIn("sqlite3.connect", src)


class TestRecipes(unittest.TestCase):
    def test_recipes_name_only_kb_commands(self):  # INV-8a
        for p in sorted(RECIPES.glob("*.md")):
            text = p.read_text(encoding="utf-8")
            for m in re.finditer(r"python3? -m (\S+)", text):
                self.assertEqual(m.group(1), "kb", f"{p.name}: {m.group(0)}")
            for word in ("sqlite3", "grep ", "cat ", "pdftotext", "curl ", ".db"):
                self.assertNotIn(word, text, f"{p.name} names {word!r}")
            for code in re.findall(r"`([^`\n]+)`", text):
                first = code.split()[0] if code.split() else ""
                if code.startswith("python3 -m kb "):
                    continue
                if first in ("python", "python3", "bash", "sh", "less", "head", "sed", "awk"):
                    self.fail(f"{p.name}: non-kb command `{code}`")

    def test_recipes_carry_the_lessons(self):
        search = (RECIPES / "search.md").read_text(encoding="utf-8")
        for want in ("comments", "--doc", "Few words", "kb cite-check --file", "NULL",
                     "description", "no internal confirmation", "release", "core-hr",
                     "OTA_", "BEN_", "PAY_"):
            self.assertIn(want, search)
        fan = (RECIPES / "fan-out.md").read_text(encoding="utf-8")
        for want in ("15", "NOT-FOUND", "LOOKED", "SECTION", "QUOTE", "ZONE",
                     "kb cite-check --file", "single-agent.md"):
            self.assertIn(want, fan)


# ------------------------------------------------------------------------- OKR-4 checker

GOOD = """# Q02 PER_ALL_PEOPLE_F.EMAIL_ADDRESS
## EBS meaning
- not-found: no P5 definition of the column. looked: kb search "email address" --doc p5-e59057
## Fusion holds it
- fact: Fusion keeps email addresses in PER_EMAIL_ADDRESSES. [public]
  cite: p1-oedmh#peremailaddresses-10682 | "This table stores email addresses of different types for a person."
## HDL attribute
- not-found: no Worker PersonEmail attribute list. looked: kb sql on pub_guides.hdl_attributes
## Extract reads
- not-found: no database item list. looked: kb search "email" --doc p7-fahex
## Back to EBS
- fact: The primary key is EMAIL_ADDRESS_ID. [public]
  cite: p1-oedmh#peremailaddresses-10682 | "PER_EMAIL_ADDRESSES_PK | EMAIL_ADDRESS_ID"
internal: no internal confirmation
release: ours Fusion 26D (unconfirmed); P1 is FA Latest
opened: p1-oedmh#peremailaddresses-10682, p3-fahbo#guidelines-for-deleting-worker-components
"""


class TestOkr4Checker(BuiltDBTest):
    def run_dir(self, answers: dict[str, str], *opts: str,
                partial: bool = True) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as t:
            for name, text in answers.items():
                (Path(t) / name).write_text(text, encoding="utf-8")
            return okr4_cli(t, *opts, *(["--partial"] if partial else []))

    def assert_fails(self, text: str, want: str, name: str = "Q02.md") -> str:
        code, out, err = self.run_dir({name: text})
        self.assertEqual(code, 1, out + err)
        self.assertIn(want, out)
        self.assertRegex(out, r"  FAIL\n")
        return out

    def test_empty_quote(self):
        self.assert_fails(GOOD.replace('| "EMAIL_ADDRESS_ID"', '| ""').replace(
            '"PER_EMAIL_ADDRESSES_PK | EMAIL_ADDRESS_ID"', '""'), "cite: has an empty quote")

    def test_unknown_section(self):
        self.assert_fails(GOOD.replace("cite: p1-oedmh#peremailaddresses-10682 | \"This",
                                       "cite: p1-oedmh#no-such-page | \"This"),
                          "FAIL p1-oedmh#no-such-page; zone: n/a; reason: no such section")

    def test_malformed_cite(self):
        self.assert_fails(GOOD.replace(
            'cite: p1-oedmh#peremailaddresses-10682 | "This table',
            'cite: p1-oedmh#peremailaddresses-10682 "This table'),
            "cite: must be 'cite: section_id | \"quote\"'")

    def test_missing_release(self):
        self.assert_fails(GOOD.replace("release: ours Fusion 26D (unconfirmed); P1 is FA Latest\n",
                                       ""), "no 'release:' line (INV-7b)")

    def test_p6_cited_without_p6_in_release(self):  # INV-7b
        p6 = GOOD.replace(
            "- fact: The primary key is EMAIL_ADDRESS_ID. [public]",
            "- fact: Coexistence defines a data mapping step (from P6, an older release). [public]\n"
            "  cite: p6-e20378#coexistence-for-hcm-offering-overview | \"Define Data Mapping for "
            "Coexistence\"\n- fact: The primary key is EMAIL_ADDRESS_ID. [public]")
        self.assert_fails(p6, "cites p6-e20378 (P6, release 11.1.7, differs from ours)")
        code, out, err = self.run_dir({"Q02.md": p6.replace("P1 is FA Latest",
                                                            "P6 is 11.1.7 (older)")})
        self.assertEqual(code, 0, out + err)

    def test_incomplete_set_needs_partial(self):
        code, out, _ = self.run_dir({"Q02.md": GOOD}, partial=False)
        self.assertEqual(code, 1)
        self.assertIn("FAIL: use --partial for a subset", out)
        self.assertEqual(self.run_dir({"Q02.md": GOOD})[0], 0)

    def test_two_bad_headers(self):
        code, out, _ = self.run_dir({"Q01.md": "Q01 no hash\n", "Q02.md": "nothing\n"})
        self.assertEqual(code, 1)
        self.assertEqual(out.count("first line must be '# Qnn TABLE.COLUMN'"), 2)
        self.assertNotIn("answered twice", out)

    def test_header_column_differs(self):
        self.assert_fails(GOOD.replace("# Q02 PER_ALL_PEOPLE_F.EMAIL_ADDRESS",
                                       "# Q02 PER_ALL_PEOPLE_F.EMAIL_ADDR"),
                          "Q02 asks PER_ALL_PEOPLE_F.EMAIL_ADDRESS, the answer names "
                          "PER_ALL_PEOPLE_F.EMAIL_ADDR")

    def test_quote_one_word_altered(self):
        self.assert_fails(GOOD.replace("stores email addresses", "stores mail addresses"),
                          "reason: quote not found")

    def test_internal_fact_without_internal_db(self):
        # No internal database exists, so an [internal] fact cannot cite an internal section;
        # a public citation labelled [internal] is a zone mismatch (INV-6a). Fail either way.
        out = self.assert_fails(GOOD.replace("in PER_EMAIL_ADDRESSES. [public]",
                                             "in PER_EMAIL_ADDRESSES. [internal]"),
                                "fact labelled [internal] cites a public section")
        self.assertIn("line 5", out)

    def test_questions_option(self):
        with tempfile.TemporaryDirectory() as t:
            qs = Path(t) / "trap.md"
            qs.write_text("| Q02 | PER_ALL_PEOPLE_F.EMAIL_ADDRESS | PER | core-hr |\n",
                          encoding="utf-8")
            code, out, err = self.run_dir({"Q02.md": GOOD}, "--questions", str(qs),
                                          partial=False)
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 answer(s) for 1 questions", out)

    def test_pass(self):
        code, out, err = self.run_dir({"Q02.md": GOOD})
        self.assertEqual(code, 0, out + err)
        self.assertRegex(out, r"Q02 +PER_ALL_PEOPLE_F.EMAIL_ADDRESS +2 +3 +2/2 +1  PASS")
        self.assertIn("citations: 2/2 PASS", out)
        self.assertIn("not-found lines 3; sections opened but not cited 1", out)

    def test_fact_without_cite_or_zone(self):  # INV-6a
        no_cite = GOOD.replace(
            '  cite: p1-oedmh#peremailaddresses-10682 | "PER_EMAIL_ADDRESSES_PK | '
            'EMAIL_ADDRESS_ID"\n', "")
        code, out, _ = self.run_dir({"Q02.md": no_cite})
        self.assertEqual(code, 1)
        self.assertIn("fact without cite:", out)
        no_zone = GOOD.replace("in PER_EMAIL_ADDRESSES. [public]", "in PER_EMAIL_ADDRESSES.")
        code, out, _ = self.run_dir({"Q02.md": no_zone})
        self.assertEqual(code, 1)
        self.assertIn("line 5: fact without zone", out)

    def test_public_only_must_say_so(self):  # INV-6d
        code, out, _ = self.run_dir({"Q02.md": GOOD.replace(
            "internal: no internal confirmation\n", "")})
        self.assertEqual(code, 1)
        self.assertIn("no internal confirmation", out)

    def test_bad_quote(self):
        code, out, _ = self.run_dir({"Q02.md": GOOD.replace(
            "of different types for a person.", "of every kind for a person.")})
        self.assertEqual(code, 1)
        self.assertIn("FAIL p1-oedmh#peremailaddresses-10682", out)
        self.assertIn("quote not found", out)

    def test_not_found_without_looked(self):
        code, out, _ = self.run_dir({"Q02.md": GOOD.replace(
            ". looked: kb search \"email\" --doc p7-fahex", ".")})
        self.assertEqual(code, 1)
        self.assertIn("not-found without 'looked:'", out)

    def test_card_line_missing_and_unknown_question(self):
        text = GOOD.replace("## Extract reads\n- not-found: no database item list. looked: "
                            "kb search \"email\" --doc p7-fahex\n", "")
        code, out, _ = self.run_dir({"Q02.md": text, "Q11.md": GOOD.replace("Q02", "Q11")})
        self.assertEqual(code, 1)
        self.assertIn("card line 'Extract reads' missing", out)
        self.assertIn("Q11 is not in the question set", out)

    def test_parse_and_questions(self):
        qs = okr4.load_questions()
        self.assertEqual(len(qs), 10)
        self.assertEqual(qs["Q10"], "OTA_DELEGATE_BOOKINGS.DATE_BOOKING_PLACED")
        a = okr4.parse_answer(GOOD)
        self.assertEqual((a.qid, len(a.facts), len(a.not_found)), ("Q02", 2, 3))
        self.assertEqual(a.citations[1], ("p1-oedmh#peremailaddresses-10682",
                                          "PER_EMAIL_ADDRESSES_PK | EMAIL_ADDRESS_ID"))

    def test_batches_of_50(self):
        cites = [("p1-oedmh#peremailaddresses-10682", "EMAIL_ADDRESS_ID")] * 51
        res = okr4.cite_check(cites)
        self.assertEqual(len(res), 51)
        self.assertTrue(all(ok for ok, _l in res))

    def test_missing_dir(self):
        self.assertEqual(okr4_cli("/nonexistent/okr4")[0], 2)


if __name__ == "__main__":
    unittest.main()
