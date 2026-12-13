"""Single entry point: python3 -m kb <command>.

Commands so far: build (P1, guides, all), sql, show.
"""

from __future__ import annotations

import argparse
import sys


def _print_failures(entry: dict, index: str) -> None:
    for src in entry["sources"]:
        for f in src["failures"]:
            print(f"kb build: {f['source']} {f['file']} page {f['page']}: {f['reason']}",
                  file=sys.stderr)
    print(f"kb build: FAILED; previous database kept. See {index}/build-report.md",
          file=sys.stderr)


def _build_p1(args, raw_dir) -> int:
    from kb.build import build_p1  # build code only loaded for the build command

    try:
        report = build_p1(raw_dir=raw_dir, index_dir=args.index_dir, jobs=args.jobs)
    except ValueError as exc:  # e.g. an unknown area in kb/config/areas.toml
        print(f"kb build: {exc}", file=sys.stderr)
        return 2
    index = args.index_dir or "knowledge/public/index"
    src = report["sources"][0]
    c = src["counts"]
    print(f"P1: {c['total']:,} pages — loaded {c['loaded']:,}, audit-skipped "
          f"{c['audit_skipped']:,}, no-facts {c['no_facts']:,}, failed {c['failed']:,}")
    for chk in report["checks"]:
        print(f"  {'PASS' if chk['ok'] else 'FAIL'} {chk['name']}: {chk['detail']}")
    if report["status"] != "ok":
        _print_failures(report, index)
        return 1
    print(f"wrote {report['database']} ({report['database_bytes']:,} bytes); "
          f"report: {index}/build-report.md")
    return 0


def _build_guides(args, raw_dir) -> int:
    from kb.build import build_guides

    try:
        report = build_guides(raw_dir=raw_dir, index_dir=args.index_dir, work_dir=args.work_dir,
                              docs=args.doc)
    except ValueError as exc:
        print(f"kb build: {exc}", file=sys.stderr)
        return 2
    index = args.index_dir or "knowledge/public/index"
    for src in report["sources"]:
        c = src["counts"]
        print(f"{src['source']} {src['doc_id']}: {c['pdfinfo_pages']:,} pages — in sections "
              f"{c['in_sections']:,}, blank {c['blank']:,}, queued {c['queued']:,}; "
              f"{src['sections']:,} sections, {src['hdl_examples']:,} HDL lines"
              + (f"; FAILED ({len(src['failures'])})" if src["failures"] else ""))
    for chk in report["checks"]:
        print(f"  {'PASS' if chk['ok'] else 'FAIL'} {chk['name']}: {chk['detail']}")
    if report["status"] != "ok":
        _print_failures(report, index)
        return 1
    print(f"wrote {report['database']} ({report['database_bytes']:,} bytes); AI queue "
          f"{report['ai_queue']:,} jobs in {report['ai_queue_file']}; "
          f"report: {index}/build-report.md")
    return 0


def _cmd_build(args) -> int:
    source = args.source.lower()
    if args.zone != "public":
        print("kb build: only --zone public exists so far", file=sys.stderr)
        return 2
    if source not in ("p1", "guides", "all"):
        print("kb build: --source must be P1, guides or all", file=sys.stderr)
        return 2
    code = 0
    if source in ("p1", "all"):
        # --raw-dir: the P1 folder with --source P1, the public raw root otherwise
        raw = args.raw_dir
        if raw and source == "all":
            from pathlib import Path
            raw = str(Path(raw) / "oracle-hcm-tables-and-views")
        code = max(code, _build_p1(args, raw))
    if source in ("guides", "all"):
        code = max(code, _build_guides(args, args.raw_dir))
    return code


def _cmd_sql(args) -> int:
    from kb.query.sql import QueryError, format_blocks, format_tsv, run_sql, zone_label

    try:
        cols, rows, truncated = run_sql(args.query)
    except QueryError as exc:
        print(f"kb sql: {exc}", file=sys.stderr)
        return 2
    fmt = format_blocks if args.blocks else format_tsv
    sys.stdout.write(fmt(cols, rows, truncated, zones=zone_label()))
    return 0


def _cmd_show(args) -> int:
    from kb.query.show import show
    from kb.query.sql import QueryError

    try:
        sys.stdout.write(show(args.section_id, page=args.page))
    except QueryError as exc:
        print(f"kb show: {exc}", file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="kb", description="EBS2HCM knowledge bank")
    sub = p.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="build zone databases from raw files")
    b.add_argument("--zone", default="public", choices=["public", "internal"])
    b.add_argument("--source", default="all", type=str.lower,
                   choices=["p1", "guides", "all"],
                   help="P1 (public-fusion-model.db), guides (P2–P7, public-guides.db) "
                        "or all (default)")
    b.add_argument("--jobs", type=int, default=None, help="parser processes (default: up to 8)")
    b.add_argument("--raw-dir", default=None, help=argparse.SUPPRESS)    # tests: fixture source
    b.add_argument("--index-dir", default=None, help=argparse.SUPPRESS)  # tests: scratch output
    b.add_argument("--work-dir", default=None, help=argparse.SUPPRESS)   # tests: scratch queue
    b.add_argument("--doc", action="append", default=None, help=argparse.SUPPRESS)  # tests
    b.set_defaults(func=_cmd_build)

    s = sub.add_parser(
        "sql", help="read-only SQL over the zone databases (max 200 rows)",
        description="One read-only SELECT over pub_model (public-fusion-model.db) and any other "
                    "zone database present (pub_guides, int). End ORDER BY in an id for stable "
                    "output. Rows over 200 are cut with a 'truncated' line.")
    s.add_argument("query")
    s.add_argument("--blocks", action="store_true", help="one 'column: value' block per row")
    s.set_defaults(func=_cmd_sql)

    sh = sub.add_parser("show", help="show a section with its document, part number and release")
    sh.add_argument("section_id")
    sh.add_argument("--page", type=int, default=1, help="part N of a long section (8,000 chars each)")
    sh.set_defaults(func=_cmd_show)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
