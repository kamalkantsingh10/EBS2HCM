-- Fusion column list, option B (the main source)  ->  knowledge/estates/hcm/fusion/columns-export.csv
-- Columns: table, column, data_type, length, not_null, comments
--
-- Confirmed by Kamal (2026-11-27): BI Publisher can read the data dictionary in our Fusion.
-- Still check the owner and the table prefixes below against your release before running.
--
-- Run by: Fusion technical team, as a BI Publisher data model, output as CSV. Metadata only.
-- Gives the exact columns of your release. Descriptions may be empty: Oracle's Tables and Views
-- (option A) is still the better source for them, and both can be used together.

SELECT tc.table_name                              AS "table",
       tc.column_name                             AS "column",
       tc.data_type                               AS "data_type",
       tc.data_length                             AS "length",
       CASE tc.nullable WHEN 'N' THEN 'Y' ELSE 'N' END AS "not_null",
       cc.comments                                AS "comments"
FROM   all_tab_columns tc
LEFT JOIN all_col_comments cc ON cc.owner       = tc.owner
                             AND cc.table_name  = tc.table_name
                             AND cc.column_name = tc.column_name
WHERE  tc.owner = 'FUSION'
AND    (tc.table_name LIKE 'PER\_%' ESCAPE '\'
     OR tc.table_name LIKE 'HR\_%'  ESCAPE '\'
     OR tc.table_name LIKE 'PAY\_%' ESCAPE '\'
     OR tc.table_name LIKE 'CMP\_%' ESCAPE '\')     -- widen for the modules your groups use
ORDER  BY 1, tc.column_id;
