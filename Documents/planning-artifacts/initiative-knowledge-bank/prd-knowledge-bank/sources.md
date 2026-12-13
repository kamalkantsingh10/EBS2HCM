---
title: "Sources — Knowledge bank (EBS2HCM phase 1)"
status: final
created: "2026-12-13"
updated: "2026-12-13"
companion_of: prd-knowledge-bank.md
---

# Sources — Knowledge bank (EBS2HCM phase 1)

This is the master list of what goes into the knowledge bank: what each source is, where and how we get it, why it matters, and how it is processed. It is a companion to the [PRD](prd-knowledge-bank.md), and the epics work from it.

**How to read it.** *Public* is anything that can be downloaded online, including content behind an Oracle account. It is committed to git. *Internal* is information about the organisation's actual implementation. For now it is test data only, committed to git like everything else (PRD INV-4). "Code" means a deterministic script. "AI" means a one-time AI extraction: its output is checked by code, frozen, committed and labelled `method = ai-parsed`.

Each source has a folder `knowledge/<zone>/raw/<source-id>/` with a `SOURCE.md` (origin, URL, part number, download date, files).

## Public

Downloaded 2026-12-13. Limited to the sources that hold columns, mappings or the meaning behind them (Kamal, 2026-12-13). Fusion books are Oracle's "latest" release (26D current). They carry no release number, so the part number is recorded.

| # | Name | Where and how we get it | Why it matters / what we get | Preprocessing | Folder |
|---|---|---|---|---|---|
| P1 | **Tables and Views for HCM** (G34735-06) | docs.oracle.com `human-resources/oedmh/`, polite curl crawl ([script](../../../../scripts/fetch-tables-and-views.sh)), 5,719 HTML pages (every page in the table of contents) | Every Fusion table and column: type, description, keys, foreign keys, flexfield. **The candidate pool the mapping chooses from.** | Code, no AI: every page has the same layout; each grid (Columns, Primary Key, Indexes, Foreign Keys, Query) is found by its `summary` label and read by header name → `fusion_tables`, `fusion_columns`, `fusion_keys`, `fusion_indexes`, `fusion_view_sql`; Foreign Keys grid → `foreign_key` links, "Foreign key to …" in comments → `mentions_fk` links; one section per table. **Skipped:** the 345 audit tables (name ends in `_`, e.g. `PER_ALL_PEOPLE_F_`), listed in the build report with their base table; the 10 cover and chapter pages hold no facts. Holds Oracle's published definition only, never the organisation's own system (that is I4–I6) | `oracle-hcm-tables-and-views` |
| P2 | **HCM Data Loader** (`fahdl`, G34704-05) | docs.oracle.com, PDF | How data is loaded into Fusion: keys, source keys, file rules | Code: sections from PDF bookmarks → full-text search | `oracle-hcm-data-loader` |
| P3 | **HCM Data Loading Business Objects** (`fahbo`, G34705-18, 1,246 pages) | docs.oracle.com, PDF | Each Fusion object, its attributes and user keys: what EBS data becomes when loaded | Code: sections. AI: attribute tables → rows, checked by code | `oracle-hcm-data-loading-business-objects` |
| P4 | **Implementing Global Human Resources** (`faigh`, G34712-13) | docs.oracle.com, PDF | Fusion's core concepts: enterprise, legal employer, work relationship, assignment, grade | Code: sections. AI: glossary terms with quotes | `oracle-hcm-implementing-global-hr` |
| P5 | **EBS 12.2 HRMS core books** (e59055–e59062) | docs.oracle.com `cd/E26401_01`, 8 PDFs | R12 business meaning: screens, concepts, APIs; a few explicit `TABLE.COLUMN` statements | Code: sections. AI: glossary + explicit table/column statements | `oracle-ebs-122-hrms-guides` |
| P6 | **Fusion 11.1 Coexistence for HCM** (E20378-05) | docs.oracle.com, PDF + chapter 10 HTML | **Oracle's own EBS → Fusion mapping**, at the level of objects and values | Code: sections. AI: each stated mapping with its quote | `oracle-fusion-11-1-hcm-coexistence` |
| P7 | **HCM Extracts** (`fahex`, G34706-06, 146 pages) | docs.oracle.com, PDF | **How data comes back out of Fusion**: extract definitions, blocks, records, user entities and database items, delivery. The output path of the round trip (PRD goal) | Code: sections from bookmarks; AI only where the checks fail | `oracle-hcm-extracts` |

### Parked

Downloaded, then set aside on 2026-12-13: they are overviews, or repeat what the sources above already hold. They sit in `knowledge/public/parked/`, which is not committed and not built. To bring one back, move its folder to `raw/` and add a row above.

| Name | Why parked | Folder |
|---|---|---|
| Administering Fast Formulas (`oapff`) | Concepts only; the DBI lists are behind My Oracle Support | `oracle-hcm-fast-formulas` |
| Autocomplete Rules (`faiau`) | Attribute lists mostly repeat P3 | `oracle-hcm-autocomplete-rules` |
| Subject Areas for OTBI (`faohb`) | A reporting view, one step away from the tables | `oracle-hcm-otbi-subject-areas` |
| HCM Integrations (`faihm`) | Overview, no columns | `oracle-hcm-integrations` |
| Fusion HR books list | Book codes and part numbers; recorded in each `SOURCE.md` instead | `oracle-hcm-books-list` |
| BI Applications 7.9.6.4 Configuration Guide (E35272-01) | Oracle's prebuilt Informatica ETL for EBS HR; maps EBS codes to BI values, not Fusion. Our Informatica jobs are not BI Applications (Kamal, 2026-12-13) | `oracle-biapps-796-ebs-hr-sources` |
| Enginatics Oracle-EBS-SQL (commit e7f1406) | I1 with Q1c now covers the EBS data model and I14 the columns our jobs read; can't be tested fully in this setup. Bring back when needed (Kamal, 2026-12-13) | `enginatics-ebs-sql` |
| Cloud Readiness 26D/27A | What changed this quarter, not what a column is; 90 MB | `oracle-hcm-cloud-readiness` |
| EBS 12.2 HRMS UK editions | UK legislation only | `oracle-ebs-122-hrms-uk-guides` |

### Blocked

Kamal's Oracle account is personal and has no My Oracle Support identifier.

| Name | What it would give | Stand-in |
|---|---|---|
| MOS notes 1460868.1, 1460869.1 (HCM coexistence) | Oracle's detailed coexistence mapping | P6 |
| Fusion DBI lists | which database items HCM Extracts can read | I8 |

## Internal

The Fusion release, EBS version, licensed applications, legislations and HDL owner value are not an input here: they sit in the "Our implementation" block at the top of the agent guide (PRD INV-7).

None of this exists yet. How to get each one, with its query, is in [How to source internal](#how-to-source-internal). Each input has a fixed export format and a test file in that format (PRD INV-2), so the real file drops in with no code change. Test files live in `knowledge/internal/raw/test-*/` and are marked as test.

**eTRM is not needed.** eTRM is generated from the same R12 dictionary tables that I1's queries read; with keys and views added (Q1c), I1 gives the same for our own system (Kamal, 2026-12-13).

**Public twin.** Most internal inputs record *what we did* with something a public source describes *in general*. The agent checks the internal one first and falls back to the public twin, saying which it used (PRD INV-6).

| # | Name | Where and how we get it | Why it matters / what we get | Preprocessing | Test stand-in now | Public twin |
|---|---|---|---|---|---|---|
| I1 | **R12 table and column dictionary** | R12 DBA runs a query on `FND_TABLES`/`FND_COLUMNS` (+ `ALL_TAB_COLUMNS` for custom tables) → CSV | **The meaning of every R12 column**, plus custom tables, primary and foreign keys and views (Q1c). The equivalent of eTRM, for our own system. | Code: load CSV → `r12_tables`, `r12_columns` | POC's 78 hand-made rows | P5 |
| I2 | **R12 flexfields** (descriptive and key) | DBA, query on the FND flexfield tables → CSV | What each `ATTRIBUTEn` and segment actually holds | Code → `r12_flexfields` | POC test rows | P5 |
| I3 | **R12 lookups and values** | DBA, `FND_LOOKUP_VALUES` → CSV | The code values used, for translating codes | Code → `r12_lookups` | POC test rows | — |
| I4 | **Fusion column list of the real system** | Fusion technical team, BI Publisher SQL → CSV | What our Fusion system actually has, including custom objects. Compared with P1 (Oracle's definition); each difference is reported as a fact | Code → compare with P1, list differences | POC test rows | P1 |
| I5 | **Fusion flexfield configuration** | Fusion team, BI Publisher SQL → CSV | Where custom attributes landed in Fusion | Code → `fusion_flexfields` | POC test rows | P1 (Flexfield-mapping column), P2 |
| I6 | **Fusion lookups** | Fusion team, BI Publisher SQL → CSV | Fusion code values | Code → `fusion_lookups` | POC test rows | — |
| I8 | **Database item (DBI) dictionary** | Fusion team, query Q8 → CSV | **Central to the way back.** An HCM Extract can only read a value through a database item: DBI → user entity → route SQL → table.column. Shows which Fusion columns an extract can read, and which have no DBI (a risk to flag early) | Code → `fusion_dbis`; table and column names read from the route SQL by code, AI where code fails | hand-made rows for about 10 DBIs in Q8's output shape, marked test (built in the internal-intake epic) | Fusion DBI lists (blocked), P7 |
| I9 | **Data migration mapping** | Conversion team or integration partner: their R12 → HDL workbook → CSV or text | **The strongest evidence**: where each R12 field was actually loaded | Code → sections, + a table when tabular | none | P6, P2, P3 |
| I10 | **HCM team notes, design documents, configuration workbooks** | People hand them over → saved as text, HTML or CSV | Why Fusion is set up as it is; rules of thumb | Code → sections (+ AI glossary and mappings, as for public) | POC `job-and-grade-mapping-notes.md` | P4 |
| I11 | **Existing extract definitions** | HCM team, export from *Extract Definitions* → XML | Extracts already built: blocks, records and DBIs used. Reused on the way back | Later, once a real file exists | none | P7 |
| I12 | **HDL loading conventions** | HCM or conversion team: (1) a short conventions note: `SourceSystemOwner` value, source key format, full history or cutover date, flexfield contexts used; (2) export of the integration key map (`HRC_INTEGRATION_KEY_MAP`), IDs only; (3) the METADATA header lines of our `.dat` templates, never data rows | How *we* load: how EBS keys become Fusion keys and how dates and flexfields are sent. Our choices within P2's rules | Code → sections (note), `hdl_key_map`, `hdl_templates` (object, attribute, order) | small file built from the HDL guide's own examples, marked test | P2, P3 |
| I13 | **R12 customisations inventory** | R12 DBA, query Q13 → CSV (names, types and code text only, no data) | Custom logic standard EBS books do not show: API user hooks, forms personalisations, custom fast formulas, triggers on HR tables, custom packages, views and programs. Where neither this nor I10 explains a customisation, the agent flags it "needs a person" | Code → `r12_customisations` (kind, name, table, text) | a few rows in Q13's shape, marked test | P5 |
| I14 | **The columns to map** | Kamal: the R12 columns the Informatica and ODI jobs read (taken from the job metadata, as in the POC-Inf2PySpark work), across domains → CSV (table, column, job) | What phase 2 maps and the comparison checks. Drives extraction order (P3 objects on the list first) and the agent test set (OKR-4) | Code → `columns_to_map`, each linked to I1 and its EBS application (area) | about 10 columns across domains, picked from the POC's test rows, marked test | — |

## How to source internal

Most internal inputs are read-only metadata queries: they return table, column, flexfield, lookup and key definitions, never employee rows. Each result is saved as a UTF-8 CSV with a header row, named as shown, and dropped into `knowledge/internal/raw/<input>/` (replacing the previous file).

**Who runs what.** R12 queries: an R12 DBA, in SQL*Plus or SQL Developer, as a read-only user that can see the `APPS` objects. Fusion queries: the Fusion technical team, as a BI Publisher data model (SQL on the Fusion database), exported as CSV.

**How far each query is checked.** We cannot run any of these here (INV-1: no connection to live systems). Each query is checked against our own sources instead, as the last column says. The first real run is the test; any change goes back into this file.

| Input | Run by | Query | File | Checked against |
|---|---|---|---|---|
| I1 | R12 DBA | Q1, Q1b, Q1c | `r12_columns.csv`, `r12_custom_columns.csv`, `r12_primary_keys.csv`, `r12_foreign_keys.csv`, `r12_views.csv` | Enginatics' public *FND Tables and Columns* report (now parked) |
| I2 | R12 DBA | Q2a, Q2b | `r12_dff_segments.csv`, `r12_kff_segments.csv` | Enginatics' public *FND Descriptive Flexfield Table Columns*, *FND Flex Value Sets- Usages and Values* |
| I3 | R12 DBA | Q3 | `r12_lookups.csv` | Enginatics' public *FND Lookup Values* report (now parked) |
| I4 | Fusion team | Q4 | `fusion_columns.csv` | **not checked**: `ALL_TAB_COLUMNS` is not in P1; confirm BI Publisher can read it |
| I5 | Fusion team | Q5 | `fusion_dff_segments.csv` | **not checked**: the `FND_DF_*` tables are in Oracle's *Tables and Views for Common Features*, which we did not download |
| I6 | Fusion team | Q6 | `fusion_lookups.csv` | P1 `HCM_LOOKUPS` |
| I8 | Fusion team | Q8 | `fusion_dbis.csv` | P1 `FF_DATABASE_ITEMS_VL`, `FF_USER_ENTITIES_VL`, `FF_ROUTES_VL` |
| I9 | conversion team | none: their mapping workbook, one CSV per sheet | `migration_mapping_<sheet>.csv` | — |
| I10 | people | none: documents as text, HTML or CSV | as received | — |
| I11 | HCM team | Q11 lists them; each definition is exported as XML from *Extract Definitions* | `extract_definitions.csv`, `*.xml` | P1 `PER_EXT_DEFINITIONS_VL` |
| I12 | HCM / conversion team | Q12 for the key map; the conventions note and `.dat` METADATA lines by hand | `hdl_key_map.csv`, `conventions.md`, `*.dat` (METADATA lines only) | P1 `HRC_INTEGRATION_KEY_MAP` |
| I13 | R12 DBA | Q13 | `r12_customisations.csv` | **not checked**: our copy of Enginatics has no queries on these tables |
| I14 | Kamal | none: the list itself | `columns_to_map.csv` | — |

**R12 application filter.** The R12 queries take a list of HR application short names. Default: `'PER','PAY','BEN','OTA','IRC','SSP'`; add any others the organisation licensed (e.g. `'HXT'`, `'GHR'`).

### R12 queries (run by the R12 DBA)

**Q1 — I1, registered tables and columns**
```sql
select fa.application_short_name, ft.table_name, ft.description table_description,
       fc.column_sequence, fc.column_name, fc.column_type, fc.width,
       fc.null_allowed_flag, fc.description column_description,
       fc.flexfield_usage_code, fc.flexfield_name
from   fnd_application fa, fnd_tables ft, fnd_columns fc
where  fa.application_id = ft.application_id
and    ft.application_id = fc.application_id
and    ft.table_id       = fc.table_id
and    fa.application_short_name in ('PER','PAY','BEN','OTA','IRC','SSP')
order  by ft.table_name, fc.column_sequence;
```

**Q1b — I1, custom tables (not registered in FND)**
```sql
select tc.owner, tc.table_name, tc.column_id, tc.column_name, tc.data_type,
       tc.data_length, tc.nullable, cc.comments
from   all_tab_columns tc, all_col_comments cc
where  cc.owner = tc.owner and cc.table_name = tc.table_name and cc.column_name = tc.column_name
and    tc.owner like 'XX%'          -- the organisation's custom schema prefix
order  by tc.owner, tc.table_name, tc.column_id;
```

**Q1c — I1, primary keys, foreign keys and views** *(primary keys checked against Enginatics' *FND Tables and Columns* (now parked); foreign keys and views not checked)*
```sql
-- primary keys
select ft.table_name, pk.primary_key_name, pk.primary_key_type, c.column_name, pkc.primary_key_sequence
from   fnd_tables ft, fnd_primary_keys pk, fnd_primary_key_columns pkc, fnd_columns c, fnd_application fa
where  pk.application_id = ft.application_id and pk.table_id = ft.table_id
and    pkc.application_id = pk.application_id and pkc.table_id = pk.table_id
and    pkc.primary_key_id = pk.primary_key_id
and    c.application_id = pkc.application_id and c.table_id = pkc.table_id and c.column_id = pkc.column_id
and    fa.application_id = ft.application_id
and    fa.application_short_name in ('PER','PAY','BEN','OTA','IRC','SSP')
order  by ft.table_name, pk.primary_key_name, pkc.primary_key_sequence;

-- foreign keys: this table's columns → the referenced table's primary key
select ft.table_name, fk.foreign_key_name, c.column_name, fkc.foreign_key_sequence,
       rt.table_name referenced_table, rpk.primary_key_name referenced_key
from   fnd_tables ft, fnd_foreign_keys fk, fnd_foreign_key_columns fkc, fnd_columns c,
       fnd_primary_keys rpk, fnd_tables rt, fnd_application fa
where  fk.application_id = ft.application_id and fk.table_id = ft.table_id
and    fkc.application_id = fk.application_id and fkc.table_id = fk.table_id
and    fkc.foreign_key_id = fk.foreign_key_id
and    c.application_id = fkc.application_id and c.table_id = fkc.table_id and c.column_id = fkc.column_id
and    rpk.application_id = fk.primary_key_application_id and rpk.table_id = fk.primary_key_table_id
and    rpk.primary_key_id = fk.primary_key_id
and    rt.application_id = rpk.application_id and rt.table_id = rpk.table_id
and    fa.application_id = ft.application_id
and    fa.application_short_name in ('PER','PAY','BEN','OTA','IRC','SSP')
order  by ft.table_name, fk.foreign_key_name, fkc.foreign_key_sequence;

-- views on HR tables: name and SQL text
select v.owner, v.view_name, v.text
from   all_views v
where  v.owner = 'APPS'
and    (v.view_name like 'PER\_%' escape '\' or v.view_name like 'PAY\_%' escape '\'
        or v.view_name like 'BEN\_%' escape '\' or v.view_name like 'HR\_%' escape '\');
```

**Q2a — I2, descriptive flexfield segments: what each `ATTRIBUTEn` holds**
```sql
select fa.application_short_name, fdf.application_table_name, fdf.descriptive_flexfield_name,
       u.descriptive_flex_context_code, u.application_column_name, u.end_user_column_name,
       u.form_left_prompt, u.column_seq_num, u.enabled_flag, u.required_flag,
       vs.flex_value_set_name
from   fnd_application fa, fnd_descriptive_flexs_vl fdf, fnd_descr_flex_col_usage_vl u,
       fnd_flex_value_sets vs
where  fa.application_id = fdf.application_id
and    u.application_id = fdf.application_id
and    u.descriptive_flexfield_name = fdf.descriptive_flexfield_name
and    vs.flex_value_set_id(+) = u.flex_value_set_id
and    fa.application_short_name in ('PER','PAY','BEN','OTA','IRC','SSP')
order  by fdf.application_table_name, fdf.descriptive_flexfield_name,
          u.descriptive_flex_context_code, u.column_seq_num;
```

**Q2b — I2, key flexfield segments (job, grade, position, people group, cost allocation, …)**
```sql
select f.id_flex_code, f.id_flex_name, f.application_table_name,
       st.id_flex_num, st.id_flex_structure_code, st.enabled_flag structure_enabled,
       sg.segment_num, sg.segment_name, sg.application_column_name, sg.form_left_prompt,
       sg.enabled_flag, vs.flex_value_set_name
from   fnd_id_flexs f, fnd_id_flex_structures_vl st, fnd_id_flex_segments_vl sg,
       fnd_flex_value_sets vs
where  st.application_id = f.application_id and st.id_flex_code = f.id_flex_code
and    sg.application_id = st.application_id and sg.id_flex_code = st.id_flex_code
and    sg.id_flex_num = st.id_flex_num
and    vs.flex_value_set_id(+) = sg.flex_value_set_id
and    f.application_id in (select application_id from fnd_application
                            where application_short_name in ('PER','PAY','BEN','OTA','IRC','SSP'))
order  by f.id_flex_code, st.id_flex_num, sg.segment_num;
```

**Q3 — I3, lookup codes and meanings**
```sql
select fa.application_short_name view_application, flv.lookup_type, flv.lookup_code,
       flv.meaning, flv.description, flv.enabled_flag,
       flv.start_date_active, flv.end_date_active, flv.tag
from   fnd_application fa, fnd_lookup_values flv
where  fa.application_id = flv.view_application_id
and    flv.language = 'US'
and    flv.security_group_id = 0
and    fa.application_short_name in ('PER','PAY','BEN','OTA','IRC','SSP')
order  by flv.lookup_type, flv.lookup_code;
```

**Q13 — I13, customisations inventory** *(not checked: confirm table names on the first run)*
```sql
-- API user hooks: custom code called when HR records are saved
select 'USER_HOOK' kind, h.api_module_id, c.call_package name, c.call_procedure detail, c.enabled_flag
from   hr_api_hook_calls c, hr_api_hooks h
where  h.api_hook_id = c.api_hook_id;

-- Forms personalisations on HR forms
select 'FORM_RULE' kind, r.form_name, r.function_name, r.description, r.enabled
from   fnd_form_custom_rules r
where  r.form_name like 'PER%' or r.form_name like 'HR%' or r.form_name like 'PAY%' or r.form_name like 'BEN%';

-- Custom fast formulas (names and text, no data)
select 'FORMULA' kind, f.formula_name, f.formula_type_id, f.legislation_code, f.formula_text
from   ff_formulas_f f
where  f.business_group_id is not null;

-- Triggers on HR tables, and custom objects
select 'TRIGGER' kind, t.owner, t.trigger_name, t.table_name, t.status
from   all_triggers t
where  t.table_name like 'PER\_%' escape '\' or t.table_name like 'PAY\_%' escape '\'
   or  t.table_name like 'BEN\_%' escape '\' or t.table_name like 'HR\_%' escape '\';

select 'OBJECT' kind, o.owner, o.object_name, o.object_type, o.status
from   all_objects o
where  o.object_name like 'XX%';
```

### Fusion queries (BI Publisher data model, run by the Fusion team)

**Q4 — I4, the columns our pod actually has** *(not checked: confirm BI Publisher can read `ALL_TAB_COLUMNS`)*
```sql
select table_name, column_id, column_name, data_type, data_length, data_precision, nullable
from   all_tab_columns
where  owner = 'FUSION'
and    (table_name like 'PER\_%' escape '\' or table_name like 'HRC\_%' escape '\'
        or table_name like 'HR\_%' escape '\' or table_name like 'PAY\_%' escape '\'
        or table_name like 'CMP\_%' escape '\' or table_name like 'BEN\_%' escape '\'
        or table_name like 'ANC\_%' escape '\' or table_name like 'FF\_%' escape '\')
order  by table_name, column_id;
```

**Q5 — I5, descriptive flexfield segments as configured** *(not checked: confirm the `FND_DF_*` names in Oracle's Tables and Views for Common Features)*
```sql
select s.descriptive_flexfield_code, s.context_code, s.segment_code, s.name,
       s.column_name, s.sequence_number, s.enabled_flag, s.value_set_id
from   fnd_df_segments_vl s
where  s.application_id in (select application_id from fnd_application
                            where application_short_name in ('PER','HRC','PAY','BEN','CMP','ANC'))
order  by s.descriptive_flexfield_code, s.context_code, s.sequence_number;
```

**Q6 — I6, HCM lookups** (view checked in P1)
```sql
select lookup_type, lookup_code, meaning, description, enabled_flag,
       display_sequence, start_date_active, end_date_active, tag
from   hcm_lookups
order  by lookup_type, lookup_code;
```

**Q8 — I8, database items, the user entity and route each one reads** (columns checked in P1)
```sql
select dbi.base_user_name dbi_name, dbi.data_type, dbi.definition_text,
       ue.base_user_entity_name user_entity, ue.legislation_code,
       r.base_route_name route_name, r.text route_sql
from   ff_database_items_vl dbi, ff_user_entities_vl ue, ff_routes_vl r
where  ue.user_entity_id = dbi.user_entity_id
and    r.route_id = ue.route_id
order  by ue.base_user_entity_name, dbi.base_user_name;
```

**Q11 — I11, list of extract definitions** (columns checked in P1)
```sql
select definition_name, base_definition_name, ext_type_code, description,
       valid_status, legislation_code
from   per_ext_definitions_vl
order  by definition_name;
```

**Q12 — I12, the integration key map: how source keys became Fusion IDs** (columns checked in P1). IDs only, but treat the real export as sensitive (PRD INV-4: real data only in the organisation's environment).
```sql
select object_name, source_system_owner, source_system_id, surrogate_id, guid
from   hrc_integration_key_map
where  source_system_owner <> 'FUSION'     -- keys we loaded, not Oracle's own
order  by object_name, source_system_owner, source_system_id;
```

## Open questions

- The exact export format (query and CSV columns) for I1–I8 is settled in the internal-intake epic.
