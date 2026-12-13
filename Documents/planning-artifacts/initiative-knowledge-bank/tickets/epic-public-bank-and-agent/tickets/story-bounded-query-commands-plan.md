---
title: 'Bounded query commands'
type: feature
ticket: '3'
created: '2026-12-13'
status: built
baseline_revision: '0e9b2a036a2c66314efbacc09e3fbf30f7cffc03'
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

**Traces:** CAP-2, CAP-3, INV-3c, INV-8a, INV-8b, INV-8c, INV-6e, OKR-2

**Problem:** The two public databases exist, but the agent can only reach them through raw `kb sql` and `kb show`. It has no prose search, no path between tables and no way to check a citation. Nothing yet proves that the same query gives the same output (OKR-2).

**Approach:** Add `kb search` (FTS5 over every attached database's `sections_fts`), `kb path` (shortest path over `edges`) and `kb cite-check` (AD-6) beside the existing `sql` and `show`. All of them go through the same read-only connection, have fixed output limits, name the zone on every result and sort in a fixed order that ends in an id. A fixed set of 30 `kb` commands in `tests/okr2-queries.txt` and a runner prove the output is byte-identical across runs and a rebuild.

## Boundaries & Constraints

**Always:**
- INV-3c, INV-8a, INV-8b, INV-8c, INV-6e. AD-6, AD-7, AD-9, AD-12.
- Python 3.12 standard library only. Query code never imports `kb/build/`. Every command opens databases only through `kb.query.sql.connect()` (`mode=ro` plus the authorizer).
- Limits: search ≤ 10 hits per call, each snippet ≤ 300 characters; show ≤ 8,000 characters (unchanged); sql ≤ 200 rows, each cell ≤ 1,000 characters and the whole output ≤ 48,000 characters; path ≤ 6 hops; cite-check ≤ 50 citations per call.
- Every hit, path hop and cite-check line names its zone. Output is plain text with one record per block. Errors go to stderr with exit ≠ 0.
- Order: search ranks each database by bm25, then section_id, and interleaves the databases' lists by rank (Decision, Kamal, 2026-12-13: bm25 scores are per database, so a plain merge pushed every P2 hit out of the top 10 for "source key"); path expands neighbours in sorted id order; cite-check keeps input order. No timestamps and no `build_info` values in any output.
- Decision (Kamal, 2026-12-13): `kb sql` cuts any cell over 1,000 characters (`…[+N chars; read it with kb show]`) and stops the whole output at 48,000 characters with the truncated line. Measured: no column comment, description, key or index list is over 1,000; cut are view SQL (728 of 1,405), section text and 24 HDL lines; a 200-row `select *` fact query is 22–34K characters.
- Decision (Kamal, 2026-12-13): cite-check normalises whitespace and treats ’ ‘ as ' and “ ” as " on both sides before matching.
- Databases are only attached side by side, never merged. Each result row comes from one database file.

**Never:**
- Build changes or schema changes, unless a query proves an index is missing (none known).
- `kb guide`, AGENT.md, source cards, recipes (story 1.5). `kb test` as a command (OKR-4 is 1.5). AI extraction (1.4).
- No network access, no pip packages.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| CAP-3 | Prose search | `kb search "source key"` | ≤ 10 blocks: section_id, zone, area, document, heading path, pages, snippet ≤ 300 chars; P2 sections among the hits | none |
| CAP-3 | Filters, paging | `--area payroll`, `--doc p2-fahdl`, `--page 2` | only matching hits; page 2 is hits 11–20 in the same order | an unknown area or doc is refused, with the list of valid values |
| CAP-3 | Raw FTS input | `kb search "PER_ALL_PEOPLE_F.PERSON_ID"`; `--fts 'source NEAR key'` | default input is quoted as phrases, so punctuation never breaks FTS5 syntax; `--fts` passes the input through as an FTS5 expression | bad `--fts` syntax: error, exit 2 |
| CAP-3 | No hits | a word that is not in the bank | "-- 0 hits" line | exit 0 |
| CAP-2 | Path | `kb path PER_ALL_ASSIGNMENTS_M PER_ALL_PEOPLE_F` | one shortest path ≤ 6 hops; each hop shows src, dst, edge kind, direction, detail, section_id, zone | none |
| CAP-2 | Bare names | `PER_ALL_PEOPLE_F`, `PER_ALL_PEOPLE_F.PERSON_ID` or a full node id | resolved through `nodes.name` / `node_id` | not found, or more than one match: error listing the candidates, exit 2 |
| CAP-2 | No path | the nodes are not connected within 6 hops | "-- no path within 6 hops" | exit 1 |
| INV-8c | Cite pass | `p2-fahdl#source-keys` plus a quote that is in its text | `PASS`, with zone | exit 0 |
| INV-8c | Cite fail | unknown section id; or a quote that is not in the section | `FAIL` with reason (`no such section` / `quote not found`) | exit 1 if any fail |
| INV-8c | Input forms | arguments `kb cite-check <section_id> [quote]`; or `--file F` / stdin, one `section_id<TAB>quote` per line | one result line per citation, in input order | more than 50 citations: refused, exit 2 |
| INV-8b | Long sql output | `kb sql "select * from fusion_view_sql order by view_name"` | cells over 1,000 chars cut with the marker; output stops before 48,000 chars with the truncated line; rows shown are whole rows | exit 0 |
| INV-8b | Write attempt | `kb sql "delete …"` (existing) | refused | exit 2 |
| OKR-2 | Fixed set | `tests/okr2-queries.txt`, 30 commands covering search, show, sql, path and cite-check | runner output byte-identical across 3 runs and across a full rebuild | runner names every query whose output differs |

</frozen-after-approval>

## Code Map

- `kb/query/sql.py` -- `connect(databases)` attaches every existing database read-only, as `pub_model`, `pub_guides` and `int`, and sets `query_only` and the authorizer. Reuse it for every new command. `QueryError` → CLI stderr. `zone_label()`, `format_tsv`/`format_blocks`: keep as they are.
- `kb/query/show.py` -- `find_section()` loops over the attached aliases. cite-check reuses it to find a section and its text, including P1 text rebuilt by the `p1_section_text` view.
- `kb/paths.py` -- `DATABASES` alias → (path, zone).
- `kb/cli.py` -- the subcommand pattern (`_cmd_*`, lazy imports, exit 2 on refusal). Add `search`, `path` and `cite-check`, and update the module docstring.
- `kb/schema.sql` (read only) -- `sections_fts(fts_title, fts_heading_path, fts_text)` is external-content over the `sections_fts_content` view. Join `sections_fts.rowid = sections.section_no`, and qualify the alias for each database (`pub_guides.sections_fts`). Both public databases have one. `edges(src,dst,kind,detail,section_id,method,zone)` and `nodes(node_id,system,kind,name,…)` are views. `edges WHERE src=?` takes about 13 ms and `WHERE dst=?` about 30 ms. A full `SELECT src,dst,kind,detail,section_id,zone FROM edges` takes 0.25 s for 178,870 rows (has_column 171,536, foreign_key 3,459, mentions_fk 3,875). The guides database has no edges.
- Measured: an FTS match with bm25 `ORDER BY` and `LIMIT 10` takes about 1 ms. `nodes WHERE name=?` takes 30 ms. A P1 section's text can be 17,000+ characters.
- `tests/test_p1.py` -- the patterns to copy: `kb_cli()` subprocess helper, `BuiltDBTest` (skips unless DBs exist). Do not change its assertions.

## Tasks & Acceptance

**Execution:**
- [x] `kb/query/sql.py` -- cell cap (1,000) and output cap (48,000) in `format_tsv`/`format_blocks`: rows are added while the output fits, then the truncated line; the help text states both limits; `tests/test_p1.py` expectations adjusted only if a check there relied on uncut cells -- INV-8b
- [x] `kb/query/search.py` -- build the FTS query (default: split on whitespace, keep `"…"` phrases, quote each term as an FTS5 string, AND them; `--fts` raw). For each attached database, select section_no, bm25 and the section fields, with `--area`/`--doc` filters. Merge the results sorted by (bm25, section_id), then page 10 at a time. The snippet is built in Python: a ≤ 300-character window around the first matched term, with whitespace collapsed. The footer gives the hit count shown, the total and the zones. -- CAP-3, AD-7
- [x] `kb/query/path.py` -- resolve endpoints (node_id exact, else `nodes.name = upper(arg)` across databases). Load every database's edges once into an undirected adjacency map that keeps the direction of each edge. Run a bidirectional or plain BFS of depth ≤ 6, expanding neighbours in sorted (node, kind, section_id) order, and print the first shortest path, one block per hop. -- CAP-2, AD-7
- [x] `kb/query/cite.py` -- parse the citations. For each one, use `find_section`, normalise both texts, test the quote as a substring and report PASS/FAIL with zone, doc and reason. Cap the input at 50 citations. -- INV-8c, AD-6
- [x] `kb/cli.py` -- the `search`, `path` and `cite-check` subcommands with help text that states the limits. Exit codes: 0 ok, 1 not found or failed check, 2 refused or invalid. -- single entry point
- [x] `tests/okr2-queries.txt` -- 30 fixed command lines (shlex): 8 search, 6 sql, 6 show, 5 path, 5 cite-check, mixing both databases and the error cases. -- OKR-2
- [x] `tests/okr2.py` -- runner: `python3 -m tests.okr2 [--runs 3] [--save F] [--compare F]`. It runs each line as `python3 -m kb …` and records the stdout, stderr and exit code, then reports which queries differ between runs or against a saved file. -- OKR-2, INV-3c
- [x] `tests/test_query.py` -- the matrix rows above against the real DBs, a write-refusal check for each new command's connection, and the OKR-2 set run 3 times and compared. -- tests

**Acceptance Criteria:**
- OKR-2: WHEN `python3 -m tests.okr2 --runs 3` runs, all 30 queries shall give identical output in every run.
- OKR-2: WHEN the output saved before `python3 -m kb build --source all` is compared after it, all 30 queries shall be identical.
- INV-8b: WHEN any of the 30 queries runs, its output shall stay within that command's limit.
- INV-8c: WHEN `kb cite-check` is given a section id and a quote copied from `kb show`, it shall pass; WHEN the quote is altered by one word, it shall fail.
- INV-8a: WHEN `python3 -m kb --help` runs, it shall list build, search, show, sql, path and cite-check.

## Implementation Notes

- **Search merge (deviation, see Plan Change Log).** Measured: for `kb search "source key"`, 15 P1 hits score better (bm25 ≈ -11) than the best P2 hit (≈ -6), so a plain (bm25, section_id) merge returns no P2 section and fails the CAP-3 matrix row. Each database is still ranked by (bm25, section_id); the lists are interleaved by rank (rank, alias, section_id). With `--doc` (one database) the order is plain bm25 then section_id. Scores are never printed.
- **sql cell cap** applies to the value; TSV escaping (`\n`, `\t`, `\\`) is applied after the cut, so an escaped cell can display a few more characters than 1,000. The output cap counts the whole output, footer included.
- **find_section** now also returns `db` (the alias it was found in), so cite-check can name `public (pub_guides)`; `show` output is unchanged.
- **path** search loads all edges (≈ 0.6 s per call). The P1 data has no `mentions_fk` edge from `PER_ALL_ASSIGNMENTS_M.PERSON_ID`, so the shortest route to `PER_ALL_PEOPLE_F` runs through `HRE_TOUCHPT_SUMMARY` (4 hops). That is a data/build question, not a query one.
- **No path** prints `-- no path within 6 hops from A to B` on stdout, exit 1 (a result, like `-- 0 hits`); unknown or ambiguous nodes go to stderr, exit 2.
- **OKR-2 runner** stores stdout/stderr as bytes (base64 in the --save JSON), runs the 30 lines 4 at a time, and also checks each output against its command's limit.
- Verified 2026-12-13: `tests.test_query` 22 tests OK; `tests.test_p1 tests.test_guides` 47 OK; `tests.okr2 --runs 3` 30/30 identical; after `kb build --source all`, `--compare` 30/30 identical (database files then restored from git, since only `build_info` bytes differ).

## Plan Change Log

- 2026-12-13 (implementation): `kb search` merges databases by per-database rank instead of raw bm25, because raw bm25 is not comparable across corpora and the plain merge failed the frozen CAP-3 row ("P2 sections among the hits"). Order within a database is unchanged (bm25, then section_id). Revisit with the OKR-4 noise counter.

## Review Triage Log

Review pass 1 (lens: quick). Verdicts: high 0, medium 0, low 10, false 0, maybe-false 0. (Before review: Kamal chose rank interleaving for the search merge; recorded in Always.)

| # | Finding | Verdict | Route | Evidence |
|---|---------|---------|-------|----------|
| 1 | cite-check reports a missing database as FAIL "no such section", exit 1 | low | patch | Confirmed: `check()` catches every `QueryError`, including `connect()`'s "no database found". Direct fix: catch only "no section". |
| 2 | `--fts` snippet terms include NEAR distances and column-filter names | low | patch | Confirmed in `build_match(raw=True)`: `\w+` keeps "3" from `NEAR(source key, 3)`. Direct fix: drop numbers and `name:` prefixes. |
| 3 | Some FTS5 parse errors print `error:` instead of "bad FTS5 expression" | low | patch | Confirmed: `unterminated string` does not match the message filter. Exit is still 2. Direct fix in raw mode. |
| 4 | A huge `--page` raises OverflowError with a traceback | low | rejected | Needs `--page` near 10^18, which no agent or user sends. The fix adds a guard. |
| 5 | Edge and node queries in path have no ORDER BY (AD-9) | low | patch | Confirmed. Output is already deterministic through the Python sort, but AD-9 is literal and the fix is two clauses. |
| 6 | path and search take the zone from config, not from the row (AD-12) | low | patch | Confirmed. They agree today (one zone per file). Direct fix: select the row's `zone`, as `kb show` does. |
| 7 | `kb show` exits 1 for an invalid `--page` or a missing database, against the new exit-code contract | low | patch | Confirmed in `_cmd_show`. The contract was added by this change. Direct fix by error kind. |
| 8 | The okr2 runner does not check the cell cap, or the row cap for `--blocks` | low | rejected | The cell and output caps are asserted in `tests/test_query.py` (`TestSqlLimits`). Duplicating them in the runner adds code for no new coverage. |
| 9 | Snippet regex misses names written with other separators (e.g. `PER ALL PEOPLE F`) | low | rejected | Real but rare: the snippet then falls back to the text start, and the hit itself is still correct. A fix needs FTS-tokenizer-aware matching. |
| 10 | An empty or blank quote passes as "section exists (no quote)" | false | rejected | Design Notes: a citation with no quote passes when the section exists, and a blank quote is no quote. The output says "(no quote)", so the agent is told. |

## Design Notes

- **Search output block** (golden):
  ```
  section_id: p2-fahdl#source-keys
  zone: public (pub_guides)   area: core-hr
  document: <title> (p2-fahdl), pages 31-33
  heading: … > Source Keys
  snippet: …Every record you load has a source key…
  ```
  Footer: `-- hits 1-10 of 57; zone: public (pub_guides), public (pub_model); next: --page 2`.
- **Scores across databases.** The two databases compute bm25 from their own corpus statistics, so a score from one is not strictly comparable with a score from the other. The merge is still deterministic, because ties are broken by section_id, and `--doc` narrows a search to one database. Tuning the merge is left for the OKR-4 noise counter.
- **Path is undirected** because an agent needs the join route whichever side holds the key. Each hop states the stored direction (`→` or `←`). Loading all edges (0.25 s) beats one query per node (13–30 ms each, thousands of nodes at depth 6). Exactly one shortest path is printed, and the order is fixed because neighbours are expanded sorted. Hops along `has_column` are allowed, so column endpoints work.
- **cite-check normalisation:** fold curly quotes, collapse whitespace runs to one space, then a substring test (AD-6). A citation with no quote passes when the section exists.
- **No new shared helpers** beyond reusing `connect`/`find_section`. The three formatters stay in their own modules, because each prints a different block shape.

## Verification

**Commands:**
- `python3 -m unittest tests.test_query -v` -- expected: pass
- `python3 -m unittest tests.test_p1 tests.test_guides` -- expected: still pass
- `python3 -m tests.okr2 --runs 3 --save /tmp/claude-1000/s/013134547918/scratchpad/okr2-a.txt` -- expected: 30/30 identical
- `python3 -m kb build --source all && python3 -m tests.okr2 --runs 1 --compare /tmp/claude-1000/s/013134547918/scratchpad/okr2-a.txt` -- expected: 30/30 identical after rebuild
