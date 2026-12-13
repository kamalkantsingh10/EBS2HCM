---
title: 'Every guide becomes cited sections'
type: feature
ticket: '2'
created: '2026-12-13'
status: built
baseline_revision: '01d1d1139868b89554bba20b3adf8b46747abf73'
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

**Traces:** CAP-1, CAP-3, CAP-7, INV-3a, INV-3b, INV-3c, OKR-2

**Problem:** The guides P2–P7 (13 PDFs, 6,582 pages) are downloaded but cannot be searched or cited. The agent needs prose sections with a heading path and pages, full-text search, an area on each section, and the HDL example lines as rows.

**Approach:** A stdlib-plus-poppler build (`kb build --source guides`) reads each PDF's outline and layout text, cuts one section per bookmark (P6 per printed Contents entry), tags areas from `kb/config/areas.toml`, extracts HDL example lines, and writes `public-guides.db` (temp file, renamed after checks). Pieces code cannot place go to `knowledge/public/work/ai-queue.jsonl`. The build report accounts for every page.

## Boundaries & Constraints

**Always:**
- INV-3a, INV-3b, INV-3c. Every section and `hdl_examples` row carries `section_id`, `method='parsed'`, `zone='public'` and a non-NULL `area`.
- AD-1 (stdlib + `pdftotext`, `pdftohtml`, `pdfinfo` only), AD-2 (raw read-only; temp DB renamed only after checks), AD-4 ids, AD-5 sections, AD-8 queue format, AD-9 (sorted inputs; no timestamps outside `build_info`), AD-11 report.
- `public-guides.db` ≤ 45,000,000 bytes; the build fails above it. One schema file: new tables go in `kb/schema.sql`.
- The P1 build, its database and its tests keep working; the only P1 change is `area`.
- Decision (Kamal, 2026-12-13): e59061 (4 bookmarks for 264 pages) keeps its 4 bookmark sections so it is searchable, and all its pages go to the AI queue (`kind=section-split`) for story 1.4 to split by window heading.
- Decision (Kamal, 2026-12-13): P1 gets areas here too. `areas.toml` maps each of P1's 34 table owners to an area; the P1 loader sets `area` on `fusion_tables`, `fusion_keys`, `fusion_indexes`, `fusion_view_sql` and P1 `section_rows`; P1 is rebuilt and its tests rerun.

**Never:**
- `kb search`, `path`, `cite-check` (story 1.3). AI extraction of P3 attribute tables, P6 mapping tables, glossary terms, `TABLE.COLUMN` statements, and queue jobs for them (story 1.4). `kb guide`, source cards (story 1.5).
- No mutool, qpdf or pip packages; no network; no model calls in the build.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| CAP-3 | Bookmark section | P2 bookmark "Source Keys" (any level) | one section `p2-fahdl#source-keys` with heading path from the book root, `page_from`/`page_to`, text from its heading to the next bookmark at same or higher level | none |
| CAP-3 | Same-page bookmarks | 2–8 bookmarks start on one page | each section starts at its own heading line; no text lost or duplicated between them | none |
| CAP-3 | Parent with children | chapter bookmark with child bookmarks | parent text = only its text before the first child | none |
| CAP-3 | Repeated title | two bookmarks "Overview" in one book | `…#overview`, `…#overview-2` in document order | none |
| CAP-3 | P6 (no outline) | e20378.pdf, printed Contents pp. 3–7, footer labels | one section per Contents entry; chapter list checked against `e20378/toc.htm` | on mismatch: that chapter's pages queued, kept as one section per page |
| CAP-3 | Heading not on page | bookmark title not found on its page | section starts at page top | job `kind=section-start` in AI queue; count in report |
| CAP-3 | HDL example | P3 `METADATA\|Worker\|…` wrapped over 2 lines and a page break | one `hdl_examples` row per logical line, rejoined by pipe count, running header dropped | none |
| CAP-7 | Page accounting | every PDF | each physical page is in a section, blank, or queued; totals equal `pdfinfo` pages | non-zero exit if not |
| CAP-7 | Unreadable PDF | poppler fails or outline XML does not parse | report names source, file, page, reason; exit ≠ 0; old DB kept | non-zero exit |
| INV-3c | Rebuild | build twice | same `kb sql` output for the same query; same `ai-queue.jsonl` bytes | none |
| CAP-3 | Area | any section | `area` from areas.toml: chapter rule, else document default | build fails if any NULL |
| CAP-3 | e59061 | 4-bookmark guide | 4 bookmark sections loaded; each of its pages has a `section-split` queue job; report counts them as queued | none |
| CAP-3 | P1 area | any P1 table, key, index, view SQL or section row | `area` from its table owner; P1 build fails if any NULL | non-zero exit |

</frozen-after-approval>

## Code Map

- `kb/build/__init__.py` -- `build_p1`, `create_db`, `run_checks`, `_rel`, `MAX_DB_BYTES`: reuse; add `build_guides` beside it with the same temp→check→rename shape. `run_checks` lists P1 fact tables: give it a table list parameter.
- `kb/build/report.py` -- renders one zone report with P1-shaped counts (`audit_skipped`, `expected (pages.txt)`). Report must now hold both public databases.
- `kb/build/p1_tables_views.py` -- `load()` writes `area` as NULL today; change only that, using the owner map from `areas.toml` (owners: PER, PAY, IRC, BEN, HRT, HWR, HRC, HWM, WLF, CMP, ANC, … 34 in all).
- `kb/cli.py` -- `_cmd_build` refuses anything but P1; `--raw-dir/--index-dir` hidden test options.
- `kb/schema.sql` -- `section_rows` already has `heading_path`, `page_from`, `page_to`, `area`; `sections` view and external-content `sections_fts` work for any DB. Add `hdl_examples` only.
- `kb/paths.py` -- `DATABASES["pub_guides"]` already points at `knowledge/public/index/public-guides.db`; `kb sql` and `kb show` already attach and read it.
- `tests/test_p1.py` -- pattern for real-DB tests plus a fixture build in a temp dir.
- Raw: `knowledge/public/raw/<folder>/*.pdf`, part numbers and releases in each `SOURCE.md`.
- Survey facts (poppler 24.02): `pdftohtml -xml -i -stdout` gives `<outline>` with nested `<item page="N">` (physical 1-based pages, titles entity-escaped); no y-position. `pdftotext -layout` split on `\f` gives physical pages; plain mode reorders text — do not use. Bookmark titles appear as a line (or line prefix, optional leading chapter number) on their page 99.7% of the time. 30–60% of bookmarks share a start page. Fusion books have 2 running header lines + a page-label footer; EBS books a footer line; P6 a footer with label `N-M`. Blank "intentionally left" pages exist; no scanned pages. Text ≈ 12 MB; a trial DB with external-content FTS was 21.4 MB.

## Tasks & Acceptance

**Execution:**
- [x] `kb/schema.sql` -- add `hdl_examples` (section_id, position, object, line_kind METADATA|MERGE|DELETE|SET|COMMENT, line_text, method, zone, area; PK section_id+position) -- AD-3
- [x] `kb/config/areas.toml` -- P1 owner → area for all 34 owners; per-document default area and chapter-title rules, written from the actual chapter bookmarks of each book -- AD-10
- [x] `kb/build/p1_tables_views.py`, `kb/build/__init__.py` -- P1 loader sets `area` from the owner map; P1 `run_checks` fails on NULL area -- AD-10
- [x] `kb/build/pdf_sections.py` -- outline reader, layout page reader, header/footer stripper per book family, section cutter, slugger, P6 Contents splitter with toc.htm check, HDL line extractor, area tagger; returns sections, hdl rows, queue jobs, page accounting -- CAP-3
- [x] `kb/build/guides.py` -- source table for P2–P7 (doc_id, folder, files, part number, release) -- AD-4
- [x] `kb/build/__init__.py` -- `build_guides`: load documents, section_rows (section_no in section_id order), hdl_examples, FTS rebuild, checks (incl. non-NULL area, every page accounted), size, rename; write `knowledge/public/work/ai-queue.jsonl` sorted -- AD-2, AD-8
- [x] `kb/build/report.py` -- report holds one entry per database; a build of one keeps the other's entry from the existing JSON; per-PDF page table (in sections, blank, queued, total) and queue size -- CAP-7
- [x] `kb/cli.py` -- `kb build --source P1|guides|all` (default `all`), summary lines per source -- single entry point
- [x] `tests/test_guides.py` -- real-DB tests for the matrix rows, plus fixture builds in a temp raw dir holding only P7 (146 pages, smallest) for build-twice, a broken PDF (old DB kept) and the size limit -- INV-3c

**Acceptance Criteria:**
- CAP-3: WHEN Kamal runs `kb sql "select section_id, heading_path, page_from from pub_guides.sections s join pub_guides.sections_fts f on f.rowid = s.section_no where sections_fts match '\"source key\"' and s.doc_id='p2-fahdl' order by s.section_id"`, the output shall list P2 sections whose text contains "source key".
- CAP-7: WHEN the guides build finishes, the build report shall account for every physical page of each of the 13 PDFs.
- CAP-1: WHEN `kb show <guide section_id>` runs, it shall print document title, part number, release and pages.
- OKR-2: WHEN the guides build runs twice, the same `kb sql` query and `ai-queue.jsonl` shall be identical.

## Implementation Notes

- **FTS column names.** The CAP-3 query selects an unqualified `heading_path`; with `sections_fts(title, heading_path, text)` SQLite rejects it as ambiguous. `sections_fts` now indexes a view `sections_fts_content` with columns `fts_title, fts_heading_path, fts_text` (same text, no second copy), so section column names stay unambiguous in a join. P1 rebuilt with it.
- **Areas config** is read by `load_areas()` in `kb/build/__init__.py` and passed to the P1 loader (`owner_areas`) and to the guides build; an owner missing from the map, or a chapter rule naming no chapter, fails the build.
- **Report** JSON is `{"zone", "databases": [entry, …]}`; the P1 entry keeps its old fields. `kb.build.report.entry_for()` picks an entry; `tests/test_p1.py` reads its entry through it, and its two `kb sql` footer checks now expect every attached zone (`zone_label()`), since `pub_guides` is attached once it exists.
- **CLI**: `--raw-dir` is the P1 folder with `--source P1`, the public raw root with `guides`/`all`. Hidden test options `--work-dir` (queue folder) and `--doc` (limit to doc ids).
- **Queue** jobs: `{source, doc_id, file, page, kind, section_id, why}`, sorted by doc_id, page, kind, section_id; written (temp → rename) only when the build passes. Kinds now: `section-split` (e59061, 264 pages; P6 chapters that do not match toc.htm) and `section-start` (9 bookmarks whose heading is not on their page: 6 "HRMS Glossary" printed as "Glossary", 2 bookmark pages one off, 1 P3 heading wrapped over more than the matcher joins). An untitled bookmark with no text of its own (e59059 p. 729) gets no section; a titled empty one keeps its title as text. A `section-split` job names the section holding the page top. A P6 chapter with no page labelled `N-1`, or a toc.htm chapter missing from the printed Contents, fails the build.
- **Page accounting** per PDF: queued > blank > in sections, summed against `pdfinfo`. Part numbers in `guides.py` are checked against the PDF's first six pages.
- **HDL lines** are read only from the Fusion guides (the EBS books print SQL*Plus `SET` lines). Pieces are joined with nothing after a `|`, else one space; across a page break only a piece holding a `|` is joined. Oracle's own examples are not always consistent (92 of 2,767 P3 data lines have a different pipe count from their METADATA line).
- **P6**: Preface and Glossary are added as chapter-level sections beside the Contents chapters (both are outside the printed Contents); toc.htm chapter titles wrap inside the anchor text and are whitespace-collapsed before comparison.

## Plan Change Log

## Review Triage Log

Review pass 1 (lens: quick). Verdicts: high 0, medium 2, low 8, false 0, maybe-false 0.

| # | Finding | Verdict | Route | Evidence |
|---|---------|---------|-------|----------|
| 1 | Heading not found on the same page as the previous cut takes `pos = prev`, emptying the previous section | low | rejected | Real in code, not reached: all 10 `section-start` jobs start on a page with no earlier cut (checked each against section_rows). Sources are pinned files; a correct fix needs a new rule for where such a section starts (the matrix's "page top" would duplicate text), not a direct correction. Re-check if a guide is re-downloaded. |
| 2 | Empty section stores `bm.title or root_title`; `p5-e59059#untitled` holds the book title, not on page 729 | medium | patch | Confirmed in DB. The other 123 title-only sections are headings found on their page (parent followed by its first child), so their text is page text. Fix: untitled empty bookmark gets no section; book title never stored. |
| 3 | HDL data line wrapped at a space in its last field loses the tail | medium | patch | Confirmed: `p3-fahbo#example-of-creating-earnings-element-for-payroll` pos 15 ends "Prorate this earning"; the join rule requires a `\|` in the piece. Design Notes rule (pipe count below METADATA) would join it. |
| 4 | `obj` read from the first physical piece, before rejoin | low | rejected | No line in the data wraps inside the discriminator; the one empty object is Oracle's own `METADATA\|\|…`. Fix restructures the join loop. |
| 5 | P6 mismatch with no `N-1` page, or toc.htm chapters missing from Contents, only noted | low | patch | Confirmed in `p6_outline`/`process_pdf`; matrix says mismatches are queued. Direct fix: fail loudly. Today all 22 chapters match. |
| 6 | FTS columns renamed (`fts_*`), changing P1 beyond `area` | low | rejected | Real deviation from the frozen "only P1 change is `area`", forced by the frozen CAP-3 AC query (unqualified `heading_path` is ambiguous with the old names). No code reads FTS column names yet (`kb search` is 1.3). Raised with Kamal at presentation. |
| 7 | Fixture build-twice compares empty `ai-queue.jsonl` files | low | rejected | True for the P7 fixture; the full build was run twice in verification and the 274-job queue was byte-identical (`cmp`). Same call as 1.1 finding 3. |
| 8 | `_build_p1` lets `load_areas` `ValueError` escape as a traceback | low | patch | Confirmed: only `_build_guides` catches it. Direct fix. |
| 9 | `_queue_section` returns a section starting lower on the page | low | patch | Confirmed by reading: last `page_from <= page` wins. Direct fix. |
| 10 | Unparsable `build-report.json` silently drops the other database's entry | low | rejected | Needs a corrupted report file; the next build of that database restores its entry. Fix adds a branch. |

## Design Notes

- **Cut rule.** For each bookmark in outline order: on its start page, search lines after the previous cut on that page for a line equal to the title (or a prefix of a wrapped title, optional leading chapter number), whitespace collapsed and ’→'. Text runs to the next bookmark's cut. Root (book title) holds front matter.
- **Text kept**: layout text, leading spaces stripped, runs of 3+ spaces → 2 (keeps table columns visible, ~12 MB). Running headers and footers dropped by per-family patterns.
- **Anchor**: slug of title (lower, `[a-z0-9]+` joined by `-`), `-2`… in document order (AD-4).
- **HDL lines**: rejoin a line that does not start with a keyword to the previous one while its pipe count is below the current METADATA's for that object.
- **Verify wording.** The ticket's check names `kb search`, which is story 1.3; this story proves the same thing through `kb sql` over `sections_fts`.
- Report JSON gains a `databases` list; P1's fields stay as they are inside its entry.

## Verification

**Commands:**
- `python3 -m kb build --source guides` -- expected: exit 0, DB ≤ 45 MB, report accounts for every page of 13 PDFs
- the CAP-3 `kb sql` query above -- expected: cited P2 sections
- `python3 -m kb show p2-fahdl#source-keys` -- expected: title, part number G34704-05, pages
- `python3 -m kb build --source P1` then `python3 -m unittest tests.test_guides tests.test_p1 -v` -- expected: pass, no NULL area in P1 tables
- build twice, diff the CAP-3 query output and `ai-queue.jsonl` -- expected: no diff
