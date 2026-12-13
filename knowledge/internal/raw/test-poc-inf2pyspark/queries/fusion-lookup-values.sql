-- Fusion lookup code values  ->  knowledge/estates/hcm/fusion/lookup-values.csv
-- Columns: lookup_type, lookup_code, meaning, enabled
--
-- Run by: Fusion technical team, as a BI Publisher data model, output as CSV. Configuration values, not HR data.
-- Starting point from the R12 to Fusion note (section 3.3): verify the names against the deployed Fusion release.
-- Alternative without SQL: Setup and Maintenance > Manage Common Lookups.

SELECT lookup_type  AS "lookup_type",
       lookup_code  AS "lookup_code",
       meaning      AS "meaning",
       enabled_flag AS "enabled"
FROM   fnd_lookup_values_vl
WHERE  lookup_type IN ('REPLACE_WITH_THE_FUSION_TYPES_NEEDED')
ORDER  BY lookup_type, lookup_code;
