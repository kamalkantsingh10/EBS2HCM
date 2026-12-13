"""Build report (AD-11): build-report.json and build-report.md under the zone index folder.

The report holds no timestamps (the build time lives in build_info only), so two
identical builds write identical reports.
"""

from __future__ import annotations

import json
from pathlib import Path


def write_report(index_dir: Path, report: dict) -> tuple[Path, Path]:
    index_dir.mkdir(parents=True, exist_ok=True)
    jpath = index_dir / "build-report.json"
    mpath = index_dir / "build-report.md"
    jpath.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    mpath.write_text(render_markdown(report), encoding="utf-8")
    return jpath, mpath


def _md_cell(value) -> str:
    return str("" if value is None else value).replace("|", "\\|").replace("\n", " ")


def render_markdown(r: dict) -> str:
    out = [f"# Build report — {r['zone']} zone", ""]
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
    out.append(f"- AI queue: {r.get('ai_queue', 0)} jobs")
    out.append("")
    for src in r["sources"]:
        c = src["counts"]
        out.append(f"## {src['source']} — {src['title']} ({src['doc_id']})")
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
        out.append(f"### Failures ({len(src['failures'])})")
        out.append("")
        if src["failures"]:
            out.append("| Source | File | Page | Reason |")
            out.append("|---|---|---|---|")
            for f in src["failures"]:
                out.append(f"| {f['source']} | {_md_cell(f['file'])} | {_md_cell(f['page'])} "
                           f"| {_md_cell(f['reason'])} |")
        else:
            out.append("None.")
        out.append("")
        out.append(f"### No facts ({len(src['no_facts'])})")
        out.append("")
        for n in src["no_facts"]:
            out.append(f"- `{n['page']}` — {n['title']}: no facts")
        out.append("")
        out.append(f"### Audit tables skipped ({len(src['audit_skipped'])})")
        out.append("")
        out.append("| Page | Audit table | Base twin |")
        out.append("|---|---|---|")
        for a in src["audit_skipped"]:
            out.append(f"| {a['page']} | {_md_cell(a['title'])} | {_md_cell(a['twin'])} |")
        out.append("")
        if src.get("notes"):
            out.append("### Notes")
            out.append("")
            for n in src["notes"]:
                out.append(f"- {n}")
            out.append("")
    if r.get("checks"):
        out.append("## Checks")
        out.append("")
        for c in r["checks"]:
            out.append(f"- {'PASS' if c['ok'] else 'FAIL'} — {c['name']}: {c['detail']}")
        out.append("")
    return "\n".join(out)
