---
title: "PRD — Knowledge bank (EBS2HCM phase 1)"
template: prd
status: final
created: "2026-12-13"
updated: "2026-12-13"
companions:
  - sources.md
sources:
  - conversation with Kamal, 2026-12-13
  - /home/kamal/office-work/POC-Inf2PySpark/Documents/planning-artifacts/hcm-carve-out/prd.md (input only, not decided)
  - /home/kamal/office-work/POC-Inf2PySpark/Documents/planning-artifacts/hcm-carve-out/architecture.md (input only)
  - /home/kamal/office-work/POC-Inf2PySpark/Documents/planning-artifacts/hcm-carve-out/migration-plan.md (input only)
  - /home/kamal/office-work/POC-Inf2PySpark/docs/reference/r12-to-fusion-mapping-agent.md, section 3 (input only)
---

# PRD — Knowledge bank (EBS2HCM phase 1)

## Table of Contents

- [The key goal](#the-key-goal): know how EBS is translated to HCM, so HCM data can be converted back to EBS form
- [Problem and users](#problem-and-users): why the bank, who uses it
- [OKRs](#okrs): what phase 1 must prove
- [Scope and non-goals](#scope-and-non-goals)
- [Invariants](#invariants): rules every epic keeps
- [Shared nouns and seams](#shared-nouns-and-seams)
- [Journeys](#journeys)
- [Capabilities Matrix](#capabilities-matrix)
- [Epic map](#epic-map)
- [Deferred decisions and risks](#deferred-decisions-and-risks): open questions

## The key goal

**Know how each EBS column is translated to HCM, so that the data HCM gives back can be converted to EBS form** (Kamal, 2026-12-13).

After the switch, HCM provides the data through HCM Extracts. We convert that extract back into the EBS shape, so whatever reads R12 HR columns today keeps working. At the end of the project, the rebuilt EBS tables are compared with the original EBS tables. They must be the same, apart from a listed set of differences, each one explained by a rule.

```
EBS table ──migrate (HDL)──▶ Fusion ──HCM Extract──▶ convert back ──▶ rebuilt EBS table
    └──────────────────────────── compare at the cutover date ◀───────────────────┘
```

**The outcome of the whole project** (Kamal, 2026-12-13): **PySpark code that reads the HCM extract and populates the EBS-shaped tables** the migrated Informatica and ODI jobs read. The EBS-shaped tables live in Azure, next to the migrated jobs; EBS itself is retired after the switch (Kamal, 2026-12-13). So the end comparison uses an EBS snapshot taken at the cutover date, before EBS is retired. The phases build up to it:

| Phase | Delivers |
|---|---|
| 1 (this PRD) | the knowledge bank: every line of a translation card findable and citable |
| 2 | the translation cards for every column on the list, reviewed by people; written in a fixed, machine-readable form so phase 3 can generate code from them |
| 3 | the extract design and the PySpark conversion: read the extract, apply each card's rules, populate the EBS-shaped tables |
| end test | the populated tables equal the original EBS tables at the cutover date, apart from the explained differences |

**The translation card.** For each R12 column on the list (I14), the work ends in one card. Phase 1 makes every line of it findable and citable; phase 2 fills the cards. Illustrative example, not checked:

```
EBS column      PER_ALL_PEOPLE_F.ATTRIBUTE5 = "Badge number"           [I2]
Fusion holds it PER_PEOPLE_EXTRA_INFO_F.PEI_INFORMATION1               [P1, I4, I5]
                loaded through HDL Worker › …                          [P3, I9, I12]
Extract reads   DBI … › user entity … › route SQL                      [I8, P7, I11]
Back to EBS     key:   Fusion ID → EBS ID through the key map          [I12]
                dates: Fusion date-effective rows → EBS _F rows        [P2, P1]
                codes: Fusion code → EBS code (may be many → one)      [I6, I3, P6]
                shape: work relationship + assignment → EBS assignment [P4, P6]
Round trip      identical | identical after a rule | not reversible: reason
Evidence        ours (I9) > Oracle's stated (P6, P3) > inferred from facts
Disagreements   reported, never resolved silently (INV-6)
Gaps            listed, with where the agent looked
```

| Card line | Question | Sources |
|---|---|---|
| EBS column | what does it really hold? | I1, I2, I3, I13; then P5 |
| Fusion holds it | where does it go: HDL attribute and table column? | P3, P1; I4, I5 |
| Extract reads | which database item reads it, in which extract block? | I8, P7, I11 |
| Back to EBS | how does the value change on the way back? | P2, I12 (keys, dates); I6 with I3 (codes); P4, P6 (shape) |
| Round trip | will the comparison show it identical? | the rules above |
| Evidence | who said so? | I9 > P6, P3 > facts |

**The end test** (beyond phase 1). The original EBS tables and the tables rebuilt from the HCM extract, compared at the same cutover date, are the same except for differences each explained by its card: internal IDs (converted back through the key map; compared on EBS IDs or business keys), audit columns (excluded), date splits (compared as the state on each date, not row by row), codes that are not reversible, intended cleansing (I9), length and format limits, records created in Fusion after cutover (outside the comparison, counted), and columns not migrated. Any difference without a rule is a finding.

**Expected risks.** A Fusion column with no database item cannot be read by an extract (I8 shows which, early). Codes merged many to one cannot be reversed. One EBS assignment becomes work relationship plus assignment in Fusion and must be merged back by a fixed rule.

## Problem and users

This PRD is for Kamal, who owns and builds EBS2HCM, and for the architect and coding agents who work next. It builds on a conversation on 2026-12-13. The planning documents of POC-Inf2PySpark (listed in `sources`) are background only: nothing in them is decided here.

**The problem.** EBS2HCM will help an organisation switch from Oracle E-Business Suite R12 HR to Oracle Fusion Cloud HCM. Later, an AI agent will work column by column: for each EBS column, how it is translated to Fusion and how the extract data is converted back (see [The key goal](#the-key-goal)). Oracle publishes no column-level mapping. The answer is spread over thousands of Oracle pages (the Fusion data model, guides, the EBS documentation, the old coexistence mapping) and over what the organisation itself knows. An agent that reads these freely gives answers that nobody can check, and it may guess.

**What this is.** Phase 1 builds only the **knowledge bank** the agent reads: every source collected as a file, made queryable in a deterministic way, with every answer citing its document and section. An AI on top decides which documents to read and what to ask. The bank itself never decides.

**What goes in.** Every source, where it comes from, why it matters and how it is processed: [sources.md](sources.md).

**Who it serves.**
- **The Operator** (today Kamal): collects and refreshes sources and runs the builds.
- **The mapping agent** (later phases): plans and runs queries against the bank, one column at a time, and fills the translation cards.
- **The Informatica and ODI jobs that read R12 HR columns today** (Kamal, 2026-12-13). They must keep working after the switch. They are themselves being migrated to Azure and PySpark (the POC-Inf2PySpark work), so the columns they read are the list to map (I14), and the conversion back to EBS form feeds the migrated PySpark jobs.
- **The HCM team and reviewers**: check a cited answer against its source.

**Roles (Kamal, 2026-12-13).** The **migration team** decides the migration: how EBS data is loaded into Fusion. **Kamal's team** does not decide it; it uses Fusion and converts the extract back to EBS form. So the tool reads what the migration actually did (I9 mapping workbook, I12 loading conventions and key map, I5 flexfields) and never assumes it. The migration is not done yet; its documents keep changing while our work progresses.

## OKRs

**Objective 1 — Facts come out of the bank deterministically.** The same question always gives the same answer, with a citation to the document and section.

**Objective 2 — An agent can plan how to find information across all documents.** Given an EBS column, the agent chooses where to look, runs the queries, and every fact it reports resolves to the bank.

Judged by: Kamal, checking the results together with the team that built it.

| ID | Measure | Today | Passable | Good | Excellent | How measured, when | Epics |
|---|---|---|---|---|---|---|---|
| **OKR-1 — Exact lookup** | Share of a fixed test set of Fusion columns for which a lookup returns the right table, column, type and description, with a citation | none | 95% of 50 | 100% of 50 | 100% of 200, across two releases | test script over the test set, at the end of E01 | E01 |
| **OKR-2 — Same answer every time** | Queries in a fixed set that give byte-identical results across 3 reruns and a full rebuild | none | 100% of 30 | 100% of 30 | 100% of 100 | rerun script, at the end of each epic | E01, E03 |
| **OKR-3 — Coverage** | Share of downloaded documents that are processed and queryable; the rest are listed with a reason | 0% | 90% | 98% | 100% | build report, after each build | E01, E03 |
| **OKR-4 — Agent plans and finds** | Of a test set of EBS columns taken from the list (I14), across domains, the share for which the agent writes a plan, runs it, and for every line of the translation card either finds the facts (each citation resolving to the bank and labelled by zone, INV-6) or says "not found" and where it looked; run with a 128K-context model (INV-8) | none | 8 of 10 | 10 of 10 | 10 of 10, each using both public and internal sources where they hold something | citation check plus Kamal's review of each plan, at the end of E02 | E02 |

**Counter-metrics.**
- For OKR-4: count the columns where the agent says "not found". Each one must list where it looked. A plan that finds nothing but looked everywhere is a correct result, not a failure.
- Noise, for OKR-4: per test column, count the sections the agent opened but did not cite. A high count means noise gets through; tune the area tags and defaults until it drops.
- For OKR-3: a document counted as "queryable" must give at least one section with text. An empty file doesn't count.

## Scope and non-goals

- **In now:** (Kamal, 2026-12-13)
  - seven public sources fetched by us, pinned to the latest release (Fusion 26D; Tables and Views for HCM document G34735-06), listed in [sources.md](sources.md): the six core sources plus HCM Extracts (P7), the way back out. Other downloaded books are parked: kept locally, not committed, not built (Kamal, 2026-12-13);
  - all HR domains: the list of columns to map spans domains, so nothing is trimmed by domain (Kamal, 2026-12-13);
  - test internal data, clearly marked as test, including a test stand-in for the database item dictionary (I8), which the way back depends on;
  - processing into a queryable form; a catalogue for each zone; a deterministic query mechanism; the agent's query guide.
- **Later:** filling the translation cards (phase 2); the extract design and the PySpark code that reads the extract and populates the EBS-shaped tables (phase 3); the end comparison at the cutover date; real company data; a re-check after each Fusion release.
- **Never:** connecting to a live R12 or Fusion system; an agent reading HR data. The end comparison runs where the data lives, by code or people; the agent designs it and sees only summaries (INV-9).

## Invariants

- **INV-1 — Everything is held locally:** The knowledge bank shall hold a local copy of every source it uses.
- **INV-2a — Fixed export formats:** Each internal input shall have a fixed export format and a test file in that format.
- **INV-2b — Real data needs no code change:** IF a real export replaces its test file, THEN the build shall process it without a code change.
- **INV-3a — One SQLite database per zone:** The build shall compile each zone into its own SQLite database, with prose in full-text sections (FTS5).
- **INV-3b — Rows carry their source:** Each row and section shall carry its source document and section.
- **INV-3c — Same query, same rows:** The same query on the same database shall return the same rows in the same order.
- **INV-4a — Everything in git:** The repository shall hold public raw files, public databases, internal test data and the internal test database.
- **INV-4b — No real company data here:** IF real internal data arrives, THEN it shall stay in the organisation's own environment.
- **INV-5 — Fits GitHub:** IF a committed file would exceed 50 MB, THEN the build shall split it.
- **INV-6a — Facts labelled by zone:** The agent shall label each fact with the zone it came from.
- **INV-6b — Who wins:** The agent shall take internal sources for what was done and public sources for meaning and what Oracle allows.
- **INV-6c — Disagreements reported:** IF internal and public sources disagree, THEN the agent shall report the disagreement as a finding.
- **INV-6d — Public only, said so:** IF internal sources hold nothing, THEN the agent shall label the public answer "no internal confirmation".
- **INV-6e — Zones never merged:** The build shall keep the two zone databases separate.
- **INV-7a — Our versions first:** The agent guide shall open with an "Our implementation" block.
- **INV-7b — Release differences said:** IF our release differs from a source's release, THEN the agent shall say so in its answer.
- **INV-8a — Plain interface:** The agent shall use the bank only through the `kb` command and the markdown guide.
- **INV-8b — Bounded output:** Each `kb` command shall limit the size of its output.
- **INV-8c — Checkable citations:** Each citation shall be checkable by code.
- **INV-8d — Fits 128K:** The bank shall work for an agent with a 128K context, whichever model runs it.
- **INV-9a — Metadata only:** The bank shall hold only metadata, never employee rows.
- **INV-9b — Data stays where it lives:** IF a comparison needs real data, THEN it shall run where the data lives.
- **INV-9c — Summaries only:** The agent shall see only summaries of such comparisons.

**Notes on the invariants.**

| Rule | Note |
|---|---|
| 1 | A link to an online source alone is not a source. |
| 4 | Phase 1 runs on test data only. The project will later move into the organisation's own environment, where real data arrives (Kamal, 2026-12-13). |
| 5 | GitHub warns over 50 MB and rejects over 100 MB. Split, for example, one public database per source group. |
| 6 | Combining zones happens only in the agent's answer. |
| 7 | The block holds our Fusion release, EBS version, HR applications, legislations and HDL owner. It replaces the former input I7. |
| 8 | For example: 10 hits per search, one section per call, "more" paging. |
| 9 | Metadata means definitions of tables, columns, flexfields, lookups, keys and extracts. |

**The zones (Kamal, 2026-12-13).** *Public* is anything that can be downloaded online, including content behind our own Oracle account (My Oracle Support, eTRM) and public repositories. *Internal* is only information about the organisation's actual implementation.

## Shared nouns and seams

| Noun | What it is | States | Record held in |
|---|---|---|---|
| **Source** | one input, public (P1–P7) or internal (I1–I14), with its `SOURCE.md` | downloaded · parked · blocked · built | `knowledge/<zone>/raw/<source>/`, listed in [sources.md](sources.md) |
| **Section** | a cited piece of a document: `doc_id#anchor`, heading path, pages, text | built · failed (in build report) | zone database, `sections` |
| **Fact row** | one structured fact (a column, key, flexfield segment, lookup, DBI, stated mapping) with its section and method | parsed · ai-parsed · unresolved (report only) | zone database, fact tables |
| **Link** | a node-to-node edge (`has_column`, `foreign_key`, `mentions_fk`, `reads_from`, …) with quote and method | as fact row | zone database, `nodes` / `edges` |
| **Build report** | what each build did: counts, skipped and failed pieces with reasons, differences between internal and its public twin | one per build | beside each zone database |
| **Source card** | what the agent is told about a source: what it answers, tables, example queries, twin, trust, what it does not hold | generated from sources.md | agent guide |
| **Translation card** | the per-column answer (see [The key goal](#the-key-goal)) | not started · filled · reviewed (phase 2) | phase 2 output |
| **Zone** | public or internal (INV-6) | — | one database per zone |
| **Twin** | the internal source that records what we did with something a public source describes | — | sources.md |
| **Area** | HR domain of a table, section or column (core HR, payroll, benefits, …), assigned by code | — | every section and fact row |
| **Method** | how a row was made: `parsed` (code) or `ai-parsed` (AI, checked by code) | — | every fact row and link |
| **Round trip / cutover date** | EBS → Fusion (HDL) → HCM Extract → back to EBS form → compared, all at one cutover date | — | phase 3 |

**Seams.**

| Outside party or system | What crosses | Owner of the other side |
|---|---|---|
| docs.oracle.com | public documents, downloaded once and pinned | Oracle |
| R12 DBA | query results Q1–Q3, Q13 as CSV | the organisation's R12 team |
| Fusion technical team | BI Publisher results Q4–Q6, Q8, Q11, Q12 as CSV; extract XML | the organisation's HCM team |
| Conversion team | migration mapping workbook (I9), loading conventions (I12) | conversion team or partner |
| POC-Inf2PySpark | the R12 columns the Informatica and ODI jobs read (I14) | Kamal |
| The agent runtime | `kb` commands and the markdown guide only (INV-8) | whoever runs the agent, any model |
| Phases 2 and 3 | the bank, read-only; translation cards come back as phase 2 output | Kamal |

## Journeys

- **UJ-1 — Kamal builds the public bank.** Downloads a source (E01) → runs the build → reads the build report: counts, skipped pieces, failures → sends pieces code could not read to AI extraction (E01) → rebuilds → commits the databases.
- **UJ-2 — Kamal drops in an internal export.** Replaces a file in `knowledge/internal/raw/<input>/` (test data now) → the build checks it against its fixed format, rejecting with a reason if it does not fit → rebuilds the internal database → the report lists matches, "only in ours" and "only in Oracle's" against the public twin (E03).
- **UJ-3 — The agent fills a translation card.** Reads the guide's "Our implementation" block and source cards → for one column from I14, starts one subagent per card line → each runs bounded `kb` queries, facts first, in the column's area → returns cited findings → the agent assembles the card, labels each fact by zone, reports disagreements and "not found" with where it looked → code checks every citation (E02, using E01 and E03).
- **UJ-4 — A reviewer checks a citation.** Takes a section id from a card → `kb show` returns the section and its source document, part number and page → the quote is there (E01).

## Capabilities Matrix

| ID | Capability | Owning Epics | OKRs Moved |
|---|---|---|---|
| **CAP-1 — Local, pinned sources** | every source held locally with its provenance (`SOURCE.md`, part number, date, checksum) | E01, E03 | OKR-3 |
| **CAP-2 — Exact facts** | Fusion tables, columns, keys and links queryable by SQL, with citation | E01 | OKR-1, OKR-2 |
| **CAP-3 — Cited prose search** | every guide split into cited sections with full-text search and area tags | E01 | OKR-2, OKR-3 |
| **CAP-4 — Checked table extraction** | PDF tables and statements code cannot read, extracted once by AI and verified by code | E01 | OKR-1, OKR-3 |
| **CAP-5 — Internal intake** | fixed export formats, test stand-ins, format checks, comparison with the public twin | E03 | OKR-2, OKR-3, OKR-4 |
| **CAP-6 — Agent guidance** | "Our implementation" block, source cards, search and translation recipes, bounded `kb` commands, citation check | E02 | OKR-4 |
| **CAP-7 — Build report** | every build says what it did, skipped and failed, and why | E01, then every epic | OKR-3 |

## Epic map

Three epics (Kamal, 2026-12-13). The first release is E01 plus E02: all public sources processed, and an agent that searches them efficiently and answers questions, citing its sources. E03 follows.

### E01: Public processing
CAP-1, CAP-2, CAP-3, CAP-4, CAP-7. All public sources P1–P7 processed in full, no sample: P1 into table, column, key and link rows (audit tables skipped); every guide into cited sections with full-text search and area tags; P3 attribute tables and P6 mapping tables extracted by AI where code cannot read them, every row checked by code; the build report. Done when every source is queryable with citations and the build report accounts for every page. Moves OKR-1, OKR-2, OKR-3. Needs nothing; may run past today (Kamal).

### E02: Query and agent
CAP-6. The `kb` command (`search`, `show`, `sql`, `path`) with size limits; source cards generated from sources.md; the agent guide and its recipes; the citation check. An agent that answers questions from the public sources and cites document and section for every fact. Done when the agent answers a set of real questions, each fact's citation resolving to the bank. Moves OKR-4 (public part). Needs E01's databases; the `kb` command can start as soon as E01 writes its first database.

### E03: Internal intake
CAP-1, CAP-5. I1–I14 with fixed formats and test stand-ins (including I8 database items, I13 customisations, I14 columns to map), format checks, rebuild from scratch, comparison with public twins. Done when a test export dropped in shows matches and differences against P1. Moves OKR-2, OKR-3, OKR-4. Needs E01's schema.

Saved for this epic:
- Migration documents (I9, I12, I5, I10) are live inputs, replaced as the migration team updates them. The build report compares each internal file with the previous build (rows added, changed, removed); only the previous build is kept, not full history.
- Every internal citation carries the checksum of its source file. After a rebuild, any card whose cited rows changed is flagged "stale: re-check".

**First epic: E01**, then E02 in parallel once E01's first database exists.

## Deferred decisions and risks

| ID | Decision or question | Settled by | Needed by |
|---|---|---|---|
| **OQ-1 — Common Features book** | add Oracle's *Tables and Views for Common Features* as a public source, to check the `FND_DF_*` tables behind Q5? | Kamal | E03 |
| **OQ-2 — Unchecked queries** | Q4, Q5 and Q13 are not checked against any source | first real run, by the Fusion team and R12 DBA | before real data |
| **OQ-3 — Audit tables without a twin** | 6 of the 345 audit tables have no base table | E01, by hand | E01 |
| **OQ-4 — Test and real data together?** | one data set at a time in the internal database (real replaces test), or both side by side, flagged | architecture (Winston) | E03 |
| **OQ-5 — Citation detail** | section granularity (every heading or top levels) and page numbers in citations | architecture | E01 |
| **OQ-7 — Card format** | the machine-readable form of the translation card (e.g. YAML or JSON), so phase 3 can generate PySpark | E02, confirmed in phase 2 | E02 |
| **OQ-8 — Area table** | the fixed EBS application → Fusion area table, checked against P1 table owners | E02 | E02 |

**Risks to the whole.**
- A Fusion column with no database item cannot be read by an extract. I8 (Q8) shows which; its test stand-in is built in E03 so the check exists before real data.
- P6 (coexistence) is from 2013 and the detailed My Oracle Support notes are blocked; the agent treats P6 as Oracle's mapping at the time and checks names against P1 and P3.
- The repository holds Oracle's copyrighted documentation: the GitHub repository is kept private.
- AI extraction uses Kamal's plan quota; it runs in chunks, with progress reported.

**Sources we cannot reach (2026-12-13).** Kamal's personal Oracle account has no My Oracle Support identifier, so these are blocked. (eTRM is not needed: I1's queries read the same R12 dictionary, keys and views included.)

| Source | What it would give | Stand-in until then |
|---|---|---|
| My Oracle Support notes 1460868.1, 1460869.1 (HCM coexistence) | Oracle's detailed EBS-to-Fusion coexistence mapping | the Fusion 11.1 coexistence guide (E20378), already held |
| Fusion database item (DBI) lists | which DBIs HCM Extracts can read | I8, the export from our Fusion system (Q8); a test stand-in is built now because the way back depends on it |

**For the architecture (agreed with Kamal, 2026-12-13).** Winston carries these into the architecture; they are built in the epics.

- **Tables and Views (P1) is parsed by code, without AI.** All 5,719 pages share one layout: `<h2>` sections (Details, Columns, Primary Key, Indexes, Foreign Keys, Query), each grid a `<table summary="…">`. The parser finds each grid by its `summary` label, reads cells by header name, and lists any page that does not fit in the build report. The 10 cover, chapter and introduction pages hold no facts.
- **Audit tables are skipped.** 345 pages are audit tables whose names end in `_` (e.g. `PER_ALL_PEOPLE_F_`, with columns `AUDIT_ACTION_TYPE_`, …). 339 of them copy a base table; nobody loads data into them. The raw pages stay; the build skips them and lists each in the build report as "audit table, skipped", with its base table. The 6 without a base twin are checked by hand during the build.
- **Two kinds of foreign key link.** Links from the Foreign Keys grid are `foreign_key`. Links found in comment text ("Foreign key to HR_ORGANIZATION_UNITS") are `mentions_fk`, because they come from prose.
- **What the public Fusion model database holds.** Only Oracle's published definition of the Fusion tables and views. What the organisation's own Fusion system has (its column list, custom objects, flexfields) is internal (sources I4–I6) and lives in the internal database.
- **What the agent must learn from the bank (Kamal, 2026-12-13): how data is translated from EBS to HCM**, not just which column matches which. So for each EBS column the bank must let the agent find: the HDL attribute it is loaded through (P3), the Fusion table column it ends up in (P1), and the translation rule in between (keys, date-effective splits, flexfields, code values: P2, P6, our lookups I3 and I6, and the internal migration mapping I9). The mapping itself is phase 2; phase 1 makes all four reachable and citable. **And the way back** (Kamal, 2026-12-13): the purpose is to convert the HCM extract back to EBS form, so the bank must equally let the agent find how an extract reads each Fusion column (I8, P7, I11) and how each value converts back (key map in reverse, codes Fusion → EBS, shape merges). See [The key goal](#the-key-goal).
- **AI extraction of PDF tables (Kamal, 2026-12-13).** Tables that `pdftotext` scrambles (P3 attribute tables, P6 mapping tables) are read once by Haiku subagents in Claude Code, on Kamal's own plan. Run in full, no sample (Kamal, 2026-12-13): Haiku first, and rows that fail the checks go to a larger model. Every row is checked by code against the page's exact text; rows that fail are redone or reported, never kept. Output is frozen, committed and labelled `method = ai-parsed` with the model named. P2 needs no AI: its bookmarks give the sections and `pdftotext` the exact text.
- **Accuracy first: code, then AI where code falls short (Kamal, 2026-12-13).** Every source is processed by code first. Wherever the build's checks show code did not get it right (a page that does not fit the parser, a table whose columns are scrambled, an example line that cannot be joined), those pieces go to AI extraction instead of being dropped or kept half-right. AI output is held to the same checks as code: every name and value must be found in the source's exact text, and every row is labelled with its method (`parsed` or `ai-parsed`). Accuracy decides; the cost of AI does not.
- **Noise control (Kamal, 2026-12-13).** The list of columns spans domains, so nothing is trimmed by domain. Noise is controlled per column instead: facts first, prose second; every row and section carries an area tag assigned by code (P1 from table owner and prefix, PDFs from a fixed book/chapter → area list); searches default to the column's area; results are small and cited; duplicates removed at build time; a trust order in the source cards; measured by the noise counter-metric under OKR-4.

Open questions are in the OQ table at the top of this section.
