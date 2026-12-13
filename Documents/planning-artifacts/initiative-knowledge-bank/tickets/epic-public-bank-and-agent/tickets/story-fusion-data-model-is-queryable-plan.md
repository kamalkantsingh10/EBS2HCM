---
title: 'Fusion data model is queryable'
type: feature
ticket: '1'
created: '2026-12-13'
status: built
baseline_revision: '561ea412d948b5490060e37acbb67db8d1928ea0'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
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
- [x] `kb/schema.sql` -- shared tables (documents, sections, sections_fts, nodes, edges, build_info) and P1 fact tables (fusion_tables, fusion_columns, fusion_keys, fusion_indexes, fusion_view_sql) -- AD-3, one schema for every DB
- [x] `kb/__init__.py`, `kb/__main__.py`, `kb/cli.py` -- `python3 -m kb build --source P1`, `sql`, `show` -- single entry point
- [x] `kb/build/p1_tables_views.py` -- html.parser-based page parser returning a page record; loader writing rows, nodes (`fusion:table:`, `fusion:column:`) and edges (`has_column`, `foreign_key`, `mentions_fk` from comments naming an existing table after "Foreign key to") -- CAP-2
- [x] `kb/build/report.py` -- `knowledge/public/index/build-report.md` and `.json`: page counts by outcome, audit list with twins, no-fact pages, failures -- CAP-7
- [x] `kb/query/sql.py`, `kb/query/show.py` -- read-only (`mode=ro` URI + authorizer), 200-row cap, `show <section_id>` ≤ 8,000 chars with document title, part number and release -- AD-7
- [x] `tests/okr1-lookups.tsv`, `tests/test_p1.py` (unittest) -- 50 lookups (column datatype/not-null, PK columns, index columns, FK, view base table) with expected values read from the raw pages; runner reports pass rate -- OKR-1
- [x] `.gitignore` -- add `knowledge/public/index/*.tmp`

**Acceptance Criteria:**
- CAP-2: WHEN Kamal runs the PER_ALL_PEOPLE_F column query, `kb sql` shall list every column of that page with its section_id.
- CAP-7: WHEN the P1 build finishes, the build report shall account for all 5,719 pages as loaded, audit-skipped or no-facts.
- INV-3c: WHEN the build runs twice, the same `kb sql` query shall return identical output.
- OKR-1: WHEN `python3 -m unittest tests.test_p1` runs, the OKR-1 lookup pass rate shall be at least 95%.

## Implementation Notes

- **Size forced views (INV-5).** Storing page text, nodes and edges as their own rows gave a 173 MB database. Facts are now stored once; `sections`, `nodes`, `edges` and `fusion_columns` are views in `kb/schema.sql` over `section_rows`, `node_rows`, `edge_rows`, `fusion_column_rows` and the other fact tables. P1 page text is rebuilt from fact rows by the `p1_section_text` view. `sections_fts` is an external-content FTS5 index over the `sections` view. `fusion_columns` takes `section_id`, `method`, `zone` and `area` from `fusion_tables`. Result: 36.0 MB (limit 45,000,000 bytes). Loaders write the `*_rows` tables; queries read the views. Stored edges: only `mentions_fk` (3,875). `has_column` (171,536) and `foreign_key` (3,459) are derived.
- **Foreign Keys grid** lists keys in both directions (the page table can be child or parent). `fusion_keys` stores `table_name` = page object, `child_table` = Table, `parent_table` = Foreign Table, `column_list` = key column. A `foreign_key` edge is derived only when both ends have a loaded page. 198 rows point to a table with no page (or only an audit page); they stay in `fusion_keys` and are counted in the report.
- **Column names are stored as published.** 174 view or table columns use quoted mixed-case names such as `Object Name`. Node ids upper-case them (AD-4). FK grid names are upper-cased (lower case on the page).
- **Extra published fields kept:** `Flexfield-mapping` and `Status` on columns, and `Status` on indexes. Any header not in the known set makes the page fail.
- **Section text** is rebuilt in a fixed grid order: Primary Key, Columns, Foreign Keys, Indexes, Query. Cells are joined with ` | `. FK names are upper case. Text matches page cells, but it is not a byte copy of the page layout.
- **`kb sql`** attaches every existing zone database read-only as `pub_model`, `pub_guides` and `int`. It runs on an in-memory main database, with `query_only` set and an authorizer. The authorizer allows only SELECT/READ/FUNCTION/RECURSIVE and a short list of read pragmas; `data_version` is needed by FTS5. It runs one statement per call. Output is TSV, or `--blocks` for one record per block. A 201st row adds a `-- truncated` line. Refusals exit 2. `kb show` adds `--page N` (AD-7).
- `area` columns exist but stay NULL; `kb/config/areas.toml` (AD-10) is not part of this story.
- Hidden `kb build --raw-dir/--index-dir` options exist only for the fixture tests. `.gitignore` also gets `__pycache__/`.
- `tests/okr1-lookups.tsv` was generated once by a regex reader independent of `kb` (seeded random sample: 20 columns, 8 PKs, 8 indexes, 7 FKs, 7 view base tables). The test re-reads raw pages with its own regexes for the CAP-2 checks.

## Plan Change Log

- 2026-12-13: nodes, edges, sections text and fusion_columns citations are derived views (not stored rows) to meet the 45 MB limit. The contract (table names, columns, section_id/method/zone on every row) is unchanged for readers.

## Review Triage Log

Review pass 1 (lens: quick).

| # | Finding | Verdict | Route | Evidence |
|---|---------|---------|-------|----------|
| 1 | Six audit tables reported "no twin" though their base table is loaded (30-char name truncation) | medium | patch | Confirmed: e.g. `HRM_POOL_SEC_PROF_JOB_FAMILIE_` vs loaded `HRM_POOL_SEC_PROF_JOB_FAMILIES` (30 chars); report rows 164–363 say "no twin". |
| 2 | `p1_section_text` relies on subquery ORDER BY for `group_concat` order, which SQLite does not guarantee (INV-3c) | medium | patch | SQLite here is 3.45.1 (the spine's pinned version), which supports ORDER BY inside the aggregate; the 3.31 portability reason does not apply. |
| 3 | Build-twice test covers only a 5-page serial fixture, not the real parallel build | low | rejected | The plan puts the full double-build in Verification as a manual check; it was run and gave identical query output and identical fact rows. A full build inside unit tests adds runtime for a check already done. |
| 4 | Audit and no-facts pages (348) get no `sections` row, though Design Notes say one per page | low | rejected | The frozen matrix says audit pages are not loaded and no-facts pages hold nothing to cite; only `kb show` on those 348 pages fails, which no lookup needs. Storing their text would add size and branches. |
| 5a | `kb sql` does not enforce ORDER BY ending in an id (AD-9) | false | rejected | AD-9 binds the queries `kb` itself issues; `kb sql` runs the caller's SQL, which cannot be reliably rewritten, and its help text states the rule. |
| 5b | `kb sql` output does not name its zone (AD-7) | low | patch | Confirmed: TSV and blocks output carry zone only if the caller selects it; a footer naming the attached databases' zones is a direct fix. |
| 6 | Any `ProgrammingError` (e.g. unbound `?`) is reported as "one statement per call" | low | patch | Reproduced: `kb sql "... where table_name = ?"` prints "refused: one statement per call (Incorrect number of bindings…)". |
| 7 | A crash during load prints a traceback with no source/file/page/reason; schema failure leaves `.tmp` | false | rejected | No reachable crash shown: duplicates, empty names and NOT NULL fields are caught or defaulted before insert, and the schema is a fixed file; a loud failure on an unshown state is correct behaviour. |
| 8 | Empty PK/FK/index cells stored as "" without a failure | false | rejected | The real build has 0 such rows (checked `fusion_keys` and `fusion_indexes`); the raw P1 set is fixed, so no bad outcome occurs. |
| 9 | Failed-build report shows the rejected temp file's size as the database | low | patch | Confirmed in `report.py`: "Database: … (N bytes)" is printed after "Database not replaced" with the deleted file's size. |
| 10 | `LoadStats.warnings` is never filled but rendered | low | patch | Confirmed: no writer; deletion is direct. |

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
