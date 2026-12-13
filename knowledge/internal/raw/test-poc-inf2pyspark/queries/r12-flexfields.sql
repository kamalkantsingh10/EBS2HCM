-- R12 flexfield definitions  ->  knowledge/estates/hcm/r12/flexfields.csv
-- Columns: table, column, flexfield, context, segment, segment_name, enabled
--
-- Run by: R12 DBA, on a read-only account. Metadata only, no data.
-- Starting point from the R12 to Fusion note (section 3.2): verify the names against the deployed R12 version.
--
-- Without this file an ATTRIBUTEn or SEGMENTn column cannot be mapped: its name says nothing about what it holds.
-- Disabled segments are kept, with enabled = N, so a disabled segment is never mistaken for a missing one.
--
-- Part 1: descriptive flexfields (DFF): one row per context and segment.
-- Part 2: key flexfields (KFF) of HR: Job, Grade, Position (application 800), People Group, Costing (801).
--   "table" is the KFF's combination table (for example PER_JOB_DEFINITIONS), where the SEGMENTn columns live.

SELECT df.application_table_name          AS "table",
       u.application_column_name          AS "column",
       u.descriptive_flexfield_name       AS "flexfield",
       u.descriptive_flex_context_code    AS "context",
       u.end_user_column_name             AS "segment",
       tl.form_left_prompt                AS "segment_name",
       u.enabled_flag                     AS "enabled"
FROM   fnd_descriptive_flexs df
JOIN   fnd_descr_flex_column_usages u
       ON  u.application_id             = df.application_id
       AND u.descriptive_flexfield_name = df.descriptive_flexfield_name
JOIN   fnd_descr_flex_col_usage_tl tl
       ON  tl.application_id                = u.application_id
       AND tl.descriptive_flexfield_name    = u.descriptive_flexfield_name
       AND tl.descriptive_flex_context_code = u.descriptive_flex_context_code
       AND tl.application_column_name       = u.application_column_name
       AND tl.language = 'US'
WHERE  df.application_id IN (800, 801)
   OR  df.application_table_name LIKE 'XX%'         -- adjust to the local naming convention
UNION ALL
SELECT f.application_table_name,
       s.application_column_name,
       s.id_flex_code,
       st.id_flex_structure_code,
       s.segment_name,
       s.segment_name,
       s.enabled_flag
FROM   fnd_id_flex_segments   s
JOIN   fnd_id_flex_structures st
       ON  st.application_id = s.application_id
       AND st.id_flex_code   = s.id_flex_code
       AND st.id_flex_num    = s.id_flex_num
JOIN   fnd_id_flexs f
       ON  f.application_id  = s.application_id
       AND f.id_flex_code    = s.id_flex_code
WHERE  (s.application_id = 800 AND s.id_flex_code IN ('JOB', 'GRD', 'POS'))
   OR  (s.application_id = 801 AND s.id_flex_code IN ('GRP', 'COST'))
ORDER  BY 1, 3, 4, 2;
