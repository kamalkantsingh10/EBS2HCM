-- R12 lookup code values  ->  knowledge/estates/hcm/r12/lookup-values.csv
-- Columns: lookup_type, lookup_code, meaning, enabled
--
-- Run by: R12 DBA, on a read-only account. These are configuration values (code lists), not HR data.
-- Starting point from the R12 to Fusion note (section 3.2): verify the names against the deployed R12 version.
--
-- Which column uses which lookup type is not in any R12 dictionary table: it is filled by hand in
-- r12/lookups.csv (template in templates/r12-lookups.csv). List here the types named in that file.

SELECT lookup_type  AS "lookup_type",
       lookup_code  AS "lookup_code",
       meaning      AS "meaning",
       enabled_flag AS "enabled"
FROM   hr_lookups
WHERE  lookup_type IN ('REPLACE_WITH_THE_TYPES_IN_LOOKUPS_CSV')
ORDER  BY lookup_type, lookup_code;
