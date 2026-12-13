# Job, grade and position data: where it went in Fusion

TEST DATA. Written by the build for the fixture, standing in for the notes an HCM team would have from its own
implementation (design decisions, the conversion mapping, configuration notes). Nothing here comes from a real system.

## Tables

- PER_JOBS is replaced by PER_JOBS_F. It is date-effective: one row per job and period of validity.
- Job names are translated. The name is held in PER_JOBS_F_TL, one row per language, joined on JOB_ID and EFFECTIVE_START_DATE.
- PER_GRADES is replaced by PER_GRADES_F, with the grade name in PER_GRADES_F_TL, joined on GRADE_ID.
- HR_ALL_POSITIONS_F keeps its name and stays date-effective.
- Reports read the row valid on the reporting date and the US language row.

## Columns

- Columns of PER_JOBS that exist in PER_JOBS_F under the same name hold the same data.
- The R12 job name was the job key flexfield segments joined. In Fusion the code is PER_JOBS_F.JOB_CODE and the display name is PER_JOBS_F_TL.NAME.
- PER_JOBS.DATE_FROM became the start of the first effective-dated row, PER_JOBS_F.EFFECTIVE_START_DATE.
- PER_JOBS.EMP_RIGHTS_FLAG was renamed EMPLOYEE_RIGHTS_FLAG.
- Conversion loaded R12 grade ids into PER_GRADES_F.GRADE_ID through the Grade object (GradeId).
- Surrogate keys were regenerated at conversion: JOB_ID, GRADE_ID and POSITION_ID values are not the R12 values. Old and new rows are matched through the integration key map.
- Fusion has no business group. PER_JOBS.BUSINESS_GROUP_ID has no counterpart on jobs.
- Fusion has no job key flexfield combination. JOB_DEFINITION_ID has no counterpart; its segments live as columns of PER_JOBS_F.
- Grades are not ordered by a sequence number in Fusion.

## Flexfields and lookups

- The job descriptive flexfield segment Job Family (R12 ATTRIBUTE1) is configured on ATTRIBUTE3 in Fusion.
- The segment Old Job Code (R12 ATTRIBUTE2) was disabled before migration and was not converted.
- BENCHMARK_JOB_FLAG keeps its Y and N codes.
- Approval authority codes changed: R12 JOB_APPROVAL 1 and 2 are JOB_APPROVAL_LEVEL L1 and L2.
- Who columns (CREATED_BY, LAST_UPDATE_DATE and the like) are not migrated.
