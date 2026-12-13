# Agent guide: EBS2HCM knowledge bank

## Our implementation

Our own system. Use these before any source's release.

| Item | Value | Confirmed |
|---|---|---|
| Fusion release | 26D | no |
| EBS version | 12.2 | no |
| Licensed EBS applications | PER PAY BEN OTA IRC SSP | no |
| Legislations | unknown | no |
| HDL SourceSystemOwner | unknown | no |

When you use a value marked `no`, say it is unconfirmed (e.g. "Fusion 26D (unconfirmed)"). Never present an unknown value as known.

## Releases of the public sources

Compare each source's release with ours. When they differ, say so in the answer's `release:` line (INV-7b).

- **P1 Tables and Views for HCM** (p1-oedmh G34735-06). Release FA Latest: Oracle's latest Fusion book, no release number printed; ours is Fusion 26D, unconfirmed: say it is not checked against our release.
- **P2 HCM Data Loader** (p2-fahdl G34704-05). Release FA Latest: Oracle's latest Fusion book, no release number printed; ours is Fusion 26D, unconfirmed: say it is not checked against our release.
- **P3 HCM Data Loading Business Objects** (p3-fahbo G34705-18). Release FA Latest: Oracle's latest Fusion book, no release number printed; ours is Fusion 26D, unconfirmed: say it is not checked against our release.
- **P4 Implementing Global Human Resources** (p4-faigh G34712-13). Release FA Latest: Oracle's latest Fusion book, no release number printed; ours is Fusion 26D, unconfirmed: say it is not checked against our release.
- **P5 EBS 12.2 HRMS core books** (p5-e59055 E59055-13, p5-e59056 E59056-13, p5-e59057 E59057-16, p5-e59058 E59058-08, p5-e59059 E59059-24, p5-e59060 E59060-18, p5-e59061 E59061-11, p5-e59062 E59062-19). Release 12.2: same as ours (EBS 12.2, unconfirmed).
- **P6 Fusion 11.1 Coexistence for HCM** (p6-e20378 E20378-05). Release 11.1.7: differs from ours (Fusion 26D, unconfirmed): say so in every answer that uses it.
- **P7 HCM Extracts** (p7-fahex G34706-06). Release FA Latest: Oracle's latest Fusion book, no release number printed; ours is Fusion 26D, unconfirmed: say it is not checked against our release.

## How to work

- Use the bank only through `kb` commands and these markdown files. `kb X` means `python3 -m kb X`, run from the repository root. Never open raw files or database files directly.
- Follow [recipes/search.md](recipes/search.md) for what to search and in what order. Use [recipes/fan-out.md](recipes/fan-out.md) when you can start helper agents, [recipes/single-agent.md](recipes/single-agent.md) when you cannot.
- What each source holds, with counts and example queries: one card per source in [sources/](sources/): [P1](sources/P1.md), [P2](sources/P2.md), [P3](sources/P3.md), [P4](sources/P4.md), [P5](sources/P5.md), [P6](sources/P6.md), [P7](sources/P7.md).
- Every fact you state cites a section (`section_id`) and an exact quote from it, and is labelled with its zone. Run `kb cite-check` on all citations, batched, before you answer.

## Zones

Every result names its zone: `public` (Oracle's published books, P1–P7) or `internal` (our own system). Label each fact `[public]` or `[internal]` (INV-6a). Internal tells what was done; public tells meaning and what Oracle allows.

No internal database exists yet, so every answer is public only: write `internal: no internal confirmation` in each answer (INV-6d).

## Commands and their limits

All commands are read-only. Exit codes: 0 ok, 1 not found or a failed check, 2 refused or invalid (message on stderr).

| Command | What it does | Limit |
|---|---|---|
| `kb search "words" [--doc D] [--area A] [--page N] [--fts]` | full-text search over all sections; every word is required, so use 2–3 words | 10 hits per page, snippet ≤ 300 characters |
| `kb show SECTION_ID [--page N]` | a section with document, part number, release, pages | 8,000 characters per part |
| `kb sql "SELECT …" [--blocks]` | one read-only SELECT over the attached databases | 200 rows, 1,000 characters a cell, 48,000 in all |
| `kb path A B` | shortest link path between two nodes, tables or TABLE.COLUMN | 6 hops |
| `kb cite-check --file F` (or `kb cite-check SECTION_ID "quote"`) | each citation: section exists and quote is in it (whitespace collapsed) | 50 citations per call |

`--doc` takes a doc_id (below); `--area` one of core-hr, payroll, benefits, absence, talent, recruiting, learning, compensation, other. A `--file` for cite-check holds one `section_id<TAB>quote` per line.

## Schema cheat-sheet

Databases: `pub_model` (P1), `pub_guides` (P2–P7). The databases share most table names (a table is empty where its source is not), and an unqualified name reads `pub_model` first: **always qualify** (`pub_model.fusion_columns`, `pub_guides.hdl_attributes`). End `ORDER BY` in an id. A wrong column name makes `kb sql` list the real ones. Query only these views and tables:

**documents** (doc_id, source_id, title, part_number, release, raw_path, zone): one row per document: source_id (P1…P7), title, part_number, release, raw_path, zone. P1 is in pub_model, P2–P7 in pub_guides.

    kb sql "SELECT doc_id, source_id, title, part_number, release FROM pub_guides.documents ORDER BY doc_id"

**sections** (section_no, section_id, doc_id, anchor, title, heading_path, page_from, page_to, source_file, text, method, zone, area): one row per cited section (P1: one per table page; PDFs: one per bookmark): section_id, doc_id, title, heading_path, page_from, page_to, text, method, zone, area. Read a section with `kb show`, not by selecting text.

    kb sql "SELECT section_id, title, page_from, page_to, area FROM pub_guides.sections WHERE doc_id = 'p3-fahbo' AND title LIKE 'Guidelines for Loading Worker%' ORDER BY section_id"

**sections_fts** (fts_title, fts_heading_path, fts_text): full-text index over sections (columns fts_title, fts_heading_path, fts_text); join sections_fts.rowid = sections.section_no in the same database. `kb search` does this for you.

    kb sql "SELECT s.section_id, s.title FROM pub_guides.sections_fts JOIN pub_guides.sections s ON s.section_no = sections_fts.rowid WHERE sections_fts MATCH 'source key' ORDER BY bm25(sections_fts), s.section_id LIMIT 10"

**nodes** (node_id, system, kind, name, section_id, method, zone): graph nodes `<system>:<kind>:<NAME>` (fusion:table:…, fusion:column:TABLE.COLUMN) with the section that defines them.

    kb sql "SELECT node_id, kind, section_id FROM pub_model.nodes WHERE node_id = 'fusion:table:PER_EMAIL_ADDRESSES' ORDER BY node_id"

**edges** (src, dst, kind, detail, section_id, method, zone): links between nodes: has_column, foreign_key (from the Foreign Keys grid), mentions_fk (a column comment says 'Foreign key to …'). `kb path` walks them.

    kb sql "SELECT src, dst, kind, section_id FROM pub_model.edges WHERE src = 'fusion:column:PER_ALL_ASSIGNMENTS_M.JOB_ID' ORDER BY dst, kind"

**fusion_tables** (table_name, object_type, schema_name, owner, tablespace, description, section_id, method, zone, area): every P1 table and view: object_type, owner, description, area.

    kb sql "SELECT table_name, object_type, owner, area, section_id FROM pub_model.fusion_tables WHERE table_name LIKE 'PER_EMAIL%' ORDER BY table_name"

**fusion_columns** (table_name, position, column_name, data_type, length, precision, not_null, comments, flexfield_mapping, status, section_id, method, zone, area): every P1 column: data_type, length, not_null, comments, flexfield_mapping, with the page's section_id. Read `comments`: it often names the table a column points to.

    kb sql "SELECT column_name, data_type, length, comments FROM pub_model.fusion_columns WHERE table_name = 'PER_EMAIL_ADDRESSES' ORDER BY position"

**fusion_keys** (table_name, key_type, position, key_name, column_list, child_table, parent_table, section_id, method, zone, area): P1 primary keys (key_type 'PK') and foreign keys ('FK': child_table, parent_table, column_list).

    kb sql "SELECT key_type, key_name, column_list, child_table, parent_table FROM pub_model.fusion_keys WHERE table_name = 'PER_GRADES_F' ORDER BY key_type, position"

**fusion_indexes** (table_name, position, index_name, uniqueness, tablespace, column_list, status, section_id, method, zone, area): P1 indexes: index_name, uniqueness, column_list. Unique indexes show the user keys.

    kb sql "SELECT index_name, uniqueness, column_list FROM pub_model.fusion_indexes WHERE table_name = 'PER_GRADES_F' ORDER BY position"

**fusion_view_sql** (view_name, sql_text, section_id, method, zone, area): the SQL text of each P1 view.

    kb sql "SELECT view_name, substr(sql_text, 1, 300) FROM pub_model.fusion_view_sql WHERE view_name = 'PER_PERSON_NAMES_F_V' ORDER BY view_name"

**hdl_examples** (section_id, position, object, line_kind, line_text, method, zone, area): HDL lines printed in P2/P3 (METADATA, MERGE, DELETE, SET, COMMENT); `object` is the file discriminator (NULL for SET and COMMENT).

    kb sql "SELECT section_id, position, line_text FROM pub_guides.hdl_examples WHERE object = 'PersonAddress' AND line_kind = 'METADATA' ORDER BY section_id, position"

**hdl_attributes** (section_id, page, position, object, attribute, alt_user_keys, description, value, extra, method, zone, area, model): P3 business-object attributes: object, attribute, alt_user_keys, description, value, page. `object` can be NULL (page names no discriminator): also search by section. Rows with `value` set and `description` NULL come from 'Example of …' tables: sample inputs, not definitions.

    kb sql "SELECT object, attribute, description, section_id, page FROM pub_guides.hdl_attributes WHERE attribute LIKE 'PostalCode%' ORDER BY section_id, page, method, position"

**stated_mappings** (section_id, page, position, kind, name, description, quote, extra, method, zone, area, model): mappings the guides state: P6 mapping tables (kind 'table') and sentences naming an explicit TABLE.COLUMN (kind 'statement', quote = the sentence).

    kb sql "SELECT kind, name, description, quote, section_id, page FROM pub_guides.stated_mappings ORDER BY section_id, page, method, kind, position"

**glossary** (section_id, page, position, term, definition, method, zone, area, model): glossary terms of the EBS HRMS books (P5) and P6, with page. A term may repeat (the same glossary is printed in several books).

    kb sql "SELECT term, definition, section_id, page FROM pub_guides.glossary WHERE term = 'Assignment' ORDER BY section_id, page, method, position"

## Answer format

One file per question. The five card lines are `## EBS meaning`, `## Fusion holds it`, `## HDL attribute`, `## Extract reads`, `## Back to EBS`; each holds at least one `- fact:` or `- not-found:` line.

```text
# Q02 PER_ALL_PEOPLE_F.EMAIL_ADDRESS
## Fusion holds it
- fact: Fusion keeps work email in PER_EMAIL_ADDRESSES.EMAIL_ADDRESS. [public]
  cite: p1-oedmh#peremailaddresses-10682 | "EMAIL_ADDRESS"
## Extract reads
- not-found: no database item list in the bank. looked: kb search "email" --doc p7-fahex; kb sql on pub_guides.hdl_attributes
internal: no internal confirmation
release: ours Fusion 26D (unconfirmed); P6 is 11.1.7 (older)
opened: p1-oedmh#peremailaddresses-10682, p3-fahbo#guidelines-for-deleting-worker-components
```

- `- fact:` ends with its zone, `[public]` or `[internal]`, and is followed by one or more `  cite: section_id | "exact quote"` lines. The quote is copied from the section text (`kb show`), short and exact.
- `- not-found:` says what is missing and ends with `looked:` and the commands you ran. A not-found with where you looked is a correct answer.
- `internal:` either cites internal facts or says `no internal confirmation`.
- `release:` names our release and each cited source's release where they differ.
- `opened:` lists every section you read with `kb show`, cited or not.
- Say what you inferred as inferred; never state a guess as a fact.

<!-- Generated by `kb guide` from sources.md, our-implementation.toml and the databases. Do not edit; edit the inputs or recipes/ and rerun. -->
