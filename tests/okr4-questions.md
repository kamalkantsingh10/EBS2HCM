# OKR-4 public question set

Ten EBS 12.2 columns across domains (Kamal, 2026-12-13). For each column the agent answers
the five public card lines, from the public bank only, with checked citations:

1. **EBS meaning**: what does the EBS column hold?
2. **Fusion holds it**: which Fusion table and column hold it?
3. **HDL attribute**: which HDL business object and attribute load it?
4. **Extract reads**: which HCM Extracts block or database item reads it back?
5. **Back to EBS**: how does the value change on the way back (keys, dates, codes, shape)?

Answer one file per question, `Qnn.md`, in the format of `knowledge/guide/AGENT.md`
("Answer format"). Check a set of answers with `python3 -m tests.okr4 <answers dir>`.

| Id | EBS column | Application | Default area |
|---|---|---|---|
| Q01 | PER_ALL_PEOPLE_F.EMPLOYEE_NUMBER | PER | core-hr |
| Q02 | PER_ALL_PEOPLE_F.EMAIL_ADDRESS | PER | core-hr |
| Q03 | PER_ADDRESSES.POSTAL_CODE | PER | core-hr |
| Q04 | PER_ALL_ASSIGNMENTS_F.JOB_ID | PER | core-hr |
| Q05 | PER_GRADES.NAME | PER | core-hr |
| Q06 | PER_PAY_PROPOSALS.PROPOSED_SALARY_N | PER | compensation |
| Q07 | PAY_ELEMENT_ENTRY_VALUES_F.SCREEN_ENTRY_VALUE | PAY | payroll |
| Q08 | BEN_PRTT_ENRT_RSLT_F.BNFT_AMT | BEN | benefits |
| Q09 | PER_ABSENCE_ATTENDANCES.DATE_START | PER | absence |
| Q10 | OTA_DELEGATE_BOOKINGS.DATE_BOOKING_PLACED | OTA | learning |

Kamal reviews each answer: correct, or a correct "not found" with where the agent looked
(OKR-4: at least 8 of 10).
