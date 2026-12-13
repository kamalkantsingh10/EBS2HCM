"""OKR-3 spot check: 20 ai-parsed rows (fixed seed) with document, page and quote.

    python3 tests/okr3_sample.py [--seed 3] [--n 20]

Prints each sampled row's table, document, physical PDF page, section, key and the text the
row states, so Kamal can open the PDF at that page and mark each row match / no match
(OKR-3: at least 19 of 20 shall match). Rows are drawn from every ai-parsed row of
public-guides.db, sorted by id, with a fixed seed, so the same build gives the same sample.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kb.query.sql import run_sql  # noqa: E402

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
    docs = dict(run_sql("SELECT doc_id, raw_path FROM pub_guides.documents ORDER BY doc_id")[1])
    print(f"OKR-3 sample: {len(sample)} of {len(pool):,} ai-parsed rows (seed {a.seed})\n")
    for n, (table, r) in enumerate(sample, 1):
        doc = r["section_id"].split("#")[0]
        print(f"[{n:2}] {table}  doc {doc} ({docs.get(doc)})  page {r['page']}")
        print(f"     section: {r['section_id']}")
        for k, v in r.items():
            if k in ("section_id", "page", "position") or v is None:
                continue
            if k == "extra":
                v = json.dumps(json.loads(v), ensure_ascii=False)
            print(f"     {k}: {v}")
        print("     match? [ ]")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
