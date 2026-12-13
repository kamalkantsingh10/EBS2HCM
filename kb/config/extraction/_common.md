# AI extraction: rules for every kind

You extract facts from one PDF page per job. Code checks every value you write against the
page text; a value that is not on the page fails, and the whole job is redone by a larger
model. So copy, never write.

1. Get each job with `python3 -m kb ai-queue --job <JOB_ID>` (run from the repository root).
   It prints the sections holding the page, the PLAIN TEXT of the page and its LAYOUT TEXT.
2. Copy every value character for character from the PLAIN TEXT: same spelling (keep the
   guide's typos, e.g. `CardSeqeunce`), same capitals, same punctuation and quotes. Where a
   value wraps over several lines, join the lines with one space. Never paraphrase, shorten,
   expand, translate, correct or add words. Never write a value that is not printed on this
   page (no inference from other pages, naming conventions or your own knowledge).
3. Use the LAYOUT TEXT only to see which cells sit on the same table row.
4. Ignore the running header (`Oracle Fusion Cloud HCM`, book and chapter titles at the top)
   and the page number or footer at the bottom.
5. `section_id`: copy one id from the "SECTIONS HOLDING PAGE" list: the section whose
   heading the table or text sits under (usually the last heading printed above it on the
   page, or the first listed section when no heading is printed above it). Its text must
   contain the row's key value.
6. Output: one JSON object per line (JSON Lines), no Markdown, no comments, no blank lines.
   Every line carries `"job_id"`. Do not write `page`, `tier`, `model`, `position` or
   `extracted_on`: `kb ai-collect` adds them. Use JSON `null` (or leave the field out) for a
   cell that is blank on the page; never write `""`.
7. A job with nothing to extract gets exactly one line: `{"job_id": "<JOB_ID>", "empty": true}`.
8. Rows in the order they are printed on the page. Write every job of your chunk; never
   skip a job.
