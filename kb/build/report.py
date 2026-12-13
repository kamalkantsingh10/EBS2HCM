"""Build report (AD-11): build-report.json and build-report.md under the zone index folder.

The report holds one entry per database (`databases` list, in database-path order). A build
of one database replaces only its own entry and keeps the others from the existing JSON.
The report holds no timestamps (the build time lives in build_info only), so two
identical builds write identical reports.
"""

from __future__ import annotations

import json
from pathlib import Path


def _existing_entries(jpath: Path) -> list[dict]:
    if not jpath.exists():
        return []
    try:
        old = json.loads(jpath.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if isinstance(old, dict) and isinstance(old.get("databases"), list):
        return [e for e in old["databases"] if isinstance(e, dict) and "database" in e]
    if isinstance(old, dict) and "database" in old:  # single-database report (story 1.1)
        return [old]
    return []


def write_report(index_dir: Path, entry: dict) -> tuple[Path, Path]:
    """Write `entry` (one database) into the zone report, keeping the other entries."""
    index_dir.mkdir(parents=True, exist_ok=True)
    jpath = index_dir / "build-report.json"
    mpath = index_dir / "build-report.md"
    entries = [e for e in _existing_entries(jpath) if e["database"] != entry["database"]]
    entries.append(entry)
    entries.sort(key=lambda e: e["database"])
    report = {"zone": entry["zone"], "databases": entries}
    jpath.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    mpath.write_text(render_markdown(report), encoding="utf-8")
    return jpath, mpath


def entry_for(report: dict, db_name: str) -> dict | None:
    """The entry of database file `db_name` (e.g. public-guides.db) in a zone report."""
    for e in report.get("databases", []):
        if Path(e["database"]).name == db_name:
            return e
    return None


def _md_cell(value) -> str:
    return str("" if value is None else value).replace("|", "\\|").replace("\n", " ")


def render_markdown(report: dict) -> str:
    out = [f"# Build report — {report['zone']} zone", ""]
    for e in report["databases"]:
        out.append(f"- `{e['database']}`: **{e['status']}**")
    out.append("")
    for e in report["databases"]:
        out.extend(_render_entry(e))
    return "\n".join(out)


def _render_head(r: dict) -> list[str]:
    out = [f"## {Path(r['database']).name}", ""]
    out.append(f"- Status: **{r['status']}**")
    if r["status"] != "ok":
        out.append("- Database not replaced: the previous file, if any, is kept.")
    if r["status"] == "ok":
        out.append(f"- Database: `{r['database']}` ({r['database_bytes']:,} bytes, "
                   f"limit {r['max_bytes']:,})")
    else:
        out.append(f"- Database: `{r['database']}` (not written)")
        if r.get("rejected_build_bytes") is not None:
            out.append(f"- Rejected build size: {r['rejected_build_bytes']:,} bytes "
                       f"(limit {r['max_bytes']:,})")
    queue = f"- AI queue: {r.get('ai_queue', 0)} jobs"
    if r.get("ai_queue_by_kind"):
        queue += " (" + ", ".join(f"{k} {n:,}" for k, n in r["ai_queue_by_kind"].items()) + ")"
    if r.get("ai_queue_file"):
        queue += f" in `{r['ai_queue_file']}`"
    out.append(queue)
    out.append("")
    return out


def _render_checks(r: dict) -> list[str]:
    out = []
    if r.get("checks"):
        out.append("### Checks")
        out.append("")
        for c in r["checks"]:
            out.append(f"- {'PASS' if c['ok'] else 'FAIL'} — {c['name']}: {c['detail']}")
        out.append("")
    return out


def _render_failures(failures: list[dict], level: str = "###") -> list[str]:
    out = [f"{level} Failures ({len(failures)})", ""]
    if failures:
        out.append("| Source | File | Page | Reason |")
        out.append("|---|---|---|---|")
        for f in failures:
            out.append(f"| {f['source']} | {_md_cell(f['file'])} | {_md_cell(f['page'])} "
                       f"| {_md_cell(f['reason'])} |")
    else:
        out.append("None.")
    out.append("")
    return out


def _render_entry(r: dict) -> list[str]:
    if r["sources"] and "audit_skipped" in r["sources"][0].get("counts", {}):
        return _render_p1(r)
    return _render_guides(r)


def _render_guides(r: dict) -> list[str]:
    out = _render_head(r)
    out.append("### Pages per PDF")
    out.append("")
    out.append("| Source | Document | File | In sections | Blank | Queued | Total | pdfinfo "
               "| Sections | HDL lines | Heading not found |")
    out.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    tot = {"in_sections": 0, "blank": 0, "queued": 0, "total": 0, "pdfinfo_pages": 0}
    for s in r["sources"]:
        c = s["counts"]
        for k in tot:
            tot[k] += c[k]
        out.append(f"| {s['source']} | {s['doc_id']} | {_md_cell(Path(s['raw']).name)} "
                   f"| {c['in_sections']:,} | {c['blank']:,} | {c['queued']:,} "
                   f"| {c['total']:,} | {c['pdfinfo_pages']:,} | {s['sections']:,} "
                   f"| {s['hdl_examples']:,} | {s['section_start_jobs']:,} |")
    out.append(f"| **all** | | | **{tot['in_sections']:,}** | **{tot['blank']:,}** "
               f"| **{tot['queued']:,}** | **{tot['total']:,}** | **{tot['pdfinfo_pages']:,}** "
               f"| | | |")
    out.append("")
    out.append("Each physical page is counted once: queued (whole page sent to the AI queue), "
               "else blank (no text once running headers and footers are dropped), else in "
               "sections. *Heading not found*: sections that start at the page top, each with "
               "a `section-start` job in the AI queue.")
    out.append("")
    if r.get("rows"):
        out.append("| Table | Rows |")
        out.append("|---|---:|")
        for t, n in r["rows"].items():
            out.append(f"| {t} | {n:,} |")
        out.append("")
    out.append("### Documents")
    out.append("")
    out.append("| Doc id | Title | Part number | Release |")
    out.append("|---|---|---|---|")
    for s in r["sources"]:
        out.append(f"| {s['doc_id']} | {_md_cell(s['title'])} | {s['part_number']} "
                   f"| {s['release']} |")
    out.append("")
    out.extend(_render_failures([f for s in r["sources"] for f in s["failures"]]))
    notes = [(s["doc_id"], n) for s in r["sources"] for n in s.get("notes", [])]
    if notes:
        out.append("### Notes")
        out.append("")
        for d, n in notes:
            out.append(f"- {d}: {n}")
        out.append("")
    out.extend(_render_checks(r))
    return out


def _render_p1(r: dict) -> list[str]:
    out = _render_head(r)
    for src in r["sources"]:
        c = src["counts"]
        out.append(f"### {src['source']} — {src['title']} ({src['doc_id']})")
        out.append("")
        out.append(f"Raw folder: `{src['raw']}`. Part number {src.get('part_number') or '?'}, "
                   f"release {src.get('release') or '?'}.")
        out.append("")
        out.append("| Outcome | Pages |")
        out.append("|---|---:|")
        for key in ("loaded", "audit_skipped", "no_facts", "failed"):
            out.append(f"| {key.replace('_', '-')} | {c[key]:,} |")
        out.append(f"| **total** | **{c['total']:,}** |")
        out.append(f"| expected (pages.txt) | {c['expected']:,} |")
        out.append("")
        if src.get("rows"):
            out.append("| Table | Rows |")
            out.append("|---|---:|")
            for t, n in src["rows"].items():
                out.append(f"| {t} | {n:,} |")
            out.append("")
        out.extend(_render_failures(src["failures"], "####"))
        out.append(f"#### No facts ({len(src['no_facts'])})")
        out.append("")
        for n in src["no_facts"]:
            out.append(f"- `{n['page']}` — {n['title']}: no facts")
        out.append("")
        out.append(f"#### Audit tables skipped ({len(src['audit_skipped'])})")
        out.append("")
        out.append("| Page | Audit table | Base twin |")
        out.append("|---|---|---|")
        for a in src["audit_skipped"]:
            out.append(f"| {a['page']} | {_md_cell(a['title'])} | {_md_cell(a['twin'])} |")
        out.append("")
        if src.get("notes"):
            out.append("#### Notes")
            out.append("")
            for n in src["notes"]:
                out.append(f"- {n}")
            out.append("")
    out.extend(_render_checks(r))
    return out
