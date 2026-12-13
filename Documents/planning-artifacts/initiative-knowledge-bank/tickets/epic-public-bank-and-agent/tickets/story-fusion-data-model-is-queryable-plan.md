---
title: 'Fusion data model is queryable'
type: feature
ticket: '1'
created: '2026-12-13'
status: ready-for-dev
baseline_revision: '' # repository has no commits yet
route: full
route_source: auto
risk: medium
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - Documents/planning-artifacts/initiative-knowledge-bank/arch-spine-knowledge-bank/arch-spine-knowledge-bank.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** CAP-1, CAP-2, CAP-7, INV-3a, INV-3b, INV-5, INV-9a, OKR-1

**Problem:** P1 (Tables and Views for HCM, G34735-06, 5,719 HTML pages) is downloaded but cannot be queried. The agent needs exact Fusion table, column, key, index and view facts with a citation to the page.

**Approach:** A stdlib-only build reads every P1 page in sorted order, parses its summary-labelled grids, and writes `public-fusion-model.db` from `kb/schema.sql` (temp file, renamed after checks). `python3 -m kb sql` and `kb show` read it read-only with bounded output. A build report accounts for every page.

## Boundaries & Constraints

**Always:**
- INV-3a, INV-3b, INV-5, INV-9a. Every fact row carries `section_id` (`p1-oedmh#<page stem>`), `method='parsed'`, `zone='public'`.
- Python 3.12 standard library only (AD-1). Raw files never written (AD-2). Database built under a temp name and renamed only after checks pass; a failed build leaves the old file.
- Same query, same rows: inputs sorted; no timestamps outside `build_info`; every `kb` query ends its ORDER BY in an id (AD-9).
- Audit tables (title ends in `_`) are not loaded; each is listed in the build report with its base twin, or "no twin".
- Database file ≤ 45 MB; the build fails above it.

**Never:**
- PDF sections, full-text search over guides (story 1.2); `kb search`, `path`, `cite-check` (story 1.3); AI extraction (story 1.4); guide (story 1.5).
- No pip packages, no sqlite3 CLI, no network access.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| CAP-2 | Table columns | `kb sql "select column_name … where table_name='PER_ALL_PEOPLE_F' order by position"` | every column in page order, each with section_id `p1-oedmh#perallpeoplef-17159` | none |
| CAP-2 | Key and index | PK / index / FK rows of a table | same names and column lists as the page grid | none |
| CAP-2 | View | `PER_ALL_PEOPLE_F_V` | view row with its SQL text; columns loaded | none |
| CAP-7 | Audit table | `PER_ALL_PEOPLE_F_` page | not in `fusion_tables`; in report under skipped with twin `PER_ALL_PEOPLE_F` | none |
| CAP-7 | Page without facts | `index.html`, `get-help-FA.html` | listed in report as "no facts" | none |
| CAP-7 | Unparsable page | grid missing expected headers | build reports source, file and reason; exits non-zero; old DB kept | non-zero exit |
| AD-7 | Write attempt | `kb sql "delete from fusion_tables"` | refused, message on stderr | exit ≠ 0, DB unchanged |
| AD-7 | Large result | query returning > 200 rows | first 200 rows plus a "truncated" line | none |
| OKR-1 | Lookup set | `tests/okr1-lookups.tsv`, 50 lines | ≥ 95% pass (target 100%) | test prints each failure |

</frozen-after-approval>

## Code Map

Greenfield: no `kb/` code exists. Input: `knowledge/public/raw/oracle-hcm-tables-and-views/pages/*.html` (5,719), `pages.txt`, `toc.htm`.

- Page facts: `<title>` = object name; `<meta name="dcterms.identifier">` = part number (G34735-06); `dcterms.release` = "FA Latest"; `<p class="shortdesc">`/first `<p class="p">` = description; Details list holds `Schema`, `Object owner`, `Object type` (TABLE 4,311 / VIEW 1,405 / none 3), `Tablespace`.
- Grids: `<table summary="Columns|Primary Key|Indexes|Foreign Keys|Query">`, header row `<th>`, body `<td>`.
  - Columns: Name, Datatype, Length, Precision, Not-null, Comments (views may have fewer headers: map by header text).
  - Primary Key: Name, Columns (comma list). Indexes: Index, Uniqueness, Tablespace, Columns (may hold expressions such as `UPPER("PERSON_NUMBER")`).
  - Foreign Keys: Table (child, lower case), Foreign Table (parent, lower case), Foreign Key Column. Upper-case names when storing.
  - Query: one cell, SQL split over `<p>` lines; join with newlines.
- Page stems do not identify the object: `perallpeoplef-10472` is the audit table `PER_ALL_PEOPLE_F_`, `perallpeoplef-17159` the base table.
- `scripts/fetch-tables-and-views.sh` — downloader; do not change.

## Tasks & Acceptance

**Execution:**
- [ ] `kb/schema.sql` -- shared tables (documents, sections, sections_fts, nodes, edges, build_info) and P1 fact tables (fusion_tables, fusion_columns, fusion_keys, fusion_indexes, fusion_view_sql) -- AD-3, one schema for every DB
- [ ] `kb/__init__.py`, `kb/__main__.py`, `kb/cli.py` -- `python3 -m kb build --source P1`, `sql`, `show` -- single entry point
- [ ] `kb/build/p1_tables_views.py` -- html.parser-based page parser returning a page record; loader writing rows, nodes (`fusion:table:`, `fusion:column:`) and edges (`has_column`, `foreign_key`, `mentions_fk` from comments naming an existing table after "Foreign key to") -- CAP-2
- [ ] `kb/build/report.py` -- `knowledge/public/index/build-report.md` and `.json`: page counts by outcome, audit list with twins, no-fact pages, failures -- CAP-7
- [ ] `kb/query/sql.py`, `kb/query/show.py` -- read-only (`mode=ro` URI + authorizer), 200-row cap, `show <section_id>` ≤ 8,000 chars with document title, part number and release -- AD-7
- [ ] `tests/okr1-lookups.tsv`, `tests/test_p1.py` (unittest) -- 50 lookups (column datatype/not-null, PK columns, index columns, FK, view base table) with expected values read from the raw pages; runner reports pass rate -- OKR-1
- [ ] `.gitignore` -- add `knowledge/public/index/*.tmp`

**Acceptance Criteria:**
- CAP-2: WHEN Kamal runs the PER_ALL_PEOPLE_F column query, `kb sql` shall list every column of that page with its section_id.
- CAP-7: WHEN the P1 build finishes, the build report shall account for all 5,719 pages as loaded, audit-skipped or no-facts.
- INV-3c: WHEN the build runs twice, the same `kb sql` query shall return identical output.
- OKR-1: WHEN `python3 -m unittest tests.test_p1` runs, the OKR-1 lookup pass rate shall be at least 95%.

## Implementation Notes

## Plan Change Log

## Review Triage Log

## Design Notes

- `section_id` per page = `p1-oedmh#<page stem>`; one `sections` row per page holding the page's plain text (description, details, grids flattened) so `kb show` and later cite-check work. Fill `sections_fts` now: it is cheap and story 1.3 needs it.
- Nodes: `fusion:table:PER_ALL_PEOPLE_F` (kind table or view), `fusion:column:PER_ALL_PEOPLE_F.PERSON_ID`. Edges: (src, dst, kind, section_id, method).
- Golden check: `PER_ALL_PEOPLE_F.PERSON_ID` → NUMBER, precision 18, not-null Yes, comment "System generated part of the primary key. Surrogate key."

## Verification

**Commands:**
- `python3 -m kb build --source P1` -- expected: exit 0, DB ≤ 45 MB, report with 5,719 pages accounted for
- `python3 -m kb sql "select column_name,data_type,section_id from fusion_columns where table_name='PER_ALL_PEOPLE_F' order by position"` -- expected: all columns, section `p1-oedmh#perallpeoplef-17159`
- `python3 -m unittest tests.test_p1 -v` -- expected: pass, OKR-1 ≥ 95%
- Run build twice, diff the output of the same `kb sql` query -- expected: no diff
