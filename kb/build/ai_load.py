"""AI extraction contract (AD-8): frozen rows in, checked rows out.

Extracted files: knowledge/public/extracted/<doc_id>/<kind>.jsonl, one JSON object per line,
sorted by (doc_id, page, kind, tier, position), keys sorted. A row line:

    {"job_id": "p3-fahbo:409:p3-attributes", "section_id": "p3-fahbo#…", "page": 409,
     "position": 1, "tier": "haiku", "model": "<model id>", "extracted_on": "2026-12-13",
     <the kind's fields>}

An empty job (nothing to extract on the page) is one line with "empty": true and no fields.
Files are written only by `kb ai-collect`; they are committed and never regenerated unless
the source PDF changes.

Row check (AD-8), run by the build on every row:
- a value ending in `_ , ( - /` must be a whole plain-mode cell (not cut where the cell
  wraps); a P3 description must not start with a lower-case letter (cut at its start);
- every field value (and every value of `extra`) is found, whitespace collapsed and quotes,
  dashes and no-break spaces folded, in the page's `pdftotext` text: plain mode, layout
  mode, or plain mode with line-end hyphens joined;
- `section_id` names a section of the same document whose page range holds the page and
  whose stored text holds the row's key name (so `kb cite-check '<section_id>' '<key>'`
  passes);
- the row has a model id.

Job outcome: the output of the highest tier present counts. No output: `pending` (haiku).
All rows pass: `loaded` (or `empty`). A failing row at haiku: the job is `pending` at the
`larger` tier (passing rows still load). A failing row at larger: the job is `failed` and
its failing rows are listed in the build report; it is not retried (one run per tier).
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from kb.build import pdf_sections as pdfs
from kb.build.ai_jobs import KINDS, TIERS

META = ("job_id", "section_id", "page", "position", "tier", "model", "extracted_on", "empty")


@dataclass(frozen=True)
class Kind:
    table: str
    key: str  # the row's key name: must be in the cited section's text
    fields: tuple[str, ...]  # text fields, each checked against the page
    required: tuple[str, ...]
    extra: bool = False  # may carry `extra` (column header -> cell)
    mapping_kind: str | None = None  # stated_mappings.kind


KIND_SPECS: dict[str, Kind] = {
    "p3-attributes": Kind("hdl_attributes", "attribute",
                          ("object", "attribute", "alt_user_keys", "description", "value"),
                          ("attribute",), extra=True),
    "p6-mappings": Kind("stated_mappings", "name", ("name", "description"), ("name",),
                        extra=True, mapping_kind="table"),
    "table-column": Kind("stated_mappings", "name", ("name", "quote"), ("name", "quote"),
                         mapping_kind="statement"),
    "glossary": Kind("glossary", "term", ("term", "definition"), ("term", "definition")),
}
assert set(KIND_SPECS) == set(KINDS)


def load_models(path: Path) -> dict[str, dict]:
    """kb/config/models.toml: tier -> {agent_model, model_id}."""
    cfg = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    tiers = cfg.get("tiers", {})
    bad = sorted(set(tiers) ^ set(TIERS))
    if bad:
        raise ValueError(f"models.toml: tiers must be exactly {list(TIERS)}; check {bad}")
    for t, v in tiers.items():
        if not v.get("model_id"):
            raise ValueError(f"models.toml: tier {t} has no model_id")
    return tiers


# ------------------------------------------------------------------------------ files


def parse_job_id(jid: str) -> tuple[str, int, str]:
    doc, page, kind = jid.split(":")
    return doc, int(page), kind


def line_sort_key(row: dict) -> tuple:
    doc, page, kind = parse_job_id(row["job_id"])
    return (doc, page, kind, TIERS.index(row["tier"]), row.get("position", 0))


def extracted_path(extracted_dir: Path, doc_id: str, kind: str) -> Path:
    return Path(extracted_dir) / doc_id / f"{kind}.jsonl"


def read_extracted(extracted_dir: Path) -> list[dict]:
    """Every line of every extracted file (sorted input order, AD-9)."""
    rows: list[dict] = []
    base = Path(extracted_dir)
    if not base.exists():
        return rows
    for f in sorted(base.glob("*/*.jsonl")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except ValueError as exc:
                    raise ValueError(f"{f}: line {n}: not JSON: {exc}") from None
    return rows


def write_extracted(extracted_dir: Path, rows: list[dict]) -> list[Path]:
    """Write rows into their <doc_id>/<kind>.jsonl files, sorted; returns files written."""
    by_file: dict[Path, list[dict]] = {}
    for r in rows:
        doc, _page, kind = parse_job_id(r["job_id"])
        by_file.setdefault(extracted_path(extracted_dir, doc, kind), []).append(r)
    for path, rs in by_file.items():
        rs.sort(key=line_sort_key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".jsonl.tmp")
        tmp.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n"
                               for r in rs), encoding="utf-8")
        tmp.replace(path)
    return sorted(by_file)


# ------------------------------------------------------------------------------ checks


def page_variants(plain: str, layout: str) -> tuple[str, ...]:
    """Normalised texts a value may be found in (AD-8), then the page's plain-mode blocks
    (a table cell is one block there: text between blank lines), joined by NUL."""
    cells = "\0".join(pdfs.norm(b) for b in re.split(r"\n\s*\n", plain) if b.strip())
    return (pdfs.norm(plain), pdfs.norm(layout), pdfs.norm(re.sub(r"-\n\s*", "-", plain)),
            "\0" + cells + "\0")


# A value ending like this was cut inside a wrapped cell unless it is a whole cell.
_CUT_END = ("_", ",", "(", "-", "/")


def _cite_norm(text: str) -> str:
    from kb.query.cite import normalise
    return normalise(text)


@dataclass
class SectionInfo:
    section_id: str
    page_from: int
    page_to: int
    text: str  # cite-check normalised
    area: str | None
    order: int  # document order


def row_values(kind: str, row: dict) -> list[tuple[str, str]]:
    """(field label, value) of every text value the row states."""
    spec = KIND_SPECS[kind]
    out = [(f, row[f]) for f in spec.fields if isinstance(row.get(f), str) and row[f].strip()]
    if spec.extra and isinstance(row.get("extra"), dict):
        for k, v in sorted(row["extra"].items()):
            if isinstance(k, str) and k.strip():
                out.append(("extra column name", k))
            if isinstance(v, str) and v.strip():
                out.append((f"extra[{k}]", v))
    return out


def shape_problem(kind: str, row: dict) -> str | None:
    """A reason the line is not a well-formed row of `kind` (None when it is)."""
    spec = KIND_SPECS[kind]
    allowed = set(META) | set(spec.fields) | ({"extra"} if spec.extra else set())
    unknown = sorted(set(row) - allowed)
    if unknown:
        return f"unknown field(s) {unknown}"
    if row.get("empty"):
        extra = [f for f in spec.fields if row.get(f)] + (["extra"] if row.get("extra") else [])
        return f"empty line with field(s) {extra}" if extra else None
    for f in spec.fields:
        if row.get(f) is not None and not isinstance(row[f], str):
            return f"{f} is not text"
    for f in spec.required:
        if not isinstance(row.get(f), str) or not row[f].strip():
            return f"{f} missing"
    if "extra" in row and row["extra"] is not None:
        if not isinstance(row["extra"], dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in row["extra"].items()):
            return "extra is not an object of text values"
    return None


def candidate_sections(sections: list[SectionInfo], page: int, key: str) -> list[SectionInfo]:
    k = _cite_norm(key)
    return [s for s in sections if s.page_from <= page <= s.page_to and k in s.text]


def default_section(sections: list[SectionInfo], page: int, key: str) -> str | None:
    """Section for a row given without one: among the sections holding the page and the key,
    the one starting closest before the page (then the later one in document order)."""
    c = candidate_sections(sections, page, key)
    if not c:
        return None
    return max(c, key=lambda s: (s.page_from, s.order)).section_id


def check_row(kind: str, row: dict, page: int, variants: tuple[str, ...],
              sections: dict[str, SectionInfo]) -> str | None:
    """None when the row passes the AD-8 check, else the reason."""
    problem = shape_problem(kind, row)
    if problem:
        return problem
    if not row.get("model"):
        return "no model id"
    if row.get("page") != page:
        return f"page {row.get('page')} is not the job's page {page}"
    for label, value in row_values(kind, row):
        if pdfs.norm(value) not in variants[0] and pdfs.norm(value) not in variants[1] \
                and pdfs.norm(value) not in variants[2]:
            return f"{label} not on page {page}: {value[:80]!r}"
        v = pdfs.norm(value)
        if v.endswith(_CUT_END) and len(variants) > 3 and f"\0{v}\0" not in variants[3]:
            return f"{label} stops inside a table cell on page {page}: {value[:80]!r}"
    desc = row.get("description")
    if kind == "p3-attributes" and isinstance(desc, str) and desc.strip()[:1].islower():
        return f"description starts inside a table cell on page {page}: {desc[:80]!r}"
    sid = row.get("section_id")
    s = sections.get(sid) if sid else None
    if s is None:
        return f"section {sid!r} not in this document"
    if not s.page_from <= page <= s.page_to:
        return f"section {sid} (pages {s.page_from}-{s.page_to}) does not hold page {page}"
    key = row[KIND_SPECS[kind].key]
    if _cite_norm(key) not in s.text:
        return f"{KIND_SPECS[kind].key} {key!r} not in the text of section {sid}"
    return None


# ------------------------------------------------------------------------------ outcomes


@dataclass
class JobResult:
    job: dict
    status: str  # loaded | empty | failed | pending
    tier: str  # tier of the output that counted, or the tier the job is pending at
    rows: list[dict]  # passing rows (with position)
    failures: list[dict]  # {position, key, reason}


def evaluate(jobs: list[dict], lines: list[dict],
             pages: Callable[[str, int], tuple[str, ...]],
             sections: Callable[[str], dict[str, SectionInfo]]) -> tuple[list[JobResult], list[dict]]:
    """Check the extracted lines of every AI job. Returns (results in job order, stale lines:
    lines whose job_id is not a current job)."""
    by_job: dict[str, dict[str, list[dict]]] = {}
    for ln in lines:
        by_job.setdefault(ln.get("job_id", ""), {}).setdefault(ln.get("tier", ""), []).append(ln)
    known = {j["job_id"] for j in jobs}
    stale = [ln for ln in lines if ln.get("job_id") not in known]
    results = []
    for j in jobs:
        outs = by_job.get(j["job_id"], {})
        tier = next((t for t in reversed(TIERS) if outs.get(t)), None)
        if tier is None:
            results.append(JobResult(j, "pending", TIERS[0], [], []))
            continue
        out = sorted(outs[tier], key=lambda r: r.get("position", 0))
        rows = [r for r in out if not r.get("empty")]
        if not rows:
            results.append(JobResult(j, "empty", tier, [], []))
            continue
        variants = pages(j["doc_id"], j["page"])
        secs = sections(j["doc_id"])
        ok, bad = [], []
        for r in rows:
            reason = check_row(j["kind"], r, j["page"], variants, secs)
            if reason is None:
                ok.append(r)
            else:
                key = r.get(KIND_SPECS[j["kind"]].key)
                bad.append({"position": r.get("position"), "key": key, "reason": reason})
        if not bad:
            results.append(JobResult(j, "loaded", tier, ok, []))
        elif tier == TIERS[0]:
            results.append(JobResult(j, "pending", TIERS[1], ok, bad))
        else:
            results.append(JobResult(j, "failed", tier, ok, bad))
    return results, stale


def db_rows(kind: str, rows: list[dict], area_of: dict[str, str]) -> list[tuple]:
    """Rows for the kind's table (ai-parsed), positions renumbered 1.. in row order."""
    spec = KIND_SPECS[kind]
    out = []
    for n, r in enumerate(sorted(rows, key=lambda r: r.get("position", 0)), 1):
        extra = r.get("extra") or None
        extra = json.dumps(extra, sort_keys=True, ensure_ascii=False) if extra else None
        sid = r["section_id"]
        if spec.table == "hdl_attributes":
            out.append((sid, r["page"], n, r.get("object") or None, r["attribute"],
                        r.get("alt_user_keys") or None, r.get("description") or None,
                        r.get("value") or None, extra, "ai-parsed", "public", area_of[sid],
                        r["model"]))
        elif spec.table == "stated_mappings":
            out.append((sid, r["page"], n, spec.mapping_kind, r["name"],
                        r.get("description") or None, r.get("quote") or None, extra,
                        "ai-parsed", "public", area_of[sid], r["model"]))
        else:
            out.append((sid, r["page"], n, r["term"], r["definition"], "ai-parsed", "public",
                        area_of[sid], r["model"]))
    return out


# ------------------------------------------------------------------------------ queue side


def read_queue(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines()
            if l.strip()]


def done_keys(lines: list[dict]) -> set[tuple[str, str]]:
    """(job_id, tier) pairs with merged output."""
    return {(ln["job_id"], ln["tier"]) for ln in lines if "job_id" in ln and "tier" in ln}


def pending(queue: list[dict], lines: list[dict]) -> list[dict]:
    """AI jobs of the queue still without merged output at their tier."""
    done = done_keys(lines)
    return [j for j in queue if j["kind"] in KIND_SPECS and (j["job_id"], j["tier"]) not in done]
