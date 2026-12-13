-- Fusion flexfield configuration  ->  knowledge/estates/hcm/fusion/flexfields.csv
-- Columns: flexfield, context, segment, column, segment_name, enabled
--
-- Run by: Fusion technical team, as a BI Publisher data model (SQL data set), output as CSV. Metadata only.
-- Starting point from the R12 to Fusion note (section 3.3): verify the names against the deployed Fusion release.
--
-- Oracle's Tables and Views shows only the generic ATTRIBUTEn columns. This file says which of your segments
-- is stored in which of them, so an R12 flexfield segment can be followed to its Fusion column.
-- Alternative without SQL: Setup and Maintenance > Manage Descriptive Flexfields / Manage Extensible Flexfields.

SELECT s.descriptive_flexfield_code AS "flexfield",
       s.context_code               AS "context",
       s.segment_code               AS "segment",
       s.column_name                AS "column",
       tl.name                      AS "segment_name",
       s.enabled_flag               AS "enabled"
FROM   fnd_df_segments_b  s
JOIN   fnd_df_segments_tl tl
       ON  tl.application_id             = s.application_id
       AND tl.descriptive_flexfield_code = s.descriptive_flexfield_code
       AND tl.context_code               = s.context_code
       AND tl.segment_code               = s.segment_code
       AND tl.language = 'US'
ORDER  BY 1, 2, 3;
