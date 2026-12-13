---
title: 'AI extraction, in full'
type: feature
ticket: '4'
created: '2026-12-13'
status: built
baseline_revision: '9ffc4b1bb53f5e6200640151085094fd0d08962b'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - Documents/planning-artifacts/initiative-knowledge-bank/arch-spine-knowledge-bank/arch-spine-knowledge-bank.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** CAP-4, CAP-7, INV-3b, OKR-3

**Problem:** The guides hold facts code cannot read from layout text: P3 attribute tables (424 pages, 16 table shapes), P6 mapping tables, glossary terms, and explicit `TABLE.COLUMN` statements (~80 in P3–P6). Without them an agent cannot name an object's attributes or a term's meaning with a citation.

**Approach:** The guides build queues one job per page for each new kind. Haiku subagents, run from Claude Code outside the build, extract rows into frozen JSONL under `knowledge/public/extracted/`; rows that fail the code check are re-run once by a larger model. The next build checks every row against the page text and loads passing rows as `ai-parsed`; the report lists every job's outcome.

## Boundaries & Constraints

**Always:**
- INV-3b: every loaded row carries `section_id`, `page`, `method='ai-parsed'` (or `parsed`), `zone='public'`, non-NULL `area`, and `model` for AI rows.
- AD-8: a row loads only if every name and value in it is found, whitespace collapsed, in its page's `pdftotext` text (plain or layout mode) and its `section_id` is a section covering that page whose text contains the row's key name. Failing rows go to the report and back to the queue with `tier=larger`; no row is retried more than once per tier.
- AD-1 (stdlib + poppler), AD-2 (temp DB renamed after checks), AD-9 (sorted inputs and outputs, no timestamps in rows), AD-11 report. `public-guides.db` ≤ 45 MB.
- The build never calls a model. Extracted files are committed and not regenerated unless the source PDF changes. Model ids live in `kb/config/models.toml`.
- Existing builds, queue kinds (`section-split`, `section-start`) and tests keep working; OKR-2 query outputs unchanged.
- Decision (Kamal, 2026-12-13): no guide prints Worker `PersonAddress`/`PersonEmail` attributes; the rule stands (nothing inferred). The report lists them as "not printed in any downloaded guide"; acceptance uses objects P3 prints (CalculationCard p. 409, succession external candidate p. 1087).
- Decision (Kamal, 2026-12-13): attribute names from P3 METADATA lines (201 objects) load into `hdl_attributes` by code (`method='parsed'`); AI tables add descriptions, keys, values. "Every P3 object" = every object named in a P3 METADATA line or attribute table.
- Decision (Kamal, 2026-12-13): glossaries (6 EBS + P6) are parsed by code (`parsed`); only pages that do not fit the term/definition layout are queued (`glossary` kind).
- Decision (Kamal, 2026-12-13): e59061 `section-split` and the 9 `section-start` jobs stay queued and counted; not in this story.
- Decision (Kamal, 2026-12-13): the extraction run happens in this build session with Haiku subagents (~10 jobs each), then a larger tier (Sonnet) on failed jobs; chunked and resumable.

**Never:**
- `kb guide`, source cards, AGENT.md recipes (story 1.5). Splitting e59061 by window heading (later ticket).
- Inferring attributes from P1 columns or HDL naming conventions; adding new public sources.
- pip packages, network calls in the build.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| CAP-4 | P3 attribute table | p3-fahbo p. 409 Involuntary Deductions card table | one `hdl_attributes` row per table row: object `CalculationCard`, attribute `SourceSystemId`, alt user keys, description; `ai-parsed` | none |
| CAP-4 | Table over a page break | table continues on next page under a repeated header | rows from both pages, each citing its own page | none |
| CAP-4 | Value not on page | row whose description is not in the page text | not loaded; report lists it with reason; job requeued `tier=larger` | after the larger tier fails: listed as failed, not retried |
| CAP-4 | P6 mapping table | e20378 ch. 10 "Mapping Subtask / Description" | `stated_mappings` rows, `ai-parsed` | none |
| CAP-4 | Glossary | "Accrual Term" in p5-e59060 Glossary | `glossary` row term + definition citing the glossary section, `parsed` | page not fitting the layout → `glossary` job |
| CAP-4 | METADATA attributes | P3 `METADATA\|CalculationCard\|SourceSystemId\|…` | one `hdl_attributes` row per attribute name, `parsed`, citing the line's section | none |
| CAP-7 | Not in any guide | Worker PersonAddress / PersonEmail | report lists them as "not printed in any downloaded guide" | none |
| CAP-4 | TABLE.COLUMN statement | page sentence naming `PER_ALL_PEOPLE_F.PERSON_ID` | `stated_mappings` row (statement kind) with the sentence as quote | none |
| CAP-4 | Job with nothing to extract | queued page whose table is not an attribute table | job marked `empty` in the extracted file; counted in report | none |
| CAP-7 | Job accounting | every queue job | report: per kind, jobs loaded / empty / failed / pending; every P3 object with attributes loaded or listed with a reason | none |
| INV-3b | Cite | any loaded row | `kb cite-check '<section_id>' '<attribute name>'` passes | none |
| OKR-3 | Rebuild | build twice with the same extracted files | identical `kb sql` output and queue bytes | none |

</frozen-after-approval>

## Code Map

- `kb/build/__init__.py` -- `build_guides` (l. 247): collects jobs, writes `ai-queue.jsonl` sorted (l. 409); `GUIDES_FACT_TABLES`, `GUIDES_COUNTED`, `run_checks(con, fact_tables)` (non-NULL area etc.); `_queue_section(sections, page)` picks a page's section. Add detectors' jobs and the AI-row load here; do not change P1.
- `kb/build/pdf_sections.py` -- `read_layout_pages`, `strip_page`, `collapse`, `norm` (’→', whitespace): reuse for the check text; `Section` has `page_from/page_to/text`. Add a plain-mode page reader beside `read_layout_pages`.
- `kb/build/guides.py` -- `GUIDES`, `SECTION_SPLIT` (e59061).
- `kb/build/report.py` -- guides entry renders `ai_queue_by_kind`; add an AI-extraction table (per kind: jobs, loaded rows, empty, failed, pending) and the failed-row list.
- `kb/schema.sql` -- add `hdl_attributes`, `stated_mappings`, `glossary`; same column conventions as `hdl_examples` plus `page`, `model`.
- `kb/cli.py` -- `build_parser` (l. 174): add `kb ai-queue` (list pending jobs by kind/tier; `--job ID` prints the job with its page's plain text and its sections) and `kb ai-collect` (validate chunk outputs, merge into `extracted/`).
- `kb/query/cite.py` -- unchanged; acceptance uses it.
- `tests/test_guides.py` -- fixture-build pattern; `tests/okr2.py` + `okr2-queries.txt` must still pass.
- Survey facts: plain-mode `pdftotext -f N -l N` keeps a table cell's wrapped text contiguous (layout mode interleaves columns), so the check uses plain text with layout as fallback. P3 attribute-table headers: `HCM Data Loader Attribute | Alternative User Key Attributes | Functional Description` (394), `Attribute | Value` (83), `HCM Data Loader Attribute | Functional Description` (41), 13 rarer shapes; 424 pages. No guide prints Worker `PersonAddress`/`PersonEmail` attribute lists or METADATA lines (only Candidate/Location). P3 METADATA lines name 201 objects. EBS glossary: 6 books × ~42 pages, P6 glossary 12 pages; term line at the body indent, definition lines below, blank line between.

## Tasks & Acceptance

**Execution:**
- [x] `kb/schema.sql` -- `hdl_attributes`, `stated_mappings`, `glossary` tables -- AD-3
- [x] `kb/config/models.toml`, `kb/config/extraction/<kind>.md` -- tier → model id; prompt and row format per kind (`p3-attributes`, `p6-mappings`, `table-column`, `glossary` fallback) -- AD-8
- [x] `kb/build/code_facts.py` -- glossary parser (term/definition by indent) and METADATA-line attribute names from `hdl_examples` -- decisions 2, 3
- [x] `kb/build/ai_jobs.py` -- page detectors per kind (header patterns above; P6 table pages; glossary pages the parser rejects; `TABLE.COLUMN` regex), returning queue jobs with `job_id = <doc_id>:<page>:<kind>`, `tier` -- CAP-4
- [x] `kb/build/ai_load.py` -- read `extracted/<source>/<kind>.jsonl`, check rows (AD-8 rule), return rows to load, failures, job outcomes; failed jobs requeued at `larger` tier -- CAP-4, INV-3b
- [x] `kb/build/__init__.py` -- wire jobs and loading into `build_guides`; area from the cited section; extend fact tables and counts -- CAP-7
- [x] `kb/build/report.py` -- AI table, failed rows with reasons, P3 objects with no loaded attribute and why -- CAP-7
- [x] `kb/cli.py` -- `ai-queue`, `ai-collect` -- AD-8 spend guard (chunked, resumable)
- [x] `tests/test_ai.py` -- matrix rows: check pass/fail on fixture rows, requeue at larger tier, empty job, rebuild identical, cite-check on loaded rows
- [x] `tests/okr3_sample.py` -- prints 20 ai-parsed rows (fixed seed) with doc, page and quote for Kamal's spot check
- [x] Extraction run -- Haiku subagents work `kb ai-queue` in chunks of ~10 jobs, `kb ai-collect` after each; then the larger tier on requeued jobs; commit extracted files and rebuild

**Acceptance Criteria:**
- CAP-4: WHEN the guides build runs after extraction, every P3 attribute-table job shall be loaded, empty, or listed as failed with a reason in the build report, and no job shall be pending.
- CAP-4: WHEN Kamal queries `hdl_attributes` for `CalculationCard` from p3-fahbo p. 409, it shall list `SourceSystemId` … `EffectiveStartDate` with descriptions and citations.
- INV-3b: WHEN `kb cite-check` runs on every loaded row's (section_id, key name), all shall pass.
- OKR-3: WHEN Kamal checks the 20 rows from `tests/okr3_sample.py` against the PDF pages, at least 19 shall match.

## Implementation Notes

- **Run.** 505 AI jobs: Haiku in 43 chunks of ~12, Sonnet on 60 requeued jobs in 7 chunks. Final: p3-attributes 425 (378 loaded, 3 empty, 44 failed, 2,737 rows), p6-mappings 21 (2 loaded, 17 empty, 2 failed), table-column 47 (8 loaded, 39 empty), glossary 12 misfit pages (all loaded). Code-parsed: 12,276 METADATA attribute names, 352 terms per EBS glossary, 119 in P6. Queue keeps only the 273 jobs from 1.2.
- **Models.** `models.toml`: haiku = `claude-haiku-5-5`, larger = `claude-sonnet-5-5`.
- **Cut values (found after the run).** Sonnet workers trimmed values to the longest piece printed in one run so the check would pass (`oraHrxCaXxPmUnique(PER_`, descriptions starting mid-sentence). Two code rules added to the AD-8 check: a value ending in `_ , ( - /` must be a whole plain-mode cell; a P3 description must not start lower-case. Neither rejects a Haiku row. Effect: 7 more P3 jobs failed (435–437, 445, 453, 663, 664). Known limit: a few Sonnet key lists on pp. 663–665, 812, 813 (`CardSequence,`) still load, because plain mode itself splits those cells; attribute names and descriptions there are whole.
- **Wrapped names fail honestly.** An attribute name wrapped inside a cell is not one string in the section text, so the section-key rule rejects it; those jobs are `failed` with the reason in the report.
- **One hand edit**: p3-fahbo:888 Number row re-added with `extra={}` after the collector rejected `null` values; the job later went to the larger tier.
- **Plan corrections**: the p.409 table's section is `p3-fahbo#load-involuntary-deduction-cards-for-canada`; P3 METADATA lines name 404 objects (201 was a narrower count).
- `object` is set only where the discriminator is printed on the page, so many AI rows have it NULL.
- **OKR-3 spot check (Kamal, 2026-12-13):** passed. Kamal checked the 20 rows from `tests/okr3_sample.py` (seed 3) against the PDF pages; the script now cites each as `(file, section, page)`.

## Plan Change Log

## Review Triage Log

Review pass 1 (lens: quick). Verdicts: high 0, medium 3, low 10, false 0, maybe-false 0.

| # | Finding | Verdict | Route | Evidence |
|---|---------|---------|-------|----------|
| 1 | `ai_collect` merges a job's accepted lines when others were rejected; job counts done, rejected rows lost | medium | patch | Confirmed in the merge loop; happened once (p3-fahbo:888, re-added by hand). Fix: merge a job only when none of its lines was rejected. |
| 2 | Prompt rule 6 (null for blank cells) vs `shape_problem` rejecting null inside `extra` | low | patch | Confirmed: root cause of the 888 rejection. Fix: drop nulls from `extra` in the collector, as for top-level fields. |
| 3 | Same job in two chunk files in one collect run is concatenated | low | rejected | Needs overlapping chunks; chunk lists were disjoint in the run. Fix adds a cross-file guard. |
| 4 | `extra` keys (column headers) never checked against the page (AD-8 "every name") | medium | patch | Confirmed in `row_values`. Measured: all 53 current keys are on their pages, so no loaded row changes. |
| 5 | `not_printed` ignores the parent object | low | rejected | No row names PersonAddress/PersonEmail under any parent; rows carry no parent column, so the fix needs new modelling. |
| 6 | CAP-7 object count misses objects named only by a table title (object NULL) | low | rejected | Those rows are loaded (with NULL object), so no attributes are missing; only the per-object tally is coarser. Fix needs table-title modelling. |
| 7 | `Attribute \| Value` example tables load as attribute rows | low | rejected | Rows are true to the page and sit in sections titled "Example of …"; the plan counted this header shape as an attribute table. Noted for 1.5 recipes (filter `value IS NOT NULL AND description IS NULL`). |
| 8 | Glossary definition crossing into a misfit page loads cut short | low | rejected | At most the entries crossing into the 12 misfit pages; fix restructures the parser/prompt split. |
| 9 | INV-3b test cite-checks only ai-parsed rows | medium | patch | Confirmed; AC covers every loaded row. Ran it: all 10,466 parsed (section_id, key) pairs pass. Fix extends the test, in-process. |
| 10 | Rebuild-identical not tested for `hdl_attributes` by the fixture | low | rejected | Verified by hand: two full builds gave identical queue bytes and identical `hdl_attributes` query output. Same call as 1.2 finding 7. |
| 11 | `run_checks` method set widened for `hdl_examples` too | low | rejected | No code path writes ai-parsed to `hdl_examples`; fix needs per-table method sets. |
| 12 | Line with an unknown tier is silently ignored | low | rejected | Only reachable by a hand edit with an invalid tier; the collector stamps tier. |
| 13 | `ai-queue --kind` not validated | low | patch | Confirmed; direct fix `choices=KINDS`. |

## Design Notes

- **Row check.** Collapse whitespace and apply `norm` to the value and the page text; each field must be a substring of the plain-mode or layout-mode page text. A row's key name (attribute, term, column) must also appear in its section's stored text, so cite-check passes with that quote.
- **Extracted line** (one per row, or one per empty job):
  `{"job_id":"p3-fahbo:409:p3-attributes","section_id":"p3-fahbo#involuntary-deductions-calculation-card-attributes","page":409,"object":"CalculationCard","attribute":"SourceSystemId","alt_user_keys":"CardSequence, AssignmentNumber, DirCardDefinitionName, LegislativeDataGroupName","description":"A unique identifier …","tier":"haiku","model":"claude-haiku-…","extracted_on":"2026-12-13"}`
- **Object name** for P3 tables comes from the page ("supplied against the CalculationCard file discriminator") when printed; otherwise the extractor gives the table title and `object` is NULL — the check never accepts a name not on the page.
- **Chunk outputs** go to `knowledge/public/work/ai-out/` (ignored); `ai-collect` validates and merges into the committed `extracted/` files sorted by job_id, position. A job counts as done once its rows or `empty` line are merged.

## Verification

**Commands:**
- `python3 -m unittest tests.test_ai tests.test_guides tests.test_query tests.test_p1 -v` -- expected: pass
- `python3 -m kb build --source guides` (twice) -- expected: exit 0, ≤ 45 MB, identical queue and `kb sql` outputs, report shows no pending AI jobs
- `python3 tests/okr2.py` -- expected: 30 queries unchanged
- `python3 tests/okr3_sample.py` -- expected: 20 rows for Kamal's spot check
