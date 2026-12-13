-- R12 column metadata  ->  knowledge/estates/hcm/r12/columns.csv
-- Columns: table, column, data_type, length, description
--
-- Run by: R12 DBA, on a read-only account. Metadata only, no data.
-- Run once per estate; run again only when R12 changes.
-- Starting point from the R12 to Fusion note (section 3.2): verify the names against the deployed R12 version.
--
-- Part 1: tables registered in FND (eTRM content from our own database).
--   data_type is FND's column type code as stored (for example V, N, D); it is kept as given.
-- Part 2: tables not registered in FND (custom XX tables), from the database dictionary.
--
-- Scope: the HR applications (800 PER, 801 PAY) and custom tables. Widen the lists if the group reads other modules;
-- reading more tables than needed is harmless, reading fewer leaves R12 list rows without a meaning.

SELECT t.table_name   AS "table",
       c.column_name  AS "column",
       c.column_type  AS "data_type",
       c.width        AS "length",
       c.description  AS "description"
FROM   fnd_tables  t
JOIN   fnd_columns c ON c.application_id = t.application_id
                    AND c.table_id       = t.table_id
WHERE  t.application_id IN (800, 801)
   OR  t.table_name LIKE 'XX%'                      -- adjust to the local naming convention
UNION ALL
SELECT tc.table_name, tc.column_name, tc.data_type, tc.data_length, cc.comments
FROM   all_tab_columns tc
LEFT JOIN all_col_comments cc ON cc.owner       = tc.owner
                             AND cc.table_name  = tc.table_name
                             AND cc.column_name = tc.column_name
WHERE  (tc.owner LIKE 'XX%' OR tc.table_name LIKE 'XX%')   -- adjust to the local naming convention
AND    NOT EXISTS (SELECT 1 FROM fnd_tables t2 WHERE t2.table_name = tc.table_name)
ORDER  BY 1, 2;
