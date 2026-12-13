# HCM inputs for step 4: what to provide, and how

Step 4 maps each R12 column a group reads to its Fusion HCM table and column. It needs metadata about R12 and Fusion, and decisions from the HCM team. **No agent and no jar connects to R12, Fusion or the web**: every input is a file a person runs or writes.

**Everything people collect for step 4 goes under `knowledge/estates/hcm/`**: one set of files, used for every group of both tools (Informatica and ODI). Mary works each R12 column from whatever is here (decision D135); the more there is, the fewer columns she has to mark "unsure".

```
knowledge/estates/hcm/
  queries/               this folder: the SQL and templates
  r12/                   columns.csv (needed)  flexfields.csv  lookups.csv  lookup-values.csv
  fusion/                columns-export.csv (needed)  release.txt (needed)  flexfields.csv  lookup-values.csv
  fusion-pages/          offline copy of Tables and Views for HCM (optional; git-ignored)
  evidence/              anything the HCM team has, in any text form: no fixed layout
  ref/                   downloaded Oracle documents and documents.csv (git-ignored)
  history.csv            from what date Fusion holds the history of each date-effective table
```

**Needed:** `r12/columns.csv`, `fusion/columns-export.csv` and `fusion/release.txt`, all from the queries here. **Everything else helps and nothing else is required.** Sections 1 to 3 below still mark some files **Must**: read that as "ask for it", not "step 4 stops without it".

**`evidence/`** is where the most useful sources go: the conversion (data migration) mapping that says where each R12 field was loaded, the HCM team's own mapping notes, design documents, configuration workbooks. Any text form, no layout to follow. Mary searches it for each column and quotes it word for word; gate 4 checks each quote against its file. A workbook, Word file or PDF cannot be quoted as it is: the quote check reads text and HTML only. **How to save each kind of source:**

| Source | Save it as | Why |
|---|---|---|
| Oracle guides and table descriptions on the web | HTML ("Web page, HTML only" in the browser) | It is how Oracle publishes them, and the quote check reads HTML |
| Oracle support notes | HTML, from the note's print view | The same |
| Word documents | "Web page, filtered" (HTML), or plain text | Both keep the words in reading order |
| Excel workbooks, such as the conversion mapping | CSV, one file per sheet | Clean to search and to filter; a workbook with several sheets needs one CSV each |
| PDFs | Text (`pdftotext`, or "Save as text") | A PDF saved as HTML often scrambles the order of the words |

A scanned PDF is a picture and has no text: it cannot be used. Keep the original beside the copy if you like; only the copy is read.


No rule catalogue, golden mappings, weights or review files are collected any more (they were until D135): if the HCM team has rules, they are one more document in `evidence/`, and its decisions are recorded in each group's `mapping.csv` and in `hcm/master/decisions.csv`.

The one thing step 4 needs that is not here is the group's R12 column list: the tool's team writes it with `hcm-request`, and a person copies it to `hcm/<group>/inputs/r12-columns.csv`.

The SQL here is a **starting point**, taken from the R12 to Fusion note (`docs/reference/r12-to-fusion-mapping-agent.md`, section 3). Names are standard for EBS R12 and recent Fusion releases; **check them against your deployed versions** before running. Every query returns **metadata or configuration only, never HR data.** Each is run **once per estate**, and again only when R12 or Fusion changes (for Fusion, each quarterly release). Two estates reading the same R12 and Fusion each get their own copy of the files.

## File rules (all CSV files)

- UTF-8, comma-separated, one header row with exactly the column names given, values quoted when they hold a comma, quote or line break.
- Each query names its columns in lower case (`AS "table"`), so the header comes out right. In SQL Developer: run, then *Export → csv*. In SQL*Plus 12.2 or later: `SET MARKUP CSV ON` and `SPOOL <file>.csv`. In BI Publisher: a data model with the SQL as its data set, output CSV.
- Write no passwords or connection details into any file.

## 1. From the R12 DBA (read-only account)

| File in `knowledge/estates/hcm/` | Query | What it gives step 4 | Priority |
|---|---|---|---|
| `r12/columns.csv` | `r12-columns.sql` | what each R12 column means, from `FND_TABLES` and `FND_COLUMNS` (the content of eTRM, so eTRM itself is not needed); custom tables from the database dictionary | **Must** |
| `r12/flexfields.csv` | `r12-flexfields.sql` | what each `ATTRIBUTEn` and `SEGMENTn` holds: descriptive and key flexfields, with disabled segments marked | **Must** |
| `r12/lookup-values.csv` | `r12-lookup-values.sql` | the codes and meanings of each lookup type the group's columns use | Recommended |
| `r12/profile.csv` (`table, column, always_null, single_value`) | aggregate query of the note, section 3.2, **run beside the data**; only the Y/N flags are written | drops dead columns from scope | Optional |

## 2. From the R12 functional team (by hand)

| File | Template | What to fill in | Priority |
|---|---|---|---|
| `r12/lookups.csv` | `templates/r12-lookups.csv` | which R12 column holds codes of which lookup type. No R12 dictionary table records this, so it is filled by hand for the columns of the group's `r12-list.csv` | Recommended |

## 3. From the Fusion technical team (BI Publisher data models)

| File | Query or source | What it gives step 4 | Priority |
|---|---|---|---|
| `fusion/release.txt` | one line, from *About This Application* (for example `25A`) | pins the mapping to the release in use | **Must** |
| `fusion/flexfields.csv` | `fusion-flexfields.sql` | which of your Fusion segments is stored in which `ATTRIBUTEn` column. Oracle's pages show only the generic columns | **Must** |
| `fusion/lookup-values.csv` | `fusion-lookup-values.sql` | Fusion codes and meanings, for value translation | Recommended |
| `fusion/columns-export.csv` | `fusion-columns.sql` (option B, the main source) | the exact Fusion columns of your release: the only names Mary may pick from | **Must** |

## 4. The Fusion column list: the only names Mary may use

**Option B is the main source** (decided 2026-11-27: BI Publisher can read the data dictionary). Option A is optional and adds descriptions. `hcm-import-fusion` turns what is there into `knowledge/kb/hcm/fusion/columns.csv`.

**Option A (optional): an offline copy of Oracle's Tables and Views for HCM.** Made once per Fusion release by a person, never by an agent or a jar. Governance has approved the use of Oracle documentation (2026-11-27). Copy the whole set for your release, politely, for example:

```bash
wget --mirror --no-parent --adjust-extension --wait=2 --random-wait \
     -P knowledge/estates/hcm/fusion-pages \
     https://docs.oracle.com/en/cloud/saas/human-resources/<release>/oedmh/
```

Check the URL for your release on docs.oracle.com first (release paths look like `/25a/oedmh/`), or use a PDF or download if Oracle offers one. Write `fusion-pages/SOURCE.txt` with the URL, the release and the download date. The folder is git-ignored: Oracle content is never committed.

**Option B (main): export the column list from your Fusion.** `fusion-columns.sql` reads the data dictionary through BI Publisher. It gives the exact columns of your release. Descriptions may be empty; option A fills them where it is given.

## 4a. Custom attributes, database items and extracts (ask for these)

No query is supplied here for these three: ask the Fusion technical team and the HCM team for an export in any text form (CSV is best) and put it in `evidence/`. The names of the Fusion tables to export from are theirs to confirm for the release in use.

| What | Who has it | What it is used for |
|---|---|---|
| **Custom attributes in Fusion**: every descriptive flexfield segment and extensible flexfield attribute in use, with its context, its name and the column it is stored in | Fusion technical team | **The mapping**: where R12 custom data went. `fusion/flexfields.csv` covers the descriptive flexfields; extensible flexfields need their own export |
| **Custom attributes in R12**: descriptive flexfield segments, extra information types, special information types, and what each holds | R12 functional team | **The mapping**: what an R12 `ATTRIBUTEn` or information-type column means. `r12/flexfields.csv` covers the descriptive flexfields |
| **Database items (DBIs)**: each item with the Fusion table and column it reads | Fusion technical team | **The extract request**: which item delivers each column, and whether a column can be extracted at all |
| **Existing extract definitions**: each extract with its blocks, attributes, and the database item behind each attribute | HCM team | **The extract request**: what is already delivered. Also the mapping: an attribute's business name shows what a column means |

## 5. From the HCM team

| What | Where | Why it matters |
|---|---|---|
| The conversion (data migration) mapping: where each R12 field was loaded into Fusion | `evidence/`, any text form | The best single source: it was used for the real load |
| Their own mapping notes, design documents, configuration workbooks, rules of thumb ("every `PER_JOBS` column keeps its name") | `evidence/`, any text form | Each one turns "unsure" rows into "sure" ones |
| How lookup codes translate, R12 to Fusion | `evidence/`, any text form | Without it a code column can only be flagged, not translated |
| `history.csv` (`templates/history.csv`): from what date Fusion holds the rows of each date-effective table | here | A target that keeps history must not expect more than Fusion holds |
| Their decision on each row | the `decision` columns of `hcm/<group>/mapping.csv`, sent back filled in | Final: it is the mapping |

## 6. Oracle documents

Guides, HCM Data Loader object documentation, white papers and support notes: downloaded by the Operator (never by an agent or a tool) into **`knowledge/estates/hcm/ref/`**, git-ignored, and listed in `ref/documents.csv`. See `ref/README.md`.

## 7. After phase 1: the HCM extract

Phase 1 maps to Fusion tables and columns only. The HCM Extracts that will deliver the data files come after phase 1, and need more metadata: the **DBI dictionary** (`FF_DATA_DICTIONARY`, or the BI Publisher query of the note, section 3.4), existing extract definitions (*Data Exchange → Extract Definitions → export*), the CSV conventions and the OLAP model with history per field. Their queries will be added here then.
