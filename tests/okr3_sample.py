"""OKR-3 spot check: 20 ai-parsed rows (fixed seed) with document, page and quote.

    python3 tests/okr3_sample.py [--seed 3] [--n 20]

Prints each sampled row's table, document, physical PDF page, section, key and the text the
row states, then its citation as `(file: <path>, section: <section title>, page: <PDF page>
(printed <label>))` and the `kb cite-check` result for (section_id, key name), so Kamal can
open the PDF at that page and mark each row match / no match
(OKR-3: at least 19 of 20 shall match). Rows are drawn from every ai-parsed row of
public-guides.db, sorted by id, with a fixed seed, so the same build gives the same sample.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kb.query import cite  # noqa: E402
from kb.query.sql import run_sql  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
KEY = {"hdl_attributes": "attribute", "stated_mappings": "name", "glossary": "term"}


def printed_label(pdf: Path, page: int) -> str | None:
    """The page number printed in the footer (last line that is only a number or N-M)."""
    text = subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(pdf),
                           "-"], capture_output=True, text=True).stdout
    labels = re.findall(r"^\s*(\d+(?:-\d+)?|[A-Za-z]+-\d+)\s*$", text, re.M)
    return labels[-1] if labels else None

QUERIES = {
    "hdl_attributes": "SELECT section_id, page, position, object, attribute, alt_user_keys, "
                      "description, value, extra, model FROM pub_guides.hdl_attributes WHERE "
                      "method = 'ai-parsed' ORDER BY section_id, page, position",
    "stated_mappings": "SELECT section_id, page, position, kind, name, description, quote, extra, "
                       "model FROM pub_guides.stated_mappings WHERE method = 'ai-parsed' "
                       "ORDER BY section_id, page, kind, position",
    "glossary": "SELECT section_id, page, position, term, definition, model FROM "
                "pub_guides.glossary WHERE method = 'ai-parsed' ORDER BY section_id, page, "
                "position",
}


def rows() -> list[tuple[str, dict]]:
    out = []
    for table, sql in QUERIES.items():
        cols, data, _ = run_sql(sql, max_rows=10**7)
        out.extend((table, dict(zip(cols, r))) for r in data)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args(argv)
    pool = rows()
    if not pool:
        print("no ai-parsed rows: run the extraction and `python3 -m kb build --source guides`")
        return 1
    sample = random.Random(a.seed).sample(pool, min(a.n, len(pool)))
    docs = {d: (t, pn, rel, path) for d, t, pn, rel, path in run_sql(
        "SELECT doc_id, title, part_number, release, raw_path FROM pub_guides.documents "
        "ORDER BY doc_id")[1]}
    titles = dict(run_sql("SELECT section_id, title FROM pub_guides.sections ORDER BY section_id",
                          max_rows=10**7)[1])
    cites = [(r["section_id"], r[KEY[t]]) for t, r in sample]
    out, _ok = cite.check(cites)
    verdicts = [ln.split(" ", 1)[0] for ln in out.splitlines() if ln.startswith(("PASS", "FAIL"))]
    print(f"OKR-3 sample: {len(sample)} of {len(pool):,} ai-parsed rows (seed {a.seed})\n")
    for n, (table, r) in enumerate(sample, 1):
        doc = r["section_id"].split("#")[0]
        title, part, release, path = docs[doc]
        print(f"[{n:2}] {table}  doc {doc} ({path})  page {r['page']}")
        print(f"     section: {r['section_id']}")
        for k, v in r.items():
            if k in ("section_id", "page", "position") or v is None:
                continue
            if k == "extra":
                v = json.dumps(json.loads(v), ensure_ascii=False)
            print(f"     {k}: {v}")
        label = printed_label(REPO / path, r["page"])
        key = r[KEY[table]]
        page = f"{r['page']}" + (f" (printed {label})" if label else "")
        print(f"     cite: (file: {path}, section: {titles.get(r['section_id'], '?')}, "
              f"page: {page})")
        print(f"     cite-check: {verdicts[n - 1]}  kb cite-check '{r['section_id']}' "
              f"{json.dumps(key, ensure_ascii=False)}")
        print("     match? [ ]")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
