# Recipe: search the bank for one EBS column

Hand-written (AD-13). Read [../AGENT.md](../AGENT.md) first: "Our implementation", the
releases, the commands and the schema cheat-sheet. Use only `kb` commands.

## Order: facts first, then prose

1. **Facts** with `kb sql` over the fact tables (`pub_model.fusion_columns`,
   `pub_guides.hdl_attributes`, `pub_guides.stated_mappings`, `pub_guides.glossary`,
   `pub_guides.hdl_examples`). They are small, exact and carry a `section_id`.
2. **Prose** with `kb search`, narrowed with `--doc` (and `--area` when it helps).
3. **Read** the best one or two hits with `kb show` and copy the exact quote you cite.
   Do not open sections you will not use: every opened, uncited section counts as noise.

## Card lines: where to look

| Card line | Question | Look in, in this order |
|---|---|---|
| EBS meaning | what does the EBS column hold? | P5 glossary (`kb sql` on `pub_guides.glossary`), then `kb search "<2-3 words>" --doc p5-…` (try p5-e59057, p5-e59062, p5-e59055, p5-e59060), then P6 |
| Fusion holds it | which Fusion table and column? | P6 stated mappings, then P1 `fusion_columns` (read `comments`), `kb path`, P4 for concepts (assignment, grade, job) |
| HDL attribute | which HDL object and attribute loads it? | P3 `hdl_attributes`, then `hdl_examples` METADATA lines, then `kb search "<object> <attribute>" --doc p3-fahbo`; P2 for key rules |
| Extract reads | which extract block or database item reads it back? | P7: `kb search "<2 words>" --doc p7-fahex`. The Fusion DBI lists are not in the bank (blocked source): say not-found with where you looked |
| Back to EBS | how does the value change on the way back (keys, dates, codes, shape)? | P2 (source keys, date-effective rows), P6 (coexistence mappings), P4 (work relationship and assignment) |

## EBS prefix → area (default `--area`)

Start with the column's area; if nothing useful comes back, search again without `--area`.

| EBS table prefix | Application | Area |
|---|---|---|
| PER_ (people, assignments, addresses, jobs, grades, positions) | PER | core-hr |
| PER_PAY_PROPOSALS, PER_PAY_BASES | PER | compensation |
| PER_ABSENCE_ATTENDANCES, PER_ABSENCE_ATTENDANCE_TYPES | PER | absence |
| HR_ (organizations, locations) | PER | core-hr |
| PAY_ (elements, entries, payrolls, balances) | PAY | payroll |
| FF_ (fast formulas, database items) | PAY | payroll |
| BEN_ | BEN | benefits |
| OTA_ | OTA | learning |
| IRC_ | IRC | recruiting |
| SSP_ (statutory sick pay) | SSP | absence (payroll for payments) |
| PER_PERFORMANCE_, PER_COMPETENCE_, PER_QUALIFICATIONS | PER | talent |

The P1 owners behind each area: PER and HRC core-hr, PAY and FF payroll, BEN benefits,
CMP compensation, ANC absence, WLF learning, IRC recruiting, HRT/HRG/HRA talent.

## Search well

- **Few words.** Every word in `kb search` is required; 2–3 words find more than 6.
  Use a quoted phrase for an exact phrase: `kb search '"postal code"' --doc p3-fahbo`.
- **Narrow with `--doc`**: `p3-fahbo` for HDL objects, `p2-fahdl` for loading rules,
  `p7-fahex` for extracts, `p6-e20378` for coexistence, a `p5-e5905x` book for EBS meaning.
- **Read `fusion_columns.comments`.** A comment often names the parent table
  ("Foreign key to PER_EMAIL_ADDRESSES"). That is a stated fact, not an inference: cite the
  P1 page.
- **Find the Fusion table** by name pattern first:
  `kb sql "SELECT table_name, area, section_id FROM pub_model.fusion_tables WHERE table_name LIKE 'PER_EMAIL%' ORDER BY table_name"`.
- **HDL attributes:** `object` can be NULL (the page prints no discriminator), so also
  search by attribute and section:
  `kb sql "SELECT object, attribute, description, section_id, page FROM pub_guides.hdl_attributes WHERE attribute LIKE 'PostalCode%' ORDER BY section_id, page, method, position"`.
- **Examples are not definitions.** Rows of `hdl_attributes` with `value` set and
  `description` NULL come from "Example of …" tables: sample inputs. Say so if you use one.
- **METADATA lines** list an object's attributes in file order:
  `kb sql "SELECT section_id, line_text FROM pub_guides.hdl_examples WHERE object = 'PersonAddress' AND line_kind = 'METADATA' ORDER BY section_id, position"`.
- **Links between tables:** `kb path PER_ALL_ASSIGNMENTS_M PER_JOBS_F`.
- **Long sections:** `kb show SECTION_ID --page 2` for the next 8,000 characters.

## Trust order (who wins)

1. Internal facts (zone `internal`) for what our system does, when they exist.
2. Oracle's stated mapping or definition: P6 stated mappings, P3 attribute descriptions,
   P1 column comments, P5 glossary.
3. Facts you combine yourself (e.g. a P1 column whose name matches): label them
   "inferred" in the fact text, and still cite the sections they come from.

If two sources disagree, report both facts with their citations and say they disagree;
never pick one silently.

## Zones and "no internal confirmation"

- Every result names its zone. End each fact line with `[public]` or `[internal]` (INV-6a).
- AGENT.md ("Zones") says whether an internal database exists. If it holds nothing for
  the question, write `internal: no internal confirmation` (INV-6d).

## Releases (INV-7b)

Our Fusion release and EBS version are in AGENT.md's "Our implementation" (unconfirmed:
say so). P1–P4 and P7 are Oracle's latest Fusion books, P5 is EBS 12.2, P6 is Fusion
11.1.7 (older than ours). Name every difference in the answer's `release:` line, and say
"from P6, an older release" in a fact that rests on P6.

## Cite

- A citation is `section_id | "exact quote"`. Copy the quote from `kb show` output.
  Keep it short (3–15 words); long quotes break on line wraps.
- **The quote must state the fact itself**: the sentence, comment or grid row that says
  it. A bare name ("JOB_ID") only shows the name exists; it does not support a claim
  about meaning or mapping.
- P1 grid rows are shown with ` | ` between cells; quote the cells that state the fact
  (e.g. `JOB_ID | NUMBER |  | 18 |  | Foreign key to PER_JOBS_F.`), copied exactly.
- Check all citations once, at the end, in one batch (up to 50 per call): write
  `section_id<TAB>quote` lines to a scratch file outside the repository (e.g. in the
  system temp dir; never in the repository) with your file tool, and run
  `kb cite-check --file F`. Fix or drop any FAIL before you answer.

## Not found is an answer

When a card line has nothing after your budget, write
`- not-found: <what is missing>. looked: <the kb commands you ran>`. A not-found that
names where you looked is correct; a guess is not.
