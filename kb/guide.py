"""`kb guide`: generate the agent guide and the source cards (AD-13, CAP-6).

Writes knowledge/guide/AGENT.md and knowledge/guide/sources/<id>.md (one card per public
source) from the PRD's sources.md, knowledge/guide/our-implementation.toml and database counts.
The recipes in knowledge/guide/recipes/ are hand-written: AGENT.md links them, never copies
them, and this command only checks that they exist and fit their size limit.

Rules:
- Databases are read only through kb.query.sql.connect() (read-only); no build code is loaded.
- Output is byte-identical on rerun: no timestamps, no build_info values; sources, documents and
  tables in id order.
- The guide names only views and fact tables (VIEWS below), never a stored *_rows table.
- Size for a 128K context (INV-8d): AGENT.md <= 24,000 characters, each card <= 6,000, each
  recipe <= 8,000. Every file is rendered and checked first; on any error nothing is written.
  Files are written to a temp name, then renamed into place.
"""

from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from kb.paths import AREAS, DATABASES, GUIDE, OUR_IMPLEMENTATION, SOURCES_MD
from kb.query.cite import MAX_CITATIONS
from kb.query.path import MAX_HOPS
from kb.query.search import MAX_HITS, MAX_SNIPPET
from kb.query.show import MAX_CHARS as SHOW_CHARS
from kb.query.sql import MAX_CELL, MAX_OUTPUT, MAX_ROWS, QueryError, connect

AGENT_LIMIT = 24000
CARD_LIMIT = 6000
RECIPE_LIMIT = 8000
RECIPES = ("search.md", "fan-out.md", "single-agent.md")

# our-implementation.toml: key -> what it is. Each key is a table with value and confirmed.
IMPL_KEYS = ("fusion_release", "ebs_version", "applications", "legislations",
             "hdl_source_system_owner")

# Views and fact tables the guide names (never a *_rows table), in this order.
VIEWS = ("documents", "sections", "sections_fts", "nodes", "edges", "fusion_tables",
         "fusion_columns", "fusion_keys", "fusion_indexes", "fusion_view_sql", "hdl_examples",
         "hdl_attributes", "stated_mappings", "glossary")

# Fact tables counted on the cards (every row has section_id and method).
FACT_TABLES = ("fusion_tables", "fusion_columns", "fusion_keys", "fusion_indexes",
               "fusion_view_sql", "nodes", "edges", "hdl_examples", "hdl_attributes",
               "stated_mappings", "glossary")

# Schema cheat-sheet: what each view or table holds, and one example query (run by the tests).
CHEAT = {
    "documents": (
        "one row per document: source_id (P1…P7), title, part_number, release, raw_path, zone. "
        "P1 is in pub_model, P2–P7 in pub_guides.",
        "SELECT doc_id, source_id, title, part_number, release FROM pub_guides.documents "
        "ORDER BY doc_id"),
    "sections": (
        "one row per cited section (P1: one per table page; PDFs: one per bookmark): "
        "section_id, doc_id, title, heading_path, page_from, page_to, text, method, zone, area. "
        "Read a section with `kb show`, not by selecting text.",
        "SELECT section_id, title, page_from, page_to, area FROM pub_guides.sections "
        "WHERE doc_id = 'p3-fahbo' AND title LIKE 'Guidelines for Loading Worker%' "
        "ORDER BY section_id"),
    "sections_fts": (
        "full-text index over sections (columns fts_title, fts_heading_path, fts_text); join "
        "sections_fts.rowid = sections.section_no in the same database. `kb search` does this "
        "for you.",
        "SELECT s.section_id, s.title FROM pub_guides.sections_fts JOIN pub_guides.sections s "
        "ON s.section_no = sections_fts.rowid WHERE sections_fts MATCH 'source key' "
        "ORDER BY bm25(sections_fts), s.section_id LIMIT 10"),
    "nodes": (
        "graph nodes `<system>:<kind>:<NAME>` (fusion:table:…, fusion:column:TABLE.COLUMN) with "
        "the section that defines them.",
        "SELECT node_id, kind, section_id FROM pub_model.nodes "
        "WHERE node_id = 'fusion:table:PER_EMAIL_ADDRESSES' ORDER BY node_id"),
    "edges": (
        "links between nodes: has_column, foreign_key (from the Foreign Keys grid), mentions_fk "
        "(a column comment says 'Foreign key to …'). `kb path` walks them.",
        "SELECT src, dst, kind, section_id FROM pub_model.edges "
        "WHERE src = 'fusion:column:PER_ALL_ASSIGNMENTS_M.JOB_ID' ORDER BY dst, kind"),
    "fusion_tables": (
        "every P1 table and view: object_type, owner, description, area.",
        "SELECT table_name, object_type, owner, area, section_id FROM pub_model.fusion_tables "
        "WHERE table_name LIKE 'PER_EMAIL%' ORDER BY table_name"),
    "fusion_columns": (
        "every P1 column: data_type, length, not_null, comments, flexfield_mapping, with the "
        "page's section_id. Read `comments`: it often names the table a column points to.",
        "SELECT column_name, data_type, length, comments FROM pub_model.fusion_columns "
        "WHERE table_name = 'PER_EMAIL_ADDRESSES' ORDER BY position"),
    "fusion_keys": (
        "P1 primary keys (key_type 'PK') and foreign keys ('FK': child_table, parent_table, "
        "column_list).",
        "SELECT key_type, key_name, column_list, child_table, parent_table FROM "
        "pub_model.fusion_keys WHERE table_name = 'PER_GRADES_F' ORDER BY key_type, position"),
    "fusion_indexes": (
        "P1 indexes: index_name, uniqueness, column_list. Unique indexes show the user keys.",
        "SELECT index_name, uniqueness, column_list FROM pub_model.fusion_indexes "
        "WHERE table_name = 'PER_GRADES_F' ORDER BY position"),
    "fusion_view_sql": (
        "the SQL text of each P1 view.",
        "SELECT view_name, substr(sql_text, 1, 300) FROM pub_model.fusion_view_sql "
        "WHERE view_name = 'PER_PERSON_NAMES_F_V' ORDER BY view_name"),
    "hdl_examples": (
        "HDL lines printed in P2/P3 (METADATA, MERGE, DELETE, SET, COMMENT); `object` is the "
        "file discriminator (NULL for SET and COMMENT).",
        "SELECT section_id, position, line_text FROM pub_guides.hdl_examples "
        "WHERE object = 'PersonAddress' AND line_kind = 'METADATA' ORDER BY section_id, position"),
    "hdl_attributes": (
        "P3 business-object attributes: object, attribute, alt_user_keys, description, value, "
        "page. `object` can be NULL (page names no discriminator): also search by section. Rows "
        "with `value` set and `description` NULL come from 'Example of …' tables: sample "
        "inputs, not definitions.",
        "SELECT object, attribute, description, section_id, page FROM pub_guides.hdl_attributes "
        "WHERE attribute LIKE 'PostalCode%' ORDER BY section_id, page, method, position"),
    "stated_mappings": (
        "mappings the guides state: P6 mapping tables (kind 'table') and sentences naming an "
        "explicit TABLE.COLUMN (kind 'statement', quote = the sentence).",
        "SELECT kind, name, description, quote, section_id, page FROM pub_guides.stated_mappings "
        "ORDER BY section_id, page, method, kind, position"),
    "glossary": (
        "glossary terms of the EBS HRMS books (P5) and P6, with page. A term may repeat (the "
        "same glossary is printed in several books).",
        "SELECT term, definition, section_id, page FROM pub_guides.glossary "
        "WHERE term = 'Assignment' ORDER BY section_id, page, method, position"),
}

# Search words and fact-table example per source, for the cards (examples run by the tests).
CARD_SEARCH = {"P1": "email address", "P2": "source key", "P3": "person email",
               "P4": "legal employer", "P5": "salary proposal", "P6": "mapping",
               "P7": "database item"}
CARD_SQL = {
    "fusion_columns": "SELECT column_name, data_type, comments FROM pub_model.fusion_columns "
                      "WHERE table_name = 'PER_EMAIL_ADDRESSES' ORDER BY position",
    "fusion_keys": "SELECT key_type, column_list, child_table, parent_table FROM "
                   "pub_model.fusion_keys WHERE table_name = 'PER_ALL_ASSIGNMENTS_M' "
                   "ORDER BY key_type, position",
    "hdl_examples": "SELECT section_id, line_text FROM pub_guides.hdl_examples WHERE section_id "
                    "LIKE '{doc}#%' AND line_kind = 'METADATA' ORDER BY section_id, position "
                    "LIMIT 20",
    "hdl_attributes": "SELECT object, attribute, description, section_id, page FROM "
                      "pub_guides.hdl_attributes WHERE section_id LIKE '{doc}#%' AND object = "
                      "'Assignment' ORDER BY section_id, page, method, position LIMIT 30",
    "stated_mappings": "SELECT kind, name, description, quote, section_id, page FROM "
                       "pub_guides.stated_mappings WHERE section_id LIKE '{doc}#%' "
                       "ORDER BY section_id, page, method, kind, position",
    "glossary": "SELECT term, definition, section_id, page FROM pub_guides.glossary WHERE "
                "section_id LIKE '{doc}#%' AND term LIKE 'Grade%' ORDER BY section_id, page, "
                "method, position",
}

DB_HOLDS = {"pub_model": "P1", "pub_guides": "P2–P7", "int": "internal"}

_PART = re.compile(r"\b[A-Z]\d{5}-\d{2}\b")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")


class GuideError(Exception):
    """A refused generation; the CLI prints it on stderr with exit code 2 and writes nothing."""


@dataclass
class Source:
    sid: str
    name: str
    where: str
    why: str
    prep: str
    folder: str


# ---------------------------------------------------------------------------------- inputs


def read_impl(path: Path) -> list[tuple[str, str, str, bool]]:
    """(key, label, value, confirmed) for each required key, in IMPL_KEYS order."""
    if not path.exists():
        raise GuideError(f"missing {path}: the 'Our implementation' block needs it (INV-7a)")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise GuideError(f"{path}: not valid TOML ({exc})") from None
    out = []
    for key in IMPL_KEYS:
        entry = data.get(key)
        if not isinstance(entry, dict):
            raise GuideError(f"{path}: missing required key [{key}]")
        for field in ("value", "confirmed"):
            if field not in entry:
                raise GuideError(f"{path}: missing required key {key}.{field}")
        if not isinstance(entry["confirmed"], bool):
            raise GuideError(f"{path}: {key}.confirmed must be true or false")
        out.append((key, str(entry.get("label", key)), str(entry["value"]), entry["confirmed"]))
    return out


def _clean(cell: str) -> str:
    """A sources.md cell as card text: links reduced to their text (their paths are relative to
    the PRD folder)."""
    return _LINK.sub(r"\1", cell.strip())


def parse_sources(path: Path) -> list[Source]:
    """The rows of the '## Public' table (before its first subsection), in id order."""
    if not path.exists():
        raise GuideError(f"missing {path} (the source list the cards are generated from)")
    lines = path.read_text(encoding="utf-8").splitlines()
    try:
        start = lines.index("## Public")
    except ValueError:
        raise GuideError(f"{path}: no '## Public' section") from None
    rows = []
    for line in lines[start + 1:]:
        if line.startswith("#"):
            break
        if not re.match(r"\|\s*P\d+\s*\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if len(cells) != 6:
            raise GuideError(f"{path}: public row {cells[0]!r} has {len(cells)} cells, "
                             "expected 6 (#, Name, Where, Why, Preprocessing, Folder)")
        rows.append(Source(cells[0], *(_clean(c) for c in cells[1:])))
    if not rows:
        raise GuideError(f"{path}: no public source rows")
    return sorted(rows, key=lambda s: int(s.sid[1:]))


# ---------------------------------------------------------------------------- database reads


def _aliases(con) -> list[str]:
    attached = {r[1] for r in con.execute("PRAGMA database_list")}
    return [a for a in DATABASES if a in attached]


def read_bank(databases=None) -> dict:
    """Documents, section and fact counts per public document, and the columns of each view."""
    try:
        con = connect(databases)
    except QueryError as exc:
        raise GuideError(str(exc)) from None
    try:
        aliases = _aliases(con)
        names = {a: {r[0] for r in con.execute(
            f"SELECT name FROM {a}.sqlite_master WHERE type IN ('table', 'view')")}
            for a in aliases}
        docs = []  # (doc_id, source_id, title, part_number, release, alias)
        for a in aliases:
            docs += [(*r, a) for r in con.execute(
                f"SELECT doc_id, source_id, title, part_number, release FROM {a}.documents "
                "WHERE zone = 'public' ORDER BY doc_id")]
        docs.sort()
        stats = {}
        for doc_id, _sid, _t, _p, _r, a in docs:
            lo, hi = f"{doc_id}#", f"{doc_id}$"  # '$' sorts right after '#'
            sec = dict(con.execute(
                f"SELECT method, count(*) FROM {a}.sections WHERE doc_id = ? GROUP BY method "
                "ORDER BY method", (doc_id,)).fetchall())
            areas = dict(con.execute(
                f"SELECT area, count(*) FROM {a}.sections WHERE doc_id = ? GROUP BY area "
                "ORDER BY area", (doc_id,)).fetchall())
            facts = {}
            for t in FACT_TABLES:
                if t not in names[a]:
                    continue
                rows = con.execute(
                    f"SELECT method, count(*) FROM {a}.{t} WHERE section_id >= ? AND "
                    "section_id < ? GROUP BY method ORDER BY method", (lo, hi)).fetchall()
                if rows:
                    facts[t] = dict(rows)
            stats[doc_id] = {"sections": sec, "areas": areas, "facts": facts}
        columns = {}
        for v in VIEWS:
            holder = next((a for a in aliases if v in names[a]), None)
            if holder is None:
                raise GuideError(f"no attached database has {v}; rebuild with python3 -m kb build")
            columns[v] = [r[1] for r in con.execute(f"PRAGMA {holder}.table_info({v})")]
        internal = "int" in aliases
    finally:
        con.close()
    return {"docs": docs, "stats": stats, "columns": columns, "internal": internal,
            "aliases": aliases}


def check_sources(sources: list[Source], docs: list[tuple]) -> None:
    """Each public source has documents, and part numbers named in sources.md match them."""
    for s in sources:
        mine = [d for d in docs if d[1] == s.sid]
        if not mine:
            raise GuideError(f"{s.sid}: in sources.md but no document of it in the databases "
                             "(run python3 -m kb build)")
        named = set(_PART.findall(s.name))
        held = {d[3] for d in mine if d[3]}
        if named and named != held:
            raise GuideError(f"{s.sid}: sources.md names part number {', '.join(sorted(named))} "
                             f"but documents holds {', '.join(sorted(held)) or 'none'}")
    known = {s.sid for s in sources}
    extra = sorted({d[1] for d in docs} - known)
    if extra:
        raise GuideError(f"documents holds public source {', '.join(extra)} that sources.md "
                         "does not list")


# ---------------------------------------------------------------------------------- render


def _strip_bold(text: str) -> str:
    return text.replace("**", "")


def _n(x: int) -> str:
    return f"{x:,}"


def release_note(release: str, impl: dict) -> str:
    """How a source's release compares with ours (INV-7b)."""
    fus, fus_ok = impl["fusion_release"]
    ebs, ebs_ok = impl["ebs_version"]
    if release.startswith("12."):
        ours = f"EBS {ebs}" + ("" if ebs_ok else ", unconfirmed")
        if release == ebs:
            return f"same as ours ({ours})"
        return f"differs from ours ({ours}): say so when you use it"
    ours = f"Fusion {fus}" + ("" if fus_ok else ", unconfirmed")
    if release == "FA Latest":
        return (f"Oracle's latest Fusion book, no release number printed; ours is {ours}: "
                "say it is not checked against our release")
    if release == fus:
        return f"same as ours ({ours})"
    return f"differs from ours ({ours}): say so in every answer that uses it"


def read_areas(path: Path = AREAS) -> list[str]:
    """The area names of kb/config/areas.toml (AD-10), in file order."""
    try:
        areas = tomllib.loads(path.read_text(encoding="utf-8")).get("areas")
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise GuideError(f"cannot read the area list {path}: {exc}") from None
    if not areas or not all(isinstance(a, str) for a in areas):
        raise GuideError(f"{path}: no 'areas' list")
    return areas


def render_agent(impl_rows, sources, bank, areas: list[str]) -> str:
    impl = {k: (v, c) for k, _l, v, c in impl_rows}
    L = ["# Agent guide: EBS2HCM knowledge bank", "", "## Our implementation", "",
         "Our own system. Use these before any source's release.", "",
         "| Item | Value | Confirmed |", "|---|---|---|"]
    for _k, label, value, ok in impl_rows:
        L.append(f"| {label} | {value} | {'yes' if ok else 'no'} |")
    L += ["", "When you use a value marked `no`, say it is unconfirmed (e.g. \"Fusion 26D "
          "(unconfirmed)\"). Never present an unknown value as known.", "",
          "## Releases of the public sources", "",
          "Compare each source's release with ours. When they differ, say so in the answer's "
          "`release:` line (INV-7b).", ""]
    for s in sources:
        mine = [d for d in bank["docs"] if d[1] == s.sid]
        rels = sorted({d[4] or "n/a" for d in mine})
        parts = ", ".join(f"{d[0]} {d[3] or 'n/a'}" for d in mine)
        rel = "; ".join(f"{r}: {release_note(r, impl)}" for r in rels)
        L.append(f"- **{s.sid} {_strip_bold(s.name).split(' (')[0]}** ({parts}). Release {rel}.")
    L += ["", "## How to work", "",
          "- Use the bank only through `kb` commands and these markdown files. `kb X` means "
          "`python3 -m kb X`, run from the repository root. Never open raw files or database "
          "files directly.",
          "- Follow [recipes/search.md](recipes/search.md) for what to search and in what order. "
          "Use [recipes/fan-out.md](recipes/fan-out.md) when you can start helper agents, "
          "[recipes/single-agent.md](recipes/single-agent.md) when you cannot.",
          "- What each source holds, with counts and example queries: one card per source in "
          "[sources/](sources/): " + ", ".join(f"[{s.sid}](sources/{s.sid}.md)" for s in sources)
          + ".",
          "- Every fact you state cites a section (`section_id`) and an exact quote from it, and "
          "is labelled with its zone. Run `kb cite-check` on all citations, batched, before you "
          "answer.", "",
          "## Zones", "",
          "Every result names its zone: `public` (Oracle's published books, P1–P7) or "
          "`internal` (our own system). Label each fact `[public]` or `[internal]` (INV-6a). "
          "Internal tells what was done; public tells meaning and what Oracle allows.", ""]
    if bank["internal"]:
        L.append("The internal database is attached as `int`. If it holds nothing for a "
                 "question, write `internal: no internal confirmation` (INV-6d). If internal and "
                 "public disagree, report the disagreement.")
    else:
        L.append("No internal database exists yet, so every answer is public only: write "
                 "`internal: no internal confirmation` in each answer (INV-6d).")
    L += ["", "## Commands and their limits", "",
          "All commands are read-only. Exit codes: 0 ok, 1 not found or a failed check, "
          "2 refused or invalid (message on stderr).", "",
          "| Command | What it does | Limit |", "|---|---|---|",
          f"| `kb search \"words\" [--doc D] [--area A] [--page N] [--fts]` | full-text search "
          f"over all sections; every word is required, so use 2–3 words | {MAX_HITS} hits per "
          f"page, snippet ≤ {MAX_SNIPPET} characters |",
          f"| `kb show SECTION_ID [--page N]` | a section with document, part number, release, "
          f"pages | {_n(SHOW_CHARS)} characters per part |",
          f"| `kb sql \"SELECT …\" [--blocks]` | one read-only SELECT over the attached databases "
          f"| {MAX_ROWS} rows, {_n(MAX_CELL)} characters a cell, {_n(MAX_OUTPUT)} in all |",
          f"| `kb path A B` | shortest link path between two nodes, tables or TABLE.COLUMN | "
          f"{MAX_HOPS} hops |",
          f"| `kb cite-check --file F` (or `kb cite-check SECTION_ID \"quote\"`) | each "
          f"citation: section exists and quote is in it (whitespace collapsed) | "
          f"{MAX_CITATIONS} citations per call |", "",
          f"`--doc` takes a doc_id (below); `--area` one of {', '.join(areas)}. A `--file` for "
          "cite-check holds one `section_id<TAB>quote` per line.", "",
          "## Schema cheat-sheet", "",
          "Databases: " + ", ".join(f"`{a}` ({DB_HOLDS[a]})" for a in bank["aliases"])
          + ". The databases share most table names (a table is empty where its source is not), "
          "and an unqualified name reads `pub_model` first: **always qualify** (`pub_model.fusion_columns`, "
          "`pub_guides.hdl_attributes`). End `ORDER BY` in an id. A wrong column name makes "
          "`kb sql` list the real ones. Query only these views and tables:", ""]
    for v in VIEWS:
        what, example = CHEAT[v]
        L += [f"**{v}** ({', '.join(bank['columns'][v])}): {what}", "",
              f"    kb sql \"{example}\"", ""]
    L += ["## Answer format", "",
          "One file per question. The five card lines are `## EBS meaning`, `## Fusion holds "
          "it`, `## HDL attribute`, `## Extract reads`, `## Back to EBS`; each holds at least one "
          "`- fact:` or `- not-found:` line.", "",
          "```text",
          "# Q02 PER_ALL_PEOPLE_F.EMAIL_ADDRESS",
          "## Fusion holds it",
          "- fact: Fusion keeps work email in PER_EMAIL_ADDRESSES.EMAIL_ADDRESS. [public]",
          "  cite: p1-oedmh#peremailaddresses-10682 | \"EMAIL_ADDRESS\"",
          "## Extract reads",
          "- not-found: no database item list in the bank. looked: kb search \"email\" --doc "
          "p7-fahex; kb sql on pub_guides.hdl_attributes",
          "internal: no internal confirmation",
          "release: ours Fusion 26D (unconfirmed); P6 is 11.1.7 (older)",
          "opened: p1-oedmh#peremailaddresses-10682, "
          "p3-fahbo#guidelines-for-deleting-worker-components",
          "```", "",
          "- `- fact:` ends with its zone, `[public]` or `[internal]`, and is followed by one or "
          "more `  cite: section_id | \"exact quote\"` lines. The quote is copied from the "
          "section text (`kb show`), short and exact.",
          "- `- not-found:` says what is missing and ends with `looked:` and the commands you "
          "ran. A not-found with where you looked is a correct answer.",
          "- `internal:` either cites internal facts or says `no internal confirmation`.",
          "- `release:` names our release and each cited source's release where they differ.",
          "- `opened:` lists every section you read with `kb show`, cited or not.",
          "- Say what you inferred as inferred; never state a guess as a fact.", "",
          "<!-- Generated by `kb guide` from sources.md, our-implementation.toml and the "
          "databases. Do not edit; edit the inputs or recipes/ and rerun. -->"]
    return "\n".join(L) + "\n"


def render_card(s: Source, bank, impl_rows) -> str:
    impl = {k: (v, c) for k, _l, v, c in impl_rows}
    mine = [d for d in bank["docs"] if d[1] == s.sid]
    L = [f"# {s.sid} {_strip_bold(s.name)}", "",
         "<!-- Generated by `kb guide` from sources.md and the databases. Do not edit. -->", ""]
    rels = sorted({d[4] or "n/a" for d in mine})
    L += [f"- **Release:** " + "; ".join(f"{r}: {release_note(r, impl)}" for r in rels),
          f"- **Zone:** public", f"- **Where it came from:** {s.where}",
          f"- **Why it matters:** {s.why}", f"- **Preprocessing:** {s.prep}",
          f"- **Raw folder:** knowledge/public/raw/{s.folder.strip('`')}/ (do not open: use kb)",
          "", "## Documents", "",
          "| doc_id | Title | Part number | Release | Sections |", "|---|---|---|---|---|"]
    tot_sec: dict[str, int] = {}
    tot_area: dict[str, int] = {}
    tot_fact: dict[str, dict[str, int]] = {}
    for doc_id, _sid, title, part, rel, _a in mine:
        st = bank["stats"][doc_id]
        L.append(f"| {doc_id} | {title} | {part or 'n/a'} | {rel or 'n/a'} | "
                 f"{_n(sum(st['sections'].values()))} |")
        for k, v in st["sections"].items():
            tot_sec[k] = tot_sec.get(k, 0) + v
        for k, v in st["areas"].items():
            tot_area[k] = tot_area.get(k, 0) + v
        for t, by in st["facts"].items():
            for k, v in by.items():
                tot_fact.setdefault(t, {})[k] = tot_fact.setdefault(t, {}).get(k, 0) + v
    L += ["", "## Counts", "", "| Table | parsed | ai-parsed |", "|---|---|---|",
          f"| sections | {_n(tot_sec.get('parsed', 0))} | {_n(tot_sec.get('ai-parsed', 0))} |"]
    for t in FACT_TABLES:
        if t in tot_fact:
            by = tot_fact[t]
            L.append(f"| {t} | {_n(by.get('parsed', 0))} | {_n(by.get('ai-parsed', 0))} |")
    L += ["", "`parsed`: read by code. `ai-parsed`: extracted by AI, every value checked against "
          "the page text before loading.", "",
          "## Areas", "", ", ".join(f"{a} ({_n(n)} sections)" for a, n in sorted(tot_area.items())),
          "", "## Example queries", ""]
    first = mine[0][0]
    db = mine[0][5]
    L.append(f"    kb search \"{CARD_SEARCH.get(s.sid, 'key')}\" --doc {first}")
    if len(mine) > 1:
        L.append("")
        L.append(f"(`--doc` takes one doc_id; this source has {len(mine)}: "
                 f"{', '.join(d[0] for d in mine)}.)")
    shown = 0
    for t in FACT_TABLES:
        if t in tot_fact and t in CARD_SQL and shown < 2:
            doc = next(d[0] for d in mine if t in bank["stats"][d[0]]["facts"])
            L += ["", f"    kb sql \"{CARD_SQL[t].format(doc=doc)}\""]
            shown += 1
    if not shown:
        L += ["", f"    kb sql \"SELECT section_id, title, page_from, page_to FROM {db}.sections "
              f"WHERE doc_id = '{first}' ORDER BY section_id LIMIT 50\""]
    L += ["", f"    kb show {first}#<anchor>", ""]
    return "\n".join(L)


# ----------------------------------------------------------------------------------- write


def card_examples(text: str) -> list[str]:
    """The `kb sql` example queries of a rendered file (for tests)."""
    return re.findall(r'^    kb sql "(.*)"$', text, re.M)


def generate(guide_dir: Path = GUIDE, sources_md: Path = SOURCES_MD,
             impl_path: Path | None = None, databases=None) -> list[tuple[Path, int]]:
    """Render, check and write AGENT.md and the cards. Returns (path, characters) written."""
    guide_dir = Path(guide_dir)
    impl_path = guide_dir / OUR_IMPLEMENTATION.name if impl_path is None else Path(impl_path)
    impl_rows = read_impl(impl_path)
    sources = parse_sources(Path(sources_md))
    bank = read_bank(databases)
    check_sources(sources, bank["docs"])

    files: list[tuple[Path, str, int]] = [
        (guide_dir / "AGENT.md", render_agent(impl_rows, sources, bank, read_areas()),
         AGENT_LIMIT)]
    for s in sources:
        files.append((guide_dir / "sources" / f"{s.sid}.md", render_card(s, bank, impl_rows),
                      CARD_LIMIT))
    problems = []
    for path, text, limit in files:
        if len(text) > limit:
            problems.append(f"{path} would be {_n(len(text))} characters (limit {_n(limit)})")
    for name in RECIPES:
        r = guide_dir / "recipes" / name
        if not r.exists():
            problems.append(f"{r}: recipe missing")
        else:
            n = len(r.read_text(encoding="utf-8"))
            if n > RECIPE_LIMIT:
                problems.append(f"{r} is {_n(n)} characters (limit {_n(RECIPE_LIMIT)})")
    if problems:
        raise GuideError("nothing written: " + "; ".join(problems))

    (guide_dir / "sources").mkdir(parents=True, exist_ok=True)
    written = []
    for path, text, _limit in files:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
        written.append((path, len(text)))
    keep = {p for p, _t, _l in files}
    for old in sorted((guide_dir / "sources").glob("*.md")):
        if old not in keep:
            old.unlink()  # a source no longer listed; removed only after the new files are in
    return written
