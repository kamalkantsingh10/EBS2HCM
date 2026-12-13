"""`kb ai-queue` and `kb ai-collect`: the extraction side of AD-8 (spend guard: chunked,
resumable, one run per tier).

- `kb ai-queue` lists the AI jobs of `ai-queue.jsonl` that have no merged output yet at
  their tier (by kind and tier, or as job ids); `--job ID` prints a job for an extractor:
  its prompt file, the sections holding the page, and the page's plain and layout text.
- `kb ai-collect` reads chunk outputs from knowledge/public/work/ai-out/*.jsonl, checks each
  line's shape and job, stamps tier, model id (kb/config/models.toml), page, position and
  date, fills a missing section_id, merges the lines into knowledge/public/extracted/ (sorted)
  and renames each chunk file to *.collected. A job already merged at that tier is never
  overwritten. It then previews the AD-8 row check for the jobs it merged; the next build is
  what loads rows and requeues failing jobs at the larger tier.

Neither command calls a model.
"""

from __future__ import annotations

import datetime as _dt
import json
import sqlite3
import urllib.parse
from pathlib import Path

from kb.build import ai_load
from kb.build import pdf_sections as pdfs
from kb.build.ai_jobs import KINDS, TIERS
from kb.build.guides import GUIDES
from kb.paths import (AI_OUT, DATABASES, EXTRACTION_PROMPTS, MODELS, PUBLIC_EXTRACTED, PUBLIC_RAW,
                      PUBLIC_WORK, REPO)

QUEUE = PUBLIC_WORK / "ai-queue.jsonl"
_BY_DOC = {g.doc_id: g for g in GUIDES}


class AiError(Exception):
    """Refused or invalid; printed on stderr with exit code 2."""


def _pdf(doc_id: str) -> Path:
    g = _BY_DOC[doc_id]
    return PUBLIC_RAW / g.folder / g.file


def _sections(doc_id: str, db: Path | None = None) -> dict[str, ai_load.SectionInfo]:
    db = Path(db or DATABASES["pub_guides"][0])
    if not db.exists():
        raise AiError(f"no guides database at {db}: run `python3 -m kb build --source guides`")
    con = sqlite3.connect("file:" + urllib.parse.quote(str(db.resolve())) + "?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT section_id, page_from, page_to, text, area FROM section_rows "
                           "WHERE doc_id = ? ORDER BY page_from, section_no", (doc_id,)).fetchall()
    finally:
        con.close()
    return {sid: ai_load.SectionInfo(sid, pf, pt, ai_load._cite_norm(text or ""), area, k)
            for k, (sid, pf, pt, text, area) in enumerate(rows)}


def _state(queue_path: Path, extracted_dir: Path) -> tuple[list[dict], list[dict], list[dict]]:
    """(queue, extracted lines, pending AI jobs)."""
    queue = ai_load.read_queue(queue_path)
    if not queue and not Path(queue_path).exists():
        raise AiError(f"no queue at {queue_path}: run `python3 -m kb build --source guides`")
    lines = ai_load.read_extracted(extracted_dir)
    return queue, lines, ai_load.pending(queue, lines)


# ------------------------------------------------------------------------------ ai-queue


def queue_summary(pending: list[dict], queue: list[dict]) -> str:
    out = ["Pending AI extraction jobs (no merged output yet at their tier):", ""]
    out.append(f"{'kind':<16} {'tier':<8} {'jobs':>6}")
    counts: dict[tuple[str, str], int] = {}
    for j in pending:
        counts[(j["kind"], j["tier"])] = counts.get((j["kind"], j["tier"]), 0) + 1
    for (k, t), n in sorted(counts.items(), key=lambda x: (KINDS.index(x[0][0]),
                                                           TIERS.index(x[0][1]))):
        out.append(f"{k:<16} {t:<8} {n:>6}")
    out.append(f"{'all':<16} {'':<8} {len(pending):>6}")
    other: dict[str, int] = {}
    for j in queue:
        if j["kind"] not in KINDS:
            other[j["kind"]] = other.get(j["kind"], 0) + 1
    if other:
        out.append("")
        out.append("Other queued jobs (not AI extraction kinds): "
                   + ", ".join(f"{k} {n}" for k, n in sorted(other.items())))
    out.append("")
    out.append("Next: kb ai-queue --list --kind K --tier T --limit 10; kb ai-queue --job ID")
    return "\n".join(out) + "\n"


def _previous_failures(job_id: str) -> list[dict]:
    """Failed rows of a job from the last guides build report (for the larger tier)."""
    from kb.build.report import entry_for
    from kb.paths import PUBLIC_INDEX
    path = PUBLIC_INDEX / "build-report.json"
    if not path.exists():
        return []
    entry = entry_for(json.loads(path.read_text(encoding="utf-8")), "public-guides.db") or {}
    return [f for f in (entry.get("ai_extraction") or {}).get("failed_rows", [])
            if f["job_id"] == job_id]


def job_text(job: dict, db: Path | None = None) -> str:
    page = job["page"]
    pdf = _pdf(job["doc_id"])
    secs = [s for s in _sections(job["doc_id"], db).values() if s.page_from <= page <= s.page_to]
    titles = {}
    if secs:
        db = Path(db or DATABASES["pub_guides"][0])
        con = sqlite3.connect("file:" + urllib.parse.quote(str(db.resolve())) + "?mode=ro",
                              uri=True)
        try:
            for s in secs:
                titles[s.section_id] = con.execute(
                    "SELECT heading_path FROM section_rows WHERE section_id = ?",
                    (s.section_id,)).fetchone()[0]
        finally:
            con.close()
    out = [f"=== JOB {job['job_id']}",
           f"kind: {job['kind']}; tier: {job['tier']}; document: {job['doc_id']} "
           f"({_BY_DOC[job['doc_id']].title}); page: {page}",
           f"why queued: {job['why']}",
           f"instructions: {(EXTRACTION_PROMPTS / (job['kind'] + '.md')).relative_to(REPO)}",
           ""]
    if job["tier"] != TIERS[0]:
        fails = _previous_failures(job["job_id"])
        out.append(f"--- PREVIOUS RUN (tier {TIERS[0]}) FAILED THE CODE CHECK; redo the whole job. "
                   "Rows that failed and why:")
        out.extend(f"row {f['position']} {f['key']!r}: {f['reason']}" for f in fails)
        out.append("A key name the section text does not hold as one string (a name wrapped "
                   "inside a table cell) cannot pass; copy it exactly as the plain text prints "
                   "it all the same.")
        out.append("")
    out.append(f"--- SECTIONS HOLDING PAGE {page} (choose section_id from these)")
    for s in sorted(secs, key=lambda s: s.order):
        out.append(f"{s.section_id} | pages {s.page_from}-{s.page_to} | {titles[s.section_id]}")
    out += ["", f"--- PLAIN TEXT OF PAGE {page} (copy every value from here)",
            pdfs.read_page(pdf, page).rstrip(),
            "", f"--- LAYOUT TEXT OF PAGE {page} (only to see which cells share a table row)",
            "\n".join(l.rstrip() for l in pdfs.read_page(pdf, page, layout=True).split("\n")
                      ).strip("\n"),
            f"=== END JOB {job['job_id']}", ""]
    return "\n".join(out) + "\n"


def ai_queue(job_ids: list[str] | None = None, kind: str | None = None, tier: str | None = None,
             list_ids: bool = False, limit: int | None = None,
             queue_path: Path = QUEUE, extracted_dir: Path = PUBLIC_EXTRACTED) -> str:
    queue, _lines, pend = _state(queue_path, extracted_dir)
    if job_ids:
        by_id = {j["job_id"]: j for j in queue if j["kind"] in KINDS}
        out = []
        for jid in job_ids:
            if jid not in by_id:
                raise AiError(f"no AI job {jid!r} in {queue_path}")
            out.append(job_text(by_id[jid]))
        return "".join(out)
    sel = [j for j in pend if (kind is None or j["kind"] == kind)
           and (tier is None or j["tier"] == tier)]
    if list_ids or kind or tier:
        sel = sel[:limit] if limit else sel
        return "".join(f"{j['job_id']}\t{j['tier']}\n" for j in sel)
    return queue_summary(pend, queue)


# ------------------------------------------------------------------------------ ai-collect


def ai_collect(files: list[Path] | None = None, tier: str = TIERS[0], date: str | None = None,
               queue_path: Path = QUEUE, extracted_dir: Path = PUBLIC_EXTRACTED,
               out_dir: Path = AI_OUT, models_path: Path = MODELS, db: Path | None = None,
               preview: bool = True) -> tuple[str, bool]:
    """Merge chunk outputs; returns (report text, every line accepted)."""
    if tier not in TIERS:
        raise AiError(f"--tier must be one of {list(TIERS)}")
    models = ai_load.load_models(models_path)
    model_id = models[tier]["model_id"]
    date = date or _dt.date.today().isoformat()
    queue, lines, pend = _state(queue_path, extracted_dir)
    pend_at = {j["job_id"]: j for j in pend if j["tier"] == tier}
    files = sorted(Path(f) for f in files) if files else sorted(Path(out_dir).glob("*.jsonl"))
    if not files:
        return f"no chunk files in {out_dir}\n", True
    report: list[str] = []
    summaries: list[str] = []
    new: dict[str, list[dict]] = {}
    rejected = 0
    bad_jobs: set[str] = set()  # pending jobs with a rejected line in this run: not merged
    secs_cache: dict[str, dict[str, ai_load.SectionInfo]] = {}
    for f in files:
        acc = rej = 0
        for n, raw in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not raw.strip():
                continue
            where = f"{f.name}:{n}"
            try:
                row = json.loads(raw)
            except ValueError as exc:
                report.append(f"REJECT {where}: not JSON ({exc})")
                rej += 1
                continue
            if not isinstance(row, dict):
                report.append(f"REJECT {where}: not a JSON object")
                rej += 1
                continue
            jid = row.get("job_id")
            job = pend_at.get(jid)
            if job is None:
                why = ("already merged at this tier" if any(
                    ln.get("job_id") == jid and ln.get("tier") == tier for ln in lines)
                    else f"not a pending job at tier {tier}")
                report.append(f"REJECT {where}: job {jid!r} {why}")
                rej += 1
                continue
            if isinstance(row.get("extra"), dict):
                row["extra"] = {k: v for k, v in row["extra"].items() if v is not None}
            problem = ai_load.shape_problem(job["kind"], row)
            if not problem and row.get("page") not in (None, job["page"]):
                problem = f"page {row['page']} is not the job's page {job['page']}"
            if not problem and row.get("tier") not in (None, tier):
                problem = f"tier {row['tier']!r}, collecting {tier}"
            if problem:
                report.append(f"REJECT {where}: {problem}")
                rej += 1
                bad_jobs.add(jid)
                continue
            if row.get("model") and row["model"] != model_id:
                report.append(f"NOTE {where}: model {row['model']!r} differs from models.toml "
                              f"{tier} = {model_id!r}; kept as reported")
            row = {k: v for k, v in row.items() if v is not None and k != "position"}
            row.update({"page": job["page"], "tier": tier, "extracted_on": row.get(
                "extracted_on", date), "model": row.get("model") or model_id})
            if not row.get("empty") and not row.get("section_id"):
                doc = job["doc_id"]
                if doc not in secs_cache:
                    secs_cache[doc] = _sections(doc, db)
                key = row[ai_load.KIND_SPECS[job["kind"]].key]
                sid = ai_load.default_section(list(secs_cache[doc].values()), job["page"], key)
                if sid:
                    row["section_id"] = sid
            new.setdefault(jid, []).append(row)
            acc += 1
        rejected += rej
        summaries.append(f"{f.name}: {acc} line(s) accepted, {rej} rejected")
    for jid in sorted(bad_jobs):
        new.pop(jid, None)
        report.append(f"NOT MERGED {jid}: a line was rejected; the job stays pending at tier "
                      f"{tier} (collect its corrected lines again)")
    merged: list[dict] = []
    for jid, rows in sorted(new.items(), key=lambda x: ai_load.line_sort_key(
            {"job_id": x[0], "tier": tier})):
        data = [r for r in rows if not r.get("empty")]
        if data:
            rows = data
        else:
            rows = [{"job_id": jid, "empty": True, "page": rows[0]["page"], "tier": tier,
                     "model": rows[0]["model"], "extracted_on": rows[0]["extracted_on"]}]
        for pos, r in enumerate(rows, 1):
            r["position"] = pos
        merged.extend(rows)
    if merged:
        ai_load.write_extracted(extracted_dir, lines + merged)
    for f in files:
        f.rename(f.with_name(f.name + ".collected"))
    report.append(f"merged {len(new)} job(s), {len(merged)} line(s) at tier {tier} into "
                  f"{Path(extracted_dir)}")
    if preview and new:
        report.extend(_preview(new, pend_at, merged, db))
    return "\n".join(summaries + report) + "\n", rejected == 0


def _preview(new: dict, pend_at: dict, merged: list[dict], db: Path | None) -> list[str]:
    """The AD-8 check on the jobs just merged (what the next build will decide)."""
    jobs = [pend_at[j] for j in sorted(new)]
    texts: dict[tuple[str, int], tuple[str, ...]] = {}

    def page_variants(doc: str, page: int) -> tuple[str, ...]:
        if (doc, page) not in texts:
            pdf = _pdf(doc)
            texts[(doc, page)] = ai_load.page_variants(pdfs.read_page(pdf, page),
                                                       pdfs.read_page(pdf, page, layout=True))
        return texts[(doc, page)]

    cache: dict[str, dict] = {}

    def sections(doc: str) -> dict:
        if doc not in cache:
            cache[doc] = _sections(doc, db)
        return cache[doc]

    results, _stale = ai_load.evaluate(jobs, merged, page_variants, sections)
    out = ["", "Check preview (the next build loads passing rows and requeues failing jobs):"]
    tally: dict[str, int] = {}
    for r in results:
        label = "requeue-larger" if r.status == "pending" else r.status
        tally[label] = tally.get(label, 0) + 1
        out.append(f"{label.upper():<15} {r.job['job_id']}: {len(r.rows)} row(s) pass, "
                   f"{len(r.failures)} fail")
        for f in r.failures:
            out.append(f"    row {f['position']} {f['key']!r}: {f['reason']}")
    out.append("preview: " + ", ".join(f"{k} {v}" for k, v in sorted(tally.items())))
    return out
