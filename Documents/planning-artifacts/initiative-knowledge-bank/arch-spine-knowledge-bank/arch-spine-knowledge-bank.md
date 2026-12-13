---
title: "Architecture spine — Knowledge bank (EBS2HCM phase 1)"
template: arch-spine
status: final
created: "2026-12-13"
updated: "2026-12-13"
sources:
  - ../prd-knowledge-bank/prd-knowledge-bank.md (final)
  - ../prd-knowledge-bank/sources.md (final)
  - repository state 2026-12-13: knowledge/public/raw/ (P1–P7), knowledge/internal/raw/test-poc-inf2pyspark/, scripts/fetch-tables-and-views.sh; no build code yet
  - local tool check 2026-12-13: Python 3.12.3, SQLite 3.45.1 with FTS5, poppler 24.02.0, pandoc 3.1.3, uv 0.11.9
---

# Architecture spine — Knowledge bank (EBS2HCM phase 1)

## Table of Contents

- [Context and inherited invariants](#context-and-inherited-invariants): PRD, OKRs, invariants this spine must keep
- [Coupling radar](#coupling-radar): what the three epics share
- [Design paradigm and boundaries](#design-paradigm-and-boundaries): build pipeline, query layer, agent
- [AI and probabilistic boundaries](#ai-and-probabilistic-boundaries): where AI may act, and how code checks it
- [Invariants and decisions](#invariants-and-decisions): AD-1 … AD-14
- [Consistency conventions](#consistency-conventions): ids, names, files, ordering
- [Stack](#stack)
- [Structural seed and operations](#structural-seed-and-operations): folders, databases, entities
- [Contract index](#contract-index)
- [Capability map](#capability-map)
- [Explicitly deferred decisions](#explicitly-deferred-decisions)
- [Open questions](#open-questions)

## Context and inherited invariants

Builds under the [PRD](../prd-knowledge-bank/prd-knowledge-bank.md) and its source list [sources.md](../prd-knowledge-bank/sources.md). No parent enterprise architecture. Greenfield: no build code exists yet.

| Bound | Passable | Good |
|---|---|---|
| **OKR-1 — Exact lookup** | 95% of 50 | 100% of 50 |
| **OKR-2 — Same answer every time** | 100% of 30 queries | 100% of 30 |
| **OKR-3 — Coverage** | 90% of downloaded documents | 98% |
| **OKR-4 — Agent plans and finds** | 8 of 10 columns | 10 of 10 |

Invariants carried by handle: everything local (INV-1), fixed internal formats (INV-2a/b), SQLite per zone, rows carry source, same query same rows (INV-3a–c), everything in git and no real data here (INV-4a/b), under 50 MB (INV-5), zones labelled and never merged (INV-6a–e), our versions first (INV-7a/b), plain bounded interface with checkable citations within 128K (INV-8a–d), metadata only (INV-9a–c).

First release (today): E01 Public processing and E02 Query and agent. E03 Internal intake follows.

## Coupling radar

Cross-epic signals from the PRD's `Saved for this epic` notes and hand-off list:

| Signal | Shared by | Fixed in |
|---|---|---|
| One schema for every zone database | E01, E02, E03 | AD-3 |
| One id scheme for documents, sections, nodes | E01, E02, E03 | AD-4 |
| Build report format, and comparison with the previous build | E01, E03 | AD-11 |
| Citation format and its code check | E01, E02 | AD-6 |
| AI output frozen as files, loaded only after checks | E01 (and E03 for prose) | AD-8 |
| Area tags | E01 writes, E02 filters | AD-10 |
| Source checksums on internal citations, stale flags | E03 writes, E02 shows | AD-11 |

## Design paradigm and boundaries

**Paradigm: a batch compiler plus a read-only query tool.** The build reads `raw/` and writes SQLite databases. The `kb` command only reads them. The agent only calls `kb`. Nothing runs as a service.

```mermaid
flowchart LR
  raw["knowledge/&lt;zone&gt;/raw/<br/>files as received"] --> ex["extract<br/>(code: HTML grids, PDF bookmarks, CSV)"]
  ex -->|pieces code cannot read| q["ai-queue.jsonl"]
  q --> ai["AI extraction<br/>(Haiku subagents, outside the build)"]
  ai --> frozen["knowledge/public/extracted/<br/>frozen JSONL, committed"]
  ex --> load["load + check"]
  frozen --> load
  load --> db[("zone databases<br/>knowledge/&lt;zone&gt;/index/*.db")]
  load --> rep["build report"]
  db --> kb["kb CLI<br/>search · show · sql · path · cite-check"]
  kb --> agent["agent (any model)<br/>guide + source cards"]
```

| Module | Owns | Depends on |
|---|---|---|
| `kb/build/` | extractors per source kind, loader, checks, build report | `kb/schema.sql`, `raw/`, `extracted/` |
| `kb/query/` and the `kb` CLI | read-only access to all zone databases | the databases only |
| `knowledge/guide/` | agent guide, source cards (generated), recipes | sources.md, the databases (for counts and releases) |

Dependency direction: build → databases → query → agent. The query side never imports build code. The agent never reads raw files or databases directly (INV-8a).

## AI and probabilistic boundaries

- **Deterministic code owns** parsing, loading, ids, checks, the build report, every query, and the citation check. The build never calls a model.
- **AI acts in exactly two places:**
  1. **One-time extraction** of pieces code cannot read (P3 attribute tables, P6 mapping tables, glossary terms, explicit `TABLE.COLUMN` statements, and any page whose code checks fail). Run by Haiku subagents in Claude Code; rows that fail the checks go to a larger model; output frozen as files.
  2. **The agent at query time**, which decides what to search and how to answer. It has read-only access through `kb` only.
- **Grounding is structural.** An AI-extracted row is loaded only if every name and value in it is found in the exact text of the page it cites (AD-8). An agent answer's citations are verified by `kb cite-check` (AD-6). Neither depends on prompt wording.
- **No side effects.** `kb sql` opens databases read-only and refuses writes (AD-7). The agent has no tool that writes to the bank.
- **Model ids live in config**, not code: `kb/config/models.toml` names the tier used per extraction job and is recorded on every `ai-parsed` row. (Kamal, 2026-12-13: model tiers recorded as "haiku" / "larger" plus the exact model id reported by the subagent)
- **Spend guard.** Extraction runs in chunks from `ai-queue.jsonl`, each chunk resumable, with progress written after each chunk. No loop retries a failed row more than once per tier.
- **Eval gate.** OKR-1 test set (E01) and OKR-4 question set (E02) are scripts with fixed expected answers; a build that drops below Passable is not committed.

## Invariants and decisions

### AD-1 — Python standard library and poppler only [ADOPTED]
- **Binds:** all
- **Prevents:** dependency drift, setup steps on a new machine, heavy runtimes.
- **Rule:** Build and query code use Python 3.12 standard library only (`sqlite3`, `html.parser`, `xml.etree`, `json`, `tomllib`, `hashlib`, `subprocess`), and call `pdftotext`, `pdftohtml`, `pdfinfo` from poppler. No pip packages.

### AD-2 — Raw is read-only; databases are rebuilt from scratch
- **Binds:** all
- **Prevents:** half-updated databases; results that depend on build history.
- **Rule:** The build never edits `raw/`. Each build writes new database files to a temporary name and renames them into `index/` only after all checks pass. A failed build leaves the previous databases in place.

### AD-3 — One schema file, several databases
- **Binds:** all
- **Prevents:** two epics creating incompatible tables.
- **Rule:** `kb/schema.sql` defines every table; each database is created from it (unused tables stay empty). Shared tables: `documents`, `sections` (+ `sections_fts`), `nodes`, `edges`, `build_info`. Fact tables per source kind (`fusion_tables`, `fusion_columns`, `fusion_keys`, `fusion_indexes`, `fusion_view_sql`, `hdl_attributes`, `hdl_examples`, `stated_mappings`, `glossary`, and the internal tables of sources.md). Every fact row has `section_id`, `method`, and `zone`. Column lists are fixed in the schema file by E01's first story, not here.
- **Databases:** `knowledge/public/index/public-fusion-model.db` (P1), `knowledge/public/index/public-guides.db` (P2–P7), `knowledge/internal/index/internal.db`. (Kamal, 2026-12-13: two public databases; split further only if one passes 45 MB)

### AD-4 — Stable ids
- **Binds:** all
- **Prevents:** citations that break on rebuild; joins across databases on mismatched names.
- **Rule:** `doc_id` = source id plus book code, lower case (`p1-oedmh`, `p2-fahdl`, `p5-e59059`). `section_id` = `<doc_id>#<anchor>`: for P1 the page file stem (`p1-oedmh#perallpeoplef-10472`); for PDFs a slug of the bookmark title, with `-2`, `-3` … added in document order when repeated. Node ids are `<system>:<kind>:<NAME>` in upper case (`fusion:table:PER_ALL_PEOPLE_F`, `fusion:column:PER_ALL_PEOPLE_F.PERSON_ID`, `ebs:column:…`). Ids are derived only from source content, never from build order or time.

### AD-5 — Sections: every bookmark, with pages
- **Binds:** E01, E02
- **Prevents:** citations too coarse to check, or too fine to read.
- **Rule:** Each PDF bookmark at any level becomes one section running to the next bookmark at the same or higher level; parents hold only their own text before the first child. Each section stores `heading_path`, `page_from`, `page_to`. A PDF without bookmarks (P6) is split on its numbered headings, checked against its HTML table of contents; on mismatch its pages go to the AI queue. P1 has one section per page. (Kamal, 2026-12-13: settles PRD OQ-5 — every heading level, page numbers in citations)

### AD-6 — Citation format and check
- **Binds:** E01, E02, E03
- **Prevents:** answers that look cited but are not.
- **Rule:** A citation is `section_id` plus an optional exact quote. `kb show <section_id>` returns the section with its document title, part number, release and pages. `kb cite-check` takes citations and passes only those whose section exists and whose quote appears in the section text after whitespace normalisation.

### AD-7 — `kb` is bounded and read-only
- **Binds:** E02 (E01 starts `sql` and `show`)
- **Prevents:** flooding a 128K context; writes from the agent.
- **Rule:** Defaults: `search` ≤ 10 hits, snippet ≤ 300 characters, each hit with section_id, zone, area, heading path; `show` ≤ 8,000 characters per call with `--page N`; `sql` ≤ 200 rows, read-only (`mode=ro` URI plus an authorizer that denies writes), across all zone databases attached as `pub_model`, `pub_guides`, `int`; `path` ≤ 6 hops over `edges`. Output is plain text, one record per block, in a stable order. Every result names its zone. (Kamal, 2026-12-13: these limits; tune after the OKR-4 noise counter)

### AD-8 — AI extraction contract
- **Binds:** E01 (E03 for prose)
- **Prevents:** unchecked AI rows in the bank; AI calls hidden inside the build.
- **Rule:** The build writes `knowledge/public/work/ai-queue.jsonl` (one job per page or table: source, page, kind, why). Extraction subagents write `knowledge/public/extracted/<source>/<kind>.jsonl`, each row with `section_id`, `page`, the extracted fields, `model`, `extracted_on`. The next build checks each row (every name and value found in that page's `pdftotext` text) and loads only passing rows with `method = ai-parsed`; failing rows go to the build report and back to the queue for the larger model. Extracted files are committed and never regenerated unless their source changes.

### AD-9 — Determinism means same query results
- **Binds:** all
- **Prevents:** chasing byte-identical database files; flaky answers.
- **Rule:** Every `kb` query has a full `ORDER BY` ending in an id. Inputs are processed in sorted order. Rows carry no build timestamps (only `build_info` does). OKR-2 compares query outputs across reruns and rebuilds, not database bytes. FTS5 ranking uses `bm25` with ties broken by `section_id`. (Kamal, 2026-12-13: settles the determinism target as identical query results)

### AD-10 — Area tags assigned by code
- **Binds:** E01, E02
- **Prevents:** noise across HR domains; areas guessed by AI.
- **Rule:** `kb/config/areas.toml` maps P1 table owners and prefixes, and PDF book/chapter bookmarks, to areas (core-hr, payroll, benefits, absence, talent, recruiting, learning, compensation, other). Every section and fact row gets one area. `kb search` defaults to all areas; `--area` filters. The per-column default (EBS application → Fusion areas) is E02's recipe. (Kamal, 2026-12-13: area list)

### AD-11 — Build report and internal change tracking
- **Binds:** E01, E03
- **Prevents:** silent drops; stale cards.
- **Rule:** Each build writes `index/build-report.md` and `index/build-report.json` per zone: counts per source, every skipped or failed piece with its reason, the AI queue size. The internal build also compares with the previous internal database (kept as `internal.prev.db`, not committed) and lists rows added, changed, removed per input; every internal row carries the sha256 of its source file. (Kamal, 2026-12-13: previous database kept locally only)

### AD-12 — Zones never merged
- **Binds:** all
- **Prevents:** internal facts passing as Oracle's, or the reverse.
- **Rule:** Public and internal facts live in different database files; the build never copies rows between them. `kb` attaches them side by side and labels every row with its zone.

### AD-13 — Agent guide generated from sources.md
- **Binds:** E02
- **Prevents:** guide and source list drifting apart.
- **Rule:** `kb guide` writes `knowledge/guide/sources/<id>.md` (one source card each) from sources.md plus database counts, and `knowledge/guide/AGENT.md` opens with the "Our implementation" block (from `knowledge/guide/our-implementation.toml`) and the release of each public source. Hand-written parts (recipes, trust order) live in `knowledge/guide/recipes/`.

### AD-14 — Internal: one data set at a time
- **Binds:** E03
- **Prevents:** test rows mixed into real answers.
- **Rule:** The internal build reads `knowledge/internal/raw/<input>/`; test stand-ins live in `knowledge/internal/test/<input>/` and are copied in only by `kb build --zone internal --test`. `build_info` records which set was built, and `kb` shows it on every internal result. (Kamal, 2026-12-13: settles PRD OQ-4)

## Consistency conventions

| Concern | Convention |
|---|---|
| Source ids | `P1`…`P7`, `I1`…`I14`, as in sources.md |
| Raw folders | `knowledge/<zone>/raw/<source-folder>/` with `SOURCE.md` |
| Database names | `public-<group>.db`, `internal.db`, under `knowledge/<zone>/index/` |
| Oracle names | upper case as published (`PER_ALL_PEOPLE_F.PERSON_ID`) |
| `method` values | `parsed`, `ai-parsed` |
| `zone` values | `public`, `internal` |
| Text | UTF-8; whitespace collapsed for matching, kept for display |
| Dates | ISO 8601 (`2026-12-13`) |
| Config | TOML under `kb/config/` |
| Intermediate files | JSONL, sorted, one object per line |
| Errors | a build failure names source, file, page and reason; `kb` errors go to stderr with exit code ≠ 0 |
| Ordering | every query and every generated file in a stable, id-ordered sequence (AD-9) |

## Stack

Verified on this machine, 2026-12-13.

| Name | Version |
|---|---|
| Python (stdlib only) | 3.12.3 |
| SQLite (via Python `sqlite3`, FTS5 enabled) | 3.45.1 |
| poppler (`pdftotext`, `pdftohtml`, `pdfinfo`) | 24.02.0 |
| pandoc (internal prose, E03) | 3.1.3 |
| uv (runs scripts; no packages) | 0.11.9 |
| Claude Code subagents (AI extraction) | Haiku tier, larger tier for failed rows |

## Structural seed and operations

**Runs on** Kamal's Linux machine; later cloned elsewhere and imported into the organisation's environment. No servers, no cloud.

**Commands** (Kamal, 2026-12-13: names)
- `kb build [--zone public|internal] [--source P1]` — extract, check, load, report.
- `kb ai-queue` — show pending AI jobs; extraction subagents work from it.
- `kb search | show | sql | path | cite-check` — the query side.
- `kb guide` — regenerate source cards.
- `kb test` — OKR-1 and OKR-2 scripts, then OKR-4 questions.

**Operational envelope.**
- Build time: P1 (5,719 pages) and seven PDFs in minutes on this machine; AI extraction in chunks over sessions.
- Size: each committed database under 45 MB; the build fails if one is larger (INV-5).
- Backup: git.
- Spend: AI extraction runs on Kamal's Claude plan, chunked and resumable.
- Gates: a build that fails OKR-1 or OKR-2 Passable is not committed.

**Directory scaffold**
```
kb/                     # the package: python3 -m kb …
  schema.sql
  config/  areas.toml  models.toml
  build/   p1_tables_views.py  pdf_sections.py  checks.py  report.py  ai_load.py
  query/   search.py  show.py  sql.py  path.py  cite.py
  cli.py
knowledge/
  public/  raw/  parked/  extracted/  work/  index/
  internal/ raw/  test/  index/
  guide/   AGENT.md  our-implementation.toml  sources/  recipes/
tests/     okr1-lookups.tsv  okr2-queries.txt  okr4-questions.md
scripts/   fetch-tables-and-views.sh
```

**Core entities**
```mermaid
erDiagram
  DOCUMENT ||--o{ SECTION : contains
  SECTION ||--o{ FACT_ROW : "cited by"
  SECTION ||--o{ EDGE : "cited by"
  NODE ||--o{ EDGE : from
  NODE ||--o{ EDGE : to
  FACT_ROW }o--|| NODE : describes
```

## Contract index

| Contract | Status | Owning epic | Canonical path |
|---|---|---|---|
| Database schema | to write (E01 story 1) | E01 | `kb/schema.sql` |
| AI queue and extracted rows | to write | E01 | `kb/build/ai_load.py` (format), `knowledge/public/work/ai-queue.jsonl` |
| `kb` command interface and limits | to write | E02 | `kb/cli.py`, documented in `knowledge/guide/AGENT.md` |
| Build report | to write | E01 | `knowledge/<zone>/index/build-report.json` |
| Internal export formats | defined in sources.md; files to write | E03 | `knowledge/internal/formats/` |

## Capability map

| Epic / capability | Module | Governing decisions |
|---|---|---|
| E01 Public processing (CAP-1, 2, 3, 4, 7) | `kb/build/`, `kb/schema.sql`, `knowledge/public/` | AD-1–5, AD-8–11 |
| E02 Query and agent (CAP-6) | `kb/query/`, `kb/cli.py`, `knowledge/guide/` | AD-6, AD-7, AD-9, AD-12, AD-13 |
| E03 Internal intake (CAP-5) | `kb/build/` (internal loaders), `knowledge/internal/` | AD-2, AD-3, AD-11, AD-12, AD-14 |

## Explicitly deferred decisions

| Deferred | Owner | Revisit when |
|---|---|---|
| Exact columns of each table | E01 story 1 (schema), E03 for internal tables | when the schema file is written |
| Prompt and row format for each AI extraction kind | E01 | before the first extraction run |
| Area list per PDF chapter | E01 | when sections exist |
| Per-column default area table (EBS application → Fusion areas) | E02 | when the recipes are written |
| Translation card file format (YAML or JSON) | E02, confirmed in phase 2 | phase 2 start |
| Internal export file formats per input | E03 | E03 start |

## Open questions

- Are two public databases enough, or should P3's AI rows get their own? Answered by the first full build's sizes (E01).
