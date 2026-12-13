"""AI extraction jobs (CAP-4, AD-8): one job per page for each kind code cannot read.

Kinds (prompt and row format: kb/config/extraction/<kind>.md):
- p3-attributes: P3 pages printing an attribute table, found by its header row (a first
  column naming an attribute: `HCM Data Loader Attribute | Alternative User Key Attributes |
  Functional Description`, `Attribute | Value`, … 16 shapes). A table continued over a page
  break repeats its header, so each page is its own job.
- p6-mappings: P6 pages printing a table on a page that speaks of E-Business Suite,
  PeopleSoft or mapping (the extractor keeps only rows that state a mapping; a page without
  one is an `empty` job).
- table-column: P3–P6 pages naming an explicit `TABLE.COLUMN` (upper case, a `_` in the
  table name).
- glossary: glossary pages whose layout the code parser rejects (kb/build/code_facts.py).

Every job: job_id `<doc_id>:<page>:<kind>`, the section holding the page top, `tier` (haiku
first; a job whose rows fail the checks is queued again at `larger`).
"""

from __future__ import annotations

import re


KINDS = ("p3-attributes", "p6-mappings", "table-column", "glossary")
TIERS = ("haiku", "larger")

P3_DOC = "p3-fahbo"
P6_DOC = "p6-e20378"
TABLE_COLUMN_SOURCES = ("P3", "P4", "P5", "P6")

_CELLS = re.compile(r"\s{3,}")
_ATTR_HEAD = re.compile(r"\bAttribute")
_TABLE_ROW = re.compile(r"^ {0,14}\S.*?\S {3,}\S")
_FOOTER = re.compile(r"\d+-\d+\s*$")
_MAPPING_WORDS = re.compile(r"E-Business|PeopleSoft|\bmap", re.I)
TABLE_COLUMN = re.compile(r"(?<![\w.$])[A-Z][A-Z0-9$#]*_[A-Z0-9_$#]+\.[A-Z][A-Z0-9_$#]*(?![\w(])")


def job_id(doc_id: str, page: int, kind: str) -> str:
    return f"{doc_id}:{page}:{kind}"


def attribute_table_headers(layout_page: str) -> list[str]:
    """Header rows of attribute tables on one layout page (cells joined with ' | ')."""
    out = []
    for line in layout_page.split("\n"):
        s = line.strip()
        cells = [c for c in _CELLS.split(s) if c]
        if len(cells) >= 2 and _ATTR_HEAD.search(cells[0]) and len(s) < 200 \
                and not re.search(r"[.,:]$", s):
            out.append(" | ".join(cells))
    return out


def p6_mapping_table(layout_page: str) -> bool:
    rows = [l for l in layout_page.split("\n")
            if _TABLE_ROW.match(l) and not _FOOTER.search(l) and "...." not in l]
    return len(rows) >= 2 and bool(_MAPPING_WORDS.search(layout_page))


def table_column_names(plain_page: str) -> list[str]:
    return sorted(set(TABLE_COLUMN.findall(plain_page)))


def detect(doc_id: str, source_id: str, layout: list[str], plain: list[str],
           glossary_pages: set[int]) -> list[dict]:
    """Jobs of one PDF: {page, kind, why} in page order (kinds in KINDS order)."""
    jobs = []
    for p in range(1, len(layout) + 1):
        if doc_id == P3_DOC:
            heads = attribute_table_headers(layout[p - 1])
            if heads:
                jobs.append({"page": p, "kind": "p3-attributes",
                             "why": "attribute table header: " + "; ".join(sorted(set(heads)))})
        if doc_id == P6_DOC and p6_mapping_table(layout[p - 1]):
            jobs.append({"page": p, "kind": "p6-mappings",
                         "why": "table on a page about E-Business Suite, PeopleSoft or mapping"})
        if source_id in TABLE_COLUMN_SOURCES:
            names = table_column_names(plain[p - 1])
            if names:
                jobs.append({"page": p, "kind": "table-column",
                             "why": "names " + ", ".join(names)})
        if p in glossary_pages:
            jobs.append({"page": p, "kind": "glossary",
                         "why": "glossary page does not fit the term/definition layout"})
    return jobs
