---
title: 'An agent that answers and cites'
type: feature
ticket: '5'
created: '2026-12-13'
status: built
baseline_revision: '25bfad2d49031189d1880eff43c30208129dd45d'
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

**Traces:** CAP-6, INV-6a, INV-6d, INV-7a, INV-7b, INV-8a, INV-8d, OKR-4

**Problem:** The bank and the bounded `kb` commands exist, but an agent has no guide. Nothing tells it our versions, what each source holds, which views to query or how to answer and cite, so it cannot answer the OKR-4 public questions with checked citations.

**Approach:** `kb guide` generates `knowledge/guide/AGENT.md` (the "Our implementation" block first, then each public source's release, the commands and their limits, a schema cheat-sheet over views only, and the answer format) and one source card per public source from sources.md plus database counts. Hand-written recipes sit in `knowledge/guide/recipes/`: search, a fan-out recipe and a single-agent fallback. A fixed OKR-4 question set and a checker script turn an agent's answers into a pass/fail citation report that Kamal reviews.

## Boundaries & Constraints

**Always:**
- INV-6a, INV-6d, INV-7a, INV-7b, INV-8a, INV-8d. AD-6, AD-9, AD-13.
- Python 3.12 stdlib only. `kb guide` reads databases only through `kb.query.sql.connect()` and never imports `kb/build/`.
- Generated files are byte-identical on rerun: no timestamps and no `build_info` values; sources and tables in id order.
- Guide text names only views and fact tables (`sections`, `sections_fts`, `nodes`, `edges`, `fusion_columns`, `fusion_tables`, `fusion_keys`, `fusion_indexes`, `fusion_view_sql`, `hdl_examples`, `hdl_attributes`, `stated_mappings`, `glossary`, `documents`), never a `*_rows` table, with one example query for each.
- Size for 128K: AGENT.md ≤ 24,000 characters; each source card ≤ 6,000; each recipe ≤ 8,000. `kb guide` fails above them.
- Decision (Kamal, 2026-12-13): the OKR-4 set is 10 EBS columns drafted here, across domains: PER_ALL_PEOPLE_F.EMPLOYEE_NUMBER, PER_ALL_PEOPLE_F.EMAIL_ADDRESS, PER_ADDRESSES.POSTAL_CODE, PER_ALL_ASSIGNMENTS_F.JOB_ID, PER_GRADES.NAME, PER_PAY_PROPOSALS.PROPOSED_SALARY_N, PAY_ELEMENT_ENTRY_VALUES_F.SCREEN_ENTRY_VALUE, BEN_PRTT_ENRT_RSLT_F.BNFT_AMT, PER_ABSENCE_ATTENDANCES.DATE_START, OTA_DELEGATE_BOOKINGS.DATE_BOOKING_PLACED. Each asks the public card lines: EBS meaning, Fusion holds it, HDL attribute, extract reads, back to EBS.
- Decision (Kamal, 2026-12-13): "Our implementation" holds defaults marked `confirmed = false`: Fusion 26D, EBS 12.2, applications PER PAY BEN OTA IRC SSP, legislations and HDL SourceSystemOwner "unknown". The guide tells the agent to say an unconfirmed value is unconfirmed when it uses it.
- Decision (Kamal, 2026-12-13): the OKR-4 run is one Sonnet agent per question for all 10 (single-agent recipe), plus the fan-out recipe (one Haiku helper per card line, 15 `kb` commands each, then not-found + where looked) on 2 questions to compare.
- Decision (Kamal, 2026-12-13): also run the 10 questions once with one Haiku agent per question (single-agent recipe), to see how a small model does; the checker runs on each set separately.
- Decision (Kamal, 2026-12-13): no `kb test` command in this story; the OKR-4 checker stays a script under `tests/`.
- Recipes carry the 1.3 trial and 1.4 lessons: read `fusion_columns.comments`; narrow with `--doc`; search with few words; batch `kb cite-check` once at the end; rows with `value` set and `description` NULL in `hdl_attributes` are examples; `object` can be NULL, so search by section too.

**Never:**
- Internal zone content, internal recipes, translation cards or the card file format (E03, phase 2). Build, schema or query-command changes. A `kb test` command.
- An agent reading raw files or database files directly (INV-8a); network access; pip packages.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| INV-7a | Guide opens with our versions | `kb guide` | AGENT.md's first section is "Our implementation" from `our-implementation.toml`, then a release line per public source (P1–P7, from `documents`) | toml missing or a required key missing: error naming it, exit 2, no file written |
| CAP-6 | Source cards | `kb guide` | `knowledge/guide/sources/P1.md`…`P7.md`: name, part number, release, why it matters and preprocessing (from sources.md), documents, section and fact-row counts by method, area list, example queries | sources.md row and `documents` disagree on part number: exit 2 |
| CAP-6 | Rerun | `kb guide` twice | identical bytes | none |
| INV-8d | Size | any generated file over its limit | nothing written | exit 2, names the file and its size |
| OKR-4 | Checker pass | an answer file in the fixed format, every citation valid | per question: lines with facts, not-found lines with where looked, citation PASS count | exit 0 |
| INV-6a | Fact without zone or citation | a fact line with no `cite:` or no zone | that answer fails, line named | exit 1 |
| INV-6d | Public only | an answer without "no internal confirmation" | that answer fails | exit 1 |
| OKR-4 | Bad citation | a quote not in its section | FAIL line from `kb cite-check` | exit 1 |
| OKR-4 | Not found | a card line answered "not found" with no `looked:` list | that answer fails | exit 1 |

</frozen-after-approval>

## Code Map

- `kb/cli.py` -- subcommand pattern (`_cmd_*`, lazy import, exit 2 refused). Add `guide`; update the module docstring.
- `kb/query/sql.py` -- `connect()` attaches `pub_model`, `pub_guides`, `int` read-only; `QueryError`. Reuse for all counts.
- `kb/paths.py` -- add `GUIDE = REPO/"knowledge"/"guide"` and `SOURCES_MD` (the PRD's `sources.md`).
- `kb/schema.sql` (read only) -- views `sections`, `nodes`, `edges`, `fusion_columns`; fact tables `hdl_examples`, `hdl_attributes` (12,276 parsed, 2,737 ai-parsed), `stated_mappings` (19), `glossary` (2,291); every row has `section_id`, `method`, `zone`, `area`. `documents(doc_id, source_id, title, part_number, release, raw_path, zone)`: 13 guide docs plus P1 in `pub_model`. Fusion releases print "FA Latest"; P5 "12.2"; P6 "11.1.7".
- `Documents/planning-artifacts/initiative-knowledge-bank/prd-knowledge-bank/sources.md` -- "## Public" table, rows `| P1 | … |` with 6 cells: #, Name, Where, Why, Preprocessing, Folder.
- `kb/config/areas.toml` -- the area list for the cards and the EBS-prefix → area table in the search recipe.
- `tests/okr2.py`, `tests/test_query.py` -- runner and real-DB test patterns (`kb_cli()`, skip unless DBs exist).
- `kb/query/cite.py` -- `parse_lines`, `check` (≤ 50 per call): the checker calls `kb cite-check --file` in batches of 50.

## Tasks & Acceptance

**Execution:**
- [x] `knowledge/guide/our-implementation.toml` -- our Fusion release, EBS version, licensed applications, legislations, HDL `SourceSystemOwner`, each value with `confirmed = true|false` -- INV-7a
- [x] `kb/guide.py` -- parse sources.md public rows; read counts through `connect()`; render AGENT.md and the 7 cards; size checks; write temp then rename -- AD-13, INV-8d
- [x] `kb/cli.py`, `kb/paths.py` -- `kb guide` -- INV-8a
- [x] `knowledge/guide/recipes/search.md` -- facts first then prose, per card line which sources and commands, EBS-prefix → area defaults (OQ-8), 1.3/1.4 lessons, release-difference rule (INV-7b), zone labels and "no internal confirmation" (INV-6a, INV-6d) -- CAP-6
- [x] `knowledge/guide/recipes/fan-out.md`, `single-agent.md` -- helper per card line or source with reply format (fact, section_id, quote, zone | not-found + looked), command budget, collate, one batched cite-check; same steps in one agent for runtimes without subagents -- INV-8d
- [x] `tests/okr4-questions.md` -- the OKR-4 public question set -- OKR-4
- [x] `tests/okr4.py` -- checker: `python3 -m tests.okr4 <answers dir>` parses each answer, checks the matrix rules, batch cite-checks, prints a per-question table and the counter-metrics (not-found count; sections opened but not cited) -- OKR-4
- [x] `tests/test_guide.py` -- matrix rows for `kb guide` and the checker (good and bad fixture answers) -- tests
- [x] run the OKR-4 questions with the agent per the recipes; answers saved to `tests/okr4-answers/`; checker run -- OKR-4

**Acceptance Criteria:**
- OKR-4: WHEN `python3 -m tests.okr4 tests/okr4-answers` runs, every answer shall cite document and section for each fact and every citation shall pass `kb cite-check`.
- OKR-4: WHEN Kamal reviews the answers, at least 8 of 10 shall be judged correct or a correct "not found" with where looked.
- INV-7a: WHEN an agent opens `knowledge/guide/AGENT.md`, the first section it reads shall be "Our implementation".
- INV-8a: WHEN the recipes are followed, the only commands they name shall be `kb` commands.

## Implementation Notes

- Checker results, 2026-12-13 (`python3 -m tests.okr4 …`): Sonnet one agent per question `tests/okr4-answers/` 10/10, 61/61 citations PASS; Haiku one agent per question `tests/okr4-answers-haiku/` 8/10, 61/61 PASS (Q02 fact without cite, Q08 header names BEN_PRTT_ENRT_RSLT; kept as the record); fan-out on Q02 and Q07 `tests/okr4-answers-fanout/` (`--partial`) 2/2, 14/14 PASS. Fan-out ran about 40 `kb` commands per question against 11–15 for a single agent, and found more facts on Q02 (10 against 5).
- Negative set (Kamal, 2026-12-13): `tests/okr4-traps.md` (Q91, Q92 made-up columns; Q93 PER_ALL_PEOPLE_F.ATTRIBUTE5). Sonnet and Haiku each 2/3 by the checker, every citation PASS (9/9, 21/21). No agent invented a mapping for a made-up column; every such fact is general context or marked inferred. Haiku pads with more inferred candidates. The two checker failures are a `cite:` under a `not-found:` line (evidence for an absence), which the answer format does not allow.
- Kamal's review (AC 2, at least 8 of 10) is open. Review notes: Q04, Q09, Q10 cite bare column names (recipe now forbids it); `opened:` undercounts because agents quoted from sql/search output, so the noise counter reads near 0.
- Decision (Kamal, 2026-12-13): inferred facts stay allowed. Haiku's guesses were grounded in cited facts and labelled inferred, and inferred already ranks lowest in trust; no ban on gap-filling and no candidate-only format.
- Checker is stricter than the matrix: quote required on every cite, `release:` required and must name a differing-release source cited (P6), full set required unless `--partial`, `[internal]` facts fail while no internal database exists.

## Plan Change Log

## Review Triage Log

Review pass 1 (lens: quick). Verdicts: high 0, medium 4, low 8, false 2, maybe-false 0. Kamal also asked for more negative tests (sent with the patches).

| # | Finding | Verdict | Route | Evidence |
|---|---------|---------|-------|----------|
| 1 | Checker passes a set with missing answers | medium | patch | Confirmed: `missing` only prints. Fix: full set required, `--partial` for the fan-out set. |
| 2 | Second bad-header file reported "answered twice" | low | patch | Confirmed: `seen` keyed on empty qid. Direct fix. |
| 3 | `release:` checked for presence only (INV-7b) | medium | patch | Confirmed in `rule_problems`. Fix: citing a differing-release document (P6) requires naming it. |
| 4 | "opened but not cited" understated (Q02, Q09 `opened: none`) | low | rejected | Real, but in the answers, not the code: agents quoted from sql/search output instead of `kb show`. Reported to Kamal as a limit of the noise counter for this run. |
| 5 | Haiku Q02 fails the checker, not recorded | false | rejected | Known and kept on purpose as the record of the small model's run; recorded in Implementation Notes. |
| 6 | Citations pass but do not support the fact (Q04, Q09, Q10 bare names) | medium | patch | Confirmed by reading. Recipe rule added: the quote must state the fact. Answers flagged for Kamal's review. |
| 7 | Recipes tell the agent to write a file (INV-8a) | low | patch | The file is input to `kb cite-check --file`, no other command is named; fix gives a scratch location outside the repo. |
| 8 | search.md says no internal database exists, as fixed fact | low | patch | Will contradict AGENT.md once `int` exists. Direct wording fix. |
| 9 | P5 part numbers never checked against sources.md | false | rejected | P5's sources.md row names no part numbers, so the two cannot disagree; the matrix row is about a disagreement. |
| 10 | `--area` list hard-coded in AGENT.md | low | patch | Confirmed; read from areas.toml. |
| 11 | Stale cards deleted before writes; OSError not a refusal | low | patch | Order fix only (delete after writes). Catching OSError rejected: needs disk-full or permission failure, and adds a branch. |
| 12 | cli docstring lists `guide` as read-only | low | patch | Confirmed. Direct fix. |
| 13 | `test_committed_guide_is_current` rewrites committed files | medium | patch | Confirmed: runs `kb guide` without `--guide-dir`. Generate into scratch, compare bytes. |
| 14 | Plan tasks unticked, results not recorded | low | rejected | Plan bookkeeping, no code defect; tasks ticked and results recorded at presentation. |

## Design Notes

- **Answer format** (one file per question, parsed by the checker):
  ```
  # Q03 PER_ALL_PEOPLE_F.EMAIL_ADDRESS
  ## Fusion holds it
  - fact: Fusion keeps work email in PER_EMAIL_ADDRESSES.EMAIL_ADDRESS. [public]
    cite: p1-oedmh#per-email-addresses | "EMAIL_ADDRESS"
  ## Extract reads
  - not-found: no DBI list in the bank. looked: kb search "email" --doc p7-fahex; …
  internal: no internal confirmation
  release: our 26D; P6 is 11.1.7 (older)
  opened: p1-oedmh#per-email-addresses, p3-fahbo#person-email
  ```
- **Generated vs hand-written:** cards and AGENT.md are generated; recipes are hand-written (AD-13). AGENT.md links the recipes, never copies them.

## Verification

**Commands:**
- `python3 -m kb guide` twice, then `git diff --stat knowledge/guide` after the second -- expected: exit 0; no diff
- `python3 -m unittest tests.test_guide tests.test_query -v` -- expected: pass
- `python3 -m tests.okr4 tests/okr4-answers` -- expected: exit 0, every citation PASS

