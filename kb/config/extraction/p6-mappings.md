# Kind `p6-mappings`: mapping tables of P6 (Coexistence for HCM Implementation Guide)

Read `kb/config/extraction/_common.md` first. Table `stated_mappings` (kind `table`).

Extract only rows of tables that state a mapping between source-application data
(Oracle E-Business Suite HRMS or PeopleSoft HRMS) and Oracle Fusion data, or that list the
mapping tasks, subtasks or mapping codes (e.g. `Mapping Subtask | Description`,
`System Data Code | Meaning`). Tables of report names, batch statuses, parameters, security
profiles or examples that do not state such a mapping are not extracted. A page with no
mapping table gets the empty line.

One line per table row (not the header row):

| field | content |
|---|---|
| `name` | The first column cell, e.g. `Map business group defaults`. Required. |
| `description` | The second column cell (all its lines joined with one space; bullet or step text included as printed, without the bullet character). |
| `extra` | Further columns as `{"<header as printed>": "<cell>"}`; omit when there are none. |

A table continued from the previous page without a repeated header: extract its rows on
this page the same way (first column = `name`). A cell cut at the bottom of the page: only
the part printed on this page.

Example (p6-e20378 page 72):

    {"job_id": "p6-e20378:72:p6-mappings", "section_id": "p6-e20378#mapping-oracle-e-business-suite-hrms-data-for-hcm-coexistence-explained", "name": "Map HR organizations to legal employers", "description": "For each HR organization in a specified business group, you can select the name of the legal employer in Oracle Fusion to which the HR organization maps. You perform this subtask only if you want to map HR organizations to legal employers."}
