"""`kb search`: FTS5 prose search over every attached database's `sections_fts` (CAP-3, AD-7).

Each database is searched on its own (databases are attached side by side, never merged) and
ranked by bm25, ties broken by section_id (AD-9). The per-database lists are then interleaved
by rank: hit 1 of each database (in alias order), then hit 2 of each, and so on. bm25 scores
are computed from each database's own corpus statistics, so they are not compared across
databases (see the plan's Implementation Notes). `--doc` narrows a search to one database.

Limits: MAX_HITS hits per call (--page N for more), snippets of at most MAX_SNIPPET characters.
"""

from __future__ import annotations

import re
import sqlite3
import tomllib
from pathlib import Path

from kb.paths import AREAS, DATABASES
from kb.query.sql import QueryError, connect

MAX_HITS = 10
MAX_SNIPPET = 300
_LEAD = 100  # characters kept before the first matched term
_FTS_WORDS = {"AND", "OR", "NOT", "NEAR"}


def _attached(databases: dict[str, tuple[Path, str]] | None) -> list[tuple[str, str]]:
    """(alias, zone) of each existing database, sorted by alias."""
    dbs = DATABASES if databases is None else databases
    return sorted((a, z) for a, (p, z) in dbs.items() if Path(p).exists())


def valid_areas() -> list[str]:
    with open(AREAS, "rb") as f:
        return list(tomllib.load(f)["areas"])


def build_match(query: str, raw: bool = False) -> tuple[str, list[str]]:
    """(FTS5 MATCH expression, terms used for the snippet).

    Default: split on whitespace, keep "…" phrases, quote each term as an FTS5 string and AND
    them, so punctuation in names (PER_ALL_PEOPLE_F.PERSON_ID) never breaks FTS5 syntax.
    raw: the input is passed through as an FTS5 expression.
    """
    if raw:
        expr = query.strip()
        # snippet terms: drop operators, NEAR distances and `column:` filter names
        terms = [w for w, colon in re.findall(r"(\w+\*?)\s*(:?)", expr)
                 if not colon and w not in _FTS_WORDS and not w.isdigit()]
    else:
        terms = [a if a else b for a, b in re.findall(r'"([^"]*)"|(\S+)', query)]
        terms = [t.strip() for t in terms if t.strip()]
        expr = " AND ".join('"' + t.replace('"', '""') + '"' for t in terms)
    if not expr:
        raise QueryError("refused: empty search")
    return expr, terms


def _term_pattern(term: str) -> re.Pattern | None:
    words = re.findall(r"\w+\*?", term)
    if not words:
        return None
    parts = [re.escape(w[:-1]) + r"\w*" if w.endswith("*") else re.escape(w) + r"(?!\w)"
             for w in words]
    return re.compile(r"(?<!\w)" + r"\W+".join(parts), re.IGNORECASE)


def snippet(text: str, terms: list[str], size: int = MAX_SNIPPET) -> str:
    """A window of at most `size` characters around the first matched term, whitespace collapsed."""
    flat = " ".join((text or "").split())
    pos = None
    for t in terms:
        pat = _term_pattern(t)
        m = pat.search(flat) if pat else None
        if m and (pos is None or m.start() < pos):
            pos = m.start()
    start = 0 if pos is None or pos <= _LEAD else pos - _LEAD
    if start:  # begin at a word
        sp = flat.find(" ", start, pos)
        if sp != -1:
            start = sp + 1
    lead = "…" if start else ""
    body = flat[start:]
    if len(lead) + len(body) > size:
        body = body[: size - len(lead) - 1] + "…"
    return lead + body


def _pages(page_from, page_to) -> str:
    if page_from is None:
        return "n/a"
    if page_to in (None, page_from):
        return f"{page_from}"
    return f"{page_from}-{page_to}"


def search(query: str, area: str | None = None, doc: str | None = None, page: int = 1,
           raw: bool = False, databases: dict[str, tuple[Path, str]] | None = None) -> str:
    if page < 1:
        raise QueryError(f"refused: --page must be 1 or more (got {page})")
    expr, terms = build_match(query, raw)
    attached = _attached(databases)
    if area is not None and area not in valid_areas():
        raise QueryError(f"refused: unknown area {area!r}; valid: {', '.join(valid_areas())}")

    con = connect(databases)
    try:
        if doc is not None:
            holders = []
            all_docs = set()
            for alias, zone in attached:
                ids = [r[0] for r in con.execute(
                    f"SELECT doc_id FROM {alias}.documents ORDER BY doc_id")]
                all_docs.update(ids)
                if doc in ids:
                    holders.append((alias, zone))
            if not holders:
                raise QueryError(f"refused: unknown document {doc!r}; valid: "
                                 f"{', '.join(sorted(all_docs))}")
            attached = holders

        where = "sections_fts MATCH ?"
        params: list = [expr]
        if area is not None:
            where += " AND s.area = ?"
            params.append(area)
        if doc is not None:
            where += " AND s.doc_id = ?"
            params.append(doc)
        want = page * MAX_HITS
        ranked = []
        total = 0
        for alias, zone in attached:
            frm = (f"FROM {alias}.sections_fts JOIN {alias}.section_rows s "
                   f"ON s.section_no = sections_fts.rowid WHERE {where}")
            try:
                total += con.execute(f"SELECT count(*) {frm}", params).fetchone()[0]
                rows = con.execute(
                    f"SELECT s.section_id, bm25(sections_fts) AS score {frm} "
                    f"ORDER BY score, s.section_id LIMIT ?", params + [want]).fetchall()
            except sqlite3.Error as exc:  # FTS5 syntax errors surface as OperationalError
                msg = str(exc)
                if raw or "fts5" in msg or "syntax" in msg or "no such column" in msg:
                    raise QueryError(f"refused: bad FTS5 expression {expr!r} ({msg})") from None
                raise QueryError(f"error: {msg}") from None
            ranked.extend((rank, alias, sid, zone) for rank, (sid, _score) in enumerate(rows))
        ranked.sort(key=lambda r: (r[0], r[1], r[2]))
        hits = ranked[(page - 1) * MAX_HITS: want]

        zones = ", ".join(f"{z} ({a})" for a, z in attached)
        blocks = []
        for _rank, alias, sid, _db_zone in hits:
            (title, doc_id, heading, p_from, p_to, area_v, text, zone), = con.execute(
                f"SELECT d.title, s.doc_id, s.heading_path, s.page_from, s.page_to, s.area, s.text, "
                f"s.zone "
                f"FROM {alias}.sections s JOIN {alias}.documents d ON d.doc_id = s.doc_id "
                f"WHERE s.section_id = ? ORDER BY s.section_id", (sid,)).fetchall()
            blocks.append("\n".join([
                f"section_id: {sid}",
                f"zone: {zone} ({alias})   area: {area_v or ''}",
                f"document: {title} ({doc_id}), pages {_pages(p_from, p_to)}",
                f"heading: {heading}",
                f"snippet: {snippet(text, terms)}",
            ]))
    finally:
        con.close()

    if not hits:
        if total and page > 1:
            footer = f"-- 0 hits on page {page} of {total} hits; zone: {zones}"
        else:
            footer = f"-- 0 hits; zone: {zones}"
    else:
        first = (page - 1) * MAX_HITS + 1
        last = first + len(hits) - 1
        nxt = f"; next: --page {page + 1}" if last < total else ""
        footer = f"-- hits {first}-{last} of {total}; zone: {zones}{nxt}"
    return "\n\n".join(blocks + [footer]) + "\n"
