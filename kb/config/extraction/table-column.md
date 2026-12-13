# Kind `table-column`: explicit TABLE.COLUMN statements (P3–P6)

Read `kb/config/extraction/_common.md` first. Table `stated_mappings` (kind `statement`).

The page names one or more `NAME_WITH_UNDERSCORE.NAME` tokens (listed in "why queued").
Write one line for each occurrence that names a column of a database table or view, such
as `PER_ALL_PEOPLE_F.PERSON_ID`, `PAY_RUN_RESULTS.SOURCE_ID`, `FND_SESSIONS.EFFECTIVE_DATE`.

Do not write a line for: a PL/SQL package call (`HR_SECURITY.VIEW_ALL`,
`PAY_MX_UTILITY.GET_DAYS_IN_MONTH`, anything followed by `(` or named as a function,
procedure or package), a sequence (`.NEXTVAL`, `.CURRVAL`), a setting value
(`AMERICAN_AMERICA.WE8ISO8859P1`), or a placeholder alias (`TABLE_ALIAS.PERSON_ID`). If none
remains, write the empty line.

| field | content |
|---|---|
| `name` | The token exactly as printed, e.g. `PER_ALL_PEOPLE_F.PERSON_ID`. Required. |
| `quote` | The complete sentence that names it, copied exactly (wrapped lines joined with one space); when it sits in a code example or table, the one code line or table row that holds it. Required. |

One line per (token, sentence): the same token in two sentences gives two lines.

Line format:

    {"job_id": "<JOB_ID>", "section_id": "<id from the sections list>", "name": "PAY_PAYROLL_ACTIONS.ACTION_TYPE", "quote": "<the whole sentence, as printed>"}
