-- Knowledge bank schema (AD-3): one file, every zone database is created from it.
-- Tables a database does not use stay empty.
-- Every fact row carries section_id, method ('parsed' | 'ai-parsed') and zone ('public' | 'internal').
-- area is assigned by code from kb/config/areas.toml (AD-10); the builds fail on a NULL area.
--
-- Size (INV-5, 45 MB per database): facts are stored once. `sections`, `nodes`, `edges` and
-- `fusion_columns` are views: rows that only restate fact rows (P1 page text, table/column
-- nodes, has_column and foreign_key edges, the citation of each column) are derived from the
-- fact tables; everything else is stored in section_rows, node_rows, edge_rows and
-- fusion_column_rows. Query the views; loaders write the *_rows tables.
--
-- Portability: views use ORDER BY inside group_concat, so SQLite 3.44+ is required
-- (pinned stack: 3.45.1).

-- ---------------------------------------------------------------- shared tables

CREATE TABLE build_info (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);  -- the only place build time is recorded (AD-9)

CREATE TABLE documents (
    doc_id      TEXT PRIMARY KEY,          -- p1-oedmh, p2-fahdl … (AD-4)
    source_id   TEXT NOT NULL,             -- P1 … P7, I1 … I14
    title       TEXT NOT NULL,
    part_number TEXT,                      -- G34735-06
    release     TEXT,                      -- FA Latest
    raw_path    TEXT NOT NULL,             -- repository-relative folder or file
    zone        TEXT NOT NULL CHECK (zone IN ('public', 'internal'))
);

CREATE TABLE section_rows (
    section_no   INTEGER PRIMARY KEY,      -- assigned in section_id order; FTS rowid
    section_id   TEXT NOT NULL UNIQUE,     -- <doc_id>#<anchor>
    doc_id       TEXT NOT NULL REFERENCES documents(doc_id),
    anchor       TEXT NOT NULL,
    title        TEXT NOT NULL,
    heading_path TEXT NOT NULL,            -- ' > ' joined
    page_from    INTEGER,                  -- PDF pages; NULL for HTML pages
    page_to      INTEGER,
    source_file  TEXT NOT NULL,            -- repository-relative path of the raw file
    text         TEXT,                     -- stored plain text; NULL when derived (P1 pages)
    method       TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone         TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area         TEXT
);

CREATE TABLE node_rows (                   -- nodes not derivable from fact tables
    node_id    TEXT PRIMARY KEY,           -- <system>:<kind>:<NAME> (AD-4)
    system     TEXT NOT NULL,
    kind       TEXT NOT NULL,
    name       TEXT NOT NULL,
    section_id TEXT NOT NULL,
    method     TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone       TEXT NOT NULL CHECK (zone IN ('public', 'internal'))
) WITHOUT ROWID;

CREATE TABLE edge_rows (                   -- edges not derivable from fact tables (mentions_fk, …)
    src        TEXT NOT NULL,
    dst        TEXT NOT NULL,
    kind       TEXT NOT NULL,
    detail     TEXT NOT NULL DEFAULT '',
    section_id TEXT NOT NULL,
    method     TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone       TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    PRIMARY KEY (src, dst, kind, detail, section_id)
) WITHOUT ROWID;
CREATE INDEX edge_rows_dst ON edge_rows(dst, kind, src);

-- ---------------------------------------------------------------- P1 facts (Tables and Views for HCM)

CREATE TABLE fusion_tables (
    table_name  TEXT PRIMARY KEY,          -- upper case, as published
    object_type TEXT NOT NULL,             -- TABLE | VIEW
    schema_name TEXT,
    owner       TEXT,
    tablespace  TEXT,
    description TEXT,
    section_id  TEXT NOT NULL UNIQUE,
    method      TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone        TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area        TEXT
);

-- Columns are the bulk of P1 (~170k rows), so the page citation, method, zone and area are
-- stored once on fusion_tables and joined in by the fusion_columns view below.
CREATE TABLE fusion_column_rows (
    table_name        TEXT NOT NULL,       -- fusion_tables.table_name
    position          INTEGER NOT NULL,    -- 1-based, page order
    column_name       TEXT NOT NULL,       -- as published; node ids use upper()
    data_type         TEXT,                -- NULL for views (page lists names only)
    length            TEXT,
    precision         TEXT,
    not_null          TEXT,                -- 'Yes' or NULL, as on the page
    comments          TEXT,
    flexfield_mapping TEXT,
    status            TEXT,
    PRIMARY KEY (table_name, position)
) WITHOUT ROWID;

-- Primary Key grid (key_type 'PK') and Foreign Keys grid (key_type 'FK').
-- A page's Foreign Keys grid lists keys between the page's table and others, in either
-- direction: Table is the child, Foreign Table the parent.
CREATE TABLE fusion_keys (
    table_name   TEXT NOT NULL,            -- page object
    key_type     TEXT NOT NULL CHECK (key_type IN ('PK', 'FK')),
    position     INTEGER NOT NULL,         -- 1-based row order within the grid
    key_name     TEXT,                     -- PK name; NULL for FK rows
    column_list  TEXT NOT NULL,            -- PK: columns as on the page; FK: the key column
    child_table  TEXT,                     -- FK: Table (upper-cased)
    parent_table TEXT,                     -- FK: Foreign Table (upper-cased)
    section_id   TEXT NOT NULL,
    method       TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone         TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area         TEXT,
    PRIMARY KEY (table_name, key_type, position)
);
CREATE INDEX fusion_keys_child ON fusion_keys(child_table, parent_table);

CREATE TABLE fusion_indexes (
    table_name  TEXT NOT NULL,
    position    INTEGER NOT NULL,          -- 1-based row order within the grid
    index_name  TEXT NOT NULL,
    uniqueness  TEXT,                      -- Unique | Non Unique
    tablespace  TEXT,
    column_list TEXT NOT NULL,             -- as on the page; may hold expressions
    status      TEXT,
    section_id  TEXT NOT NULL,
    method      TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone        TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area        TEXT,
    PRIMARY KEY (table_name, position)
);

CREATE TABLE fusion_view_sql (
    view_name  TEXT PRIMARY KEY,
    sql_text   TEXT NOT NULL,              -- page lines joined with newlines
    section_id TEXT NOT NULL,
    method     TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone       TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area       TEXT
);

-- ---------------------------------------------------------------- P2–P7 facts (PDF guides)

-- HDL example lines printed in the guides (P2, P3 …), one row per logical line: a line the
-- PDF wrapped (over lines or a page break) is rejoined, running headers dropped.
CREATE TABLE hdl_examples (
    section_id TEXT NOT NULL,              -- section that prints the line
    position   INTEGER NOT NULL,           -- 1-based order within the section
    object     TEXT,                       -- METADATA/MERGE/DELETE: the discriminator; NULL for SET, COMMENT
    line_kind  TEXT NOT NULL CHECK (line_kind IN ('METADATA', 'MERGE', 'DELETE', 'SET', 'COMMENT')),
    line_text  TEXT NOT NULL,
    method     TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone       TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area       TEXT,
    PRIMARY KEY (section_id, position)
);
CREATE INDEX hdl_examples_object ON hdl_examples(object, line_kind);

-- Facts from the guides read by code (`parsed`) or by AI extraction (`ai-parsed`, AD-8).
-- Every row cites a section and the physical PDF page that prints it; `model` is the exact
-- model id of an ai-parsed row (NULL for parsed rows). `position` orders the rows of one
-- (section_id, page, method): row order within the extraction job, or first appearance in
-- the section for METADATA attribute names. `extra` holds a table's other columns as a JSON
-- object (column header -> cell text), keys sorted; NULL when the table has no other columns.

-- HDL business-object attributes (P3): names from METADATA lines (parsed) and attribute
-- tables (ai-parsed: alternative user keys, description, value).
CREATE TABLE hdl_attributes (
    section_id    TEXT NOT NULL,
    page          INTEGER NOT NULL,
    position      INTEGER NOT NULL,
    object        TEXT,                    -- file discriminator; NULL when the page names none
    attribute     TEXT NOT NULL,           -- as printed (AssignmentId(SourceSystemId) …)
    alt_user_keys TEXT,                    -- Alternative User Key Attributes cell
    description   TEXT,                    -- Functional Description / Description cell
    value         TEXT,                    -- Value / Possible Values / Valid values cell
    extra         TEXT,                    -- other columns, JSON object
    method        TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone          TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area          TEXT,
    model         TEXT,
    PRIMARY KEY (section_id, page, method, position)
);
CREATE INDEX hdl_attributes_object ON hdl_attributes(object, attribute);

-- Mappings stated by the guides: rows of P6 mapping tables (kind 'table': name = first
-- column, description = second, other columns in extra) and sentences naming an explicit
-- TABLE.COLUMN (kind 'statement': name = TABLE.COLUMN, quote = the sentence).
CREATE TABLE stated_mappings (
    section_id  TEXT NOT NULL,
    page        INTEGER NOT NULL,
    position    INTEGER NOT NULL,
    kind        TEXT NOT NULL CHECK (kind IN ('table', 'statement')),
    name        TEXT NOT NULL,
    description TEXT,
    quote       TEXT,
    extra       TEXT,
    method      TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone        TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area        TEXT,
    model       TEXT,
    PRIMARY KEY (section_id, page, method, kind, position)
);
CREATE INDEX stated_mappings_name ON stated_mappings(name);

-- Glossary terms (EBS HRMS glossaries, P6 glossary): parsed by code; pages that do not fit
-- the term/definition layout are extracted by AI (kind `glossary`). A term may repeat.
CREATE TABLE glossary (
    section_id TEXT NOT NULL,
    page       INTEGER NOT NULL,           -- page of the term line
    position   INTEGER NOT NULL,
    term       TEXT NOT NULL,
    definition TEXT NOT NULL,
    method     TEXT NOT NULL CHECK (method IN ('parsed', 'ai-parsed')),
    zone       TEXT NOT NULL CHECK (zone IN ('public', 'internal')),
    area       TEXT,
    model      TEXT,
    PRIMARY KEY (section_id, page, method, position)
);
CREATE INDEX glossary_term ON glossary(term);

-- ---------------------------------------------------------------- derived views

-- Query this, not fusion_column_rows: every row carries section_id, method, zone and area.
CREATE VIEW fusion_columns AS
SELECT c.table_name, c.position, c.column_name, c.data_type, c.length, c.precision,
       c.not_null, c.comments, c.flexfield_mapping, c.status,
       t.section_id, t.method, t.zone, t.area
FROM fusion_column_rows c
JOIN fusion_tables t ON t.table_name = c.table_name;

-- Plain text of a P1 page, rebuilt from its fact rows: title, description, Details, then the
-- Primary Key, Columns, Foreign Keys, Indexes and Query grids (cells joined with ' | ').
CREATE VIEW p1_section_text AS
SELECT t.section_id AS section_id,
       t.table_name
       || coalesce(char(10) || t.description, '')
       || char(10) || 'Details'
       || coalesce(char(10) || 'Schema: ' || t.schema_name, '')
       || coalesce(char(10) || 'Object owner: ' || t.owner, '')
       || char(10) || 'Object type: ' || t.object_type
       || coalesce(char(10) || 'Tablespace: ' || t.tablespace, '')
       || coalesce((SELECT char(10) || char(10) || 'Primary Key' || char(10) || 'Name | Columns'
                           || char(10) || group_concat(line, char(10) ORDER BY position)
                    FROM (SELECT k.position, coalesce(k.key_name, '') || ' | ' || k.column_list AS line
                          FROM fusion_keys k
                          WHERE k.table_name = t.table_name AND k.key_type = 'PK'
                         )), '')
       || coalesce((SELECT char(10) || char(10) || 'Columns'
                           || CASE WHEN max(full_row) = 1 THEN char(10) || 'Name | Datatype | Length | '
                                   || 'Precision | Not-null | Comments | Flexfield-mapping | Status'
                                   ELSE '' END
                           || char(10) || group_concat(line, char(10) ORDER BY position)
                    FROM (SELECT c.position, CASE WHEN c.data_type IS NULL AND c.length IS NULL
                                       AND c.precision IS NULL AND c.not_null IS NULL
                                       AND c.comments IS NULL AND c.flexfield_mapping IS NULL
                                       AND c.status IS NULL THEN 0 ELSE 1 END AS full_row,
                                 CASE WHEN c.data_type IS NULL AND c.length IS NULL
                                       AND c.precision IS NULL AND c.not_null IS NULL
                                       AND c.comments IS NULL AND c.flexfield_mapping IS NULL
                                       AND c.status IS NULL THEN c.column_name
                                      ELSE c.column_name || ' | ' || coalesce(c.data_type, '')
                                       || ' | ' || coalesce(c.length, '') || ' | '
                                       || coalesce(c.precision, '') || ' | '
                                       || coalesce(c.not_null, '') || ' | '
                                       || coalesce(c.comments, '') || ' | '
                                       || coalesce(c.flexfield_mapping, '') || ' | '
                                       || coalesce(c.status, '') END AS line
                          FROM fusion_column_rows c
                          WHERE c.table_name = t.table_name
                         )), '')
       || coalesce((SELECT char(10) || char(10) || 'Foreign Keys' || char(10)
                           || 'Table | Foreign Table | Foreign Key Column'
                           || char(10) || group_concat(line, char(10) ORDER BY position)
                    FROM (SELECT k.position, k.child_table || ' | ' || k.parent_table || ' | ' || k.column_list
                                 AS line
                          FROM fusion_keys k
                          WHERE k.table_name = t.table_name AND k.key_type = 'FK'
                         )), '')
       || coalesce((SELECT char(10) || char(10) || 'Indexes' || char(10)
                           || 'Index | Uniqueness | Tablespace | Columns | Status'
                           || char(10) || group_concat(line, char(10) ORDER BY position)
                    FROM (SELECT i.position, i.index_name || ' | ' || coalesce(i.uniqueness, '') || ' | '
                                 || coalesce(i.tablespace, '') || ' | ' || i.column_list || ' | '
                                 || coalesce(i.status, '') AS line
                          FROM fusion_indexes i
                          WHERE i.table_name = t.table_name
                         )), '')
       || coalesce((SELECT char(10) || char(10) || 'Query' || char(10) || v.sql_text
                    FROM fusion_view_sql v WHERE v.view_name = t.table_name), '')
       AS text
FROM fusion_tables t;

CREATE VIEW sections AS
SELECT s.section_no, s.section_id, s.doc_id, s.anchor, s.title, s.heading_path,
       s.page_from, s.page_to, s.source_file,
       coalesce(s.text, p.text) AS text,
       s.method, s.zone, s.area
FROM section_rows s
LEFT JOIN p1_section_text p ON p.section_id = s.section_id;

-- External-content FTS5 index over the sections view (no second copy of the text). Its
-- columns carry an fts_ prefix so a join with `sections` leaves section column names
-- (title, heading_path, text) unambiguous; join on sections_fts.rowid = sections.section_no.
CREATE VIEW sections_fts_content AS
SELECT section_no, title AS fts_title, heading_path AS fts_heading_path, text AS fts_text
FROM sections;

CREATE VIRTUAL TABLE sections_fts USING fts5(
    fts_title, fts_heading_path, fts_text,
    content = 'sections_fts_content', content_rowid = 'section_no',
    tokenize = 'unicode61'
);

CREATE VIEW nodes AS
SELECT node_id, system, kind, name, section_id, method, zone FROM node_rows
UNION ALL
SELECT 'fusion:table:' || table_name, 'fusion', lower(object_type), table_name,
       section_id, method, zone
FROM fusion_tables
UNION ALL
SELECT 'fusion:column:' || c.table_name || '.' || upper(c.column_name), 'fusion', 'column',
       c.table_name || '.' || upper(c.column_name), t.section_id, t.method, t.zone
FROM fusion_column_rows c JOIN fusion_tables t ON t.table_name = c.table_name;

CREATE VIEW edges AS
SELECT src, dst, kind, detail, section_id, method, zone FROM edge_rows
UNION ALL
SELECT 'fusion:table:' || c.table_name, 'fusion:column:' || c.table_name || '.' || upper(c.column_name),
       'has_column', '', t.section_id, t.method, t.zone
FROM fusion_column_rows c JOIN fusion_tables t ON t.table_name = c.table_name
UNION ALL
SELECT 'fusion:table:' || k.child_table, 'fusion:table:' || k.parent_table,
       'foreign_key', k.column_list, k.section_id, k.method, k.zone
FROM fusion_keys k
WHERE k.key_type = 'FK'
  AND EXISTS (SELECT 1 FROM fusion_tables c WHERE c.table_name = k.child_table)
  AND EXISTS (SELECT 1 FROM fusion_tables p WHERE p.table_name = k.parent_table);
