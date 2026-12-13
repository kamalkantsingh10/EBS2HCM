"""Single entry point: python3 -m kb <command>.

Commands: build (P1, guides, all), ai-queue and ai-collect (AI extraction, AD-8; no model is
called by any command), and the read-only query side: search, show, sql, path,
cite-check. Every query command opens the databases through kb.query.sql.connect() (read-only),
has a fixed output limit and names the zone of every result (AD-7).

guide is not a query command: it writes knowledge/guide/ (AGENT.md and one source card per
public source, from sources.md, our-implementation.toml and database counts; AD-13). It reads
the databases read-only and exits 2, writing nothing, when an input is missing or a file is too
large.

Exit codes of the query commands: 0 ok, 1 not found or a failed check, 2 refused or invalid.
"""

from __future__ import annotations

import argparse
import sys


# = kb.build.ai_jobs.KINDS (tests check); kept here so query commands do not load build code.
AI_KINDS = ("p3-attributes", "p6-mappings", "table-column", "glossary")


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
                              docs=args.doc, extracted_dir=args.extracted_dir)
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
    ai = report.get("ai_extraction")
    if ai:
        print("AI extraction: " + "; ".join(
            f"{k} {c['jobs']} jobs (loaded {c['loaded']}, empty {c['empty']}, failed "
            f"{c['failed']}, pending {c['pending']}; {c['rows']} rows)"
            for k, c in ai["by_kind"].items()))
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
        return 1 if str(exc).startswith("no section ") else 2  # 2: refused or invalid
    return 0


def _cmd_search(args) -> int:
    from kb.query.search import search
    from kb.query.sql import QueryError

    try:
        sys.stdout.write(search(args.query, area=args.area, doc=args.doc, page=args.page,
                                raw=args.fts))
    except QueryError as exc:
        print(f"kb search: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_path(args) -> int:
    from kb.query.path import NoPath, path
    from kb.query.sql import QueryError

    try:
        sys.stdout.write(path(args.node_a, args.node_b))
    except NoPath as exc:
        print(str(exc))
        return 1
    except QueryError as exc:
        print(f"kb path: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_cite_check(args) -> int:
    from kb.query.cite import check, parse_lines
    from kb.query.sql import QueryError

    try:
        if args.section_id is not None:
            if args.file is not None:
                raise QueryError("refused: give a section_id or --file, not both")
            citations = [(args.section_id, args.quote or "")]
        elif args.file is not None:
            try:
                with open(args.file, encoding="utf-8") as f:
                    citations = parse_lines(f.read())
            except OSError as exc:
                raise QueryError(f"refused: cannot read --file: {exc}") from None
        else:
            citations = parse_lines(sys.stdin.read())
        out, ok = check(citations)
    except QueryError as exc:
        print(f"kb cite-check: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(out)
    return 0 if ok else 1


def _cmd_guide(args) -> int:
    from pathlib import Path

    from kb.guide import GUIDE, SOURCES_MD, GuideError, generate

    try:
        written = generate(guide_dir=Path(args.guide_dir) if args.guide_dir else GUIDE,
                           sources_md=Path(args.sources_md) if args.sources_md else SOURCES_MD)
    except GuideError as exc:
        print(f"kb guide: {exc}", file=sys.stderr)
        return 2
    for path, n in written:
        print(f"wrote {path} ({n:,} characters)")
    return 0


def _cmd_ai_queue(args) -> int:
    from kb.build.ai_cli import AiError, ai_queue

    try:
        sys.stdout.write(ai_queue(job_ids=args.job, kind=args.kind, tier=args.tier,
                                  list_ids=args.list, limit=args.limit))
    except (AiError, ValueError) as exc:
        print(f"kb ai-queue: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_ai_collect(args) -> int:
    from pathlib import Path

    from kb.build.ai_cli import AiError, ai_collect

    try:
        out, ok = ai_collect(files=[Path(f) for f in args.files] or None, tier=args.tier,
                             date=args.date, preview=not args.no_preview)
    except (AiError, ValueError, OSError) as exc:
        print(f"kb ai-collect: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(out)
    return 0 if ok else 1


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
    b.add_argument("--extracted-dir", default=None, help=argparse.SUPPRESS)  # tests
    b.set_defaults(func=_cmd_build)

    aq = sub.add_parser(
        "ai-queue", help="pending AI extraction jobs (by kind and tier, ids, or one job's page)",
        description="AI extraction jobs of knowledge/public/work/ai-queue.jsonl without merged "
                    "output at their tier (AD-8). No option: counts by kind and tier. --list "
                    "(or --kind/--tier): job ids. --job ID: the job with its instructions file, "
                    "the sections holding its page, and the page's plain and layout text.")
    aq.add_argument("--job", action="append", default=None, help="print this job (repeatable)")
    aq.add_argument("--kind", default=None, choices=AI_KINDS)
    aq.add_argument("--tier", default=None, choices=["haiku", "larger"])
    aq.add_argument("--list", action="store_true", help="list pending job ids")
    aq.add_argument("--limit", type=int, default=None, help="at most N job ids")
    aq.set_defaults(func=_cmd_ai_queue)

    ac = sub.add_parser(
        "ai-collect", help="check chunk outputs and merge them into knowledge/public/extracted/",
        description="Reads knowledge/public/work/ai-out/*.jsonl (or the files given), checks "
                    "each line (pending job at --tier, fields of its kind), stamps tier, model "
                    "id (kb/config/models.toml), page, position and date, merges into "
                    "knowledge/public/extracted/<doc_id>/<kind>.jsonl and renames each chunk "
                    "file to *.collected. Merged jobs are never overwritten. Prints a preview "
                    "of the row checks the next build applies. Exit 1 if a line was rejected.")
    ac.add_argument("files", nargs="*", default=[])
    ac.add_argument("--tier", default="haiku", choices=["haiku", "larger"])
    ac.add_argument("--date", default=None, help="extracted_on (default: today)")
    ac.add_argument("--no-preview", action="store_true", help="skip the check preview")
    ac.set_defaults(func=_cmd_ai_collect)

    se = sub.add_parser(
        "search", help="prose search over every section (max 10 hits, snippets ≤ 300 chars)",
        description="FTS5 search over the sections of every zone database. Default input: words "
                    "and \"quoted phrases\", all required. At most 10 hits per call (--page N for "
                    "more), each with section_id, zone, area, document, pages, heading and a "
                    "snippet of at most 300 characters. Each database is ranked by bm25 then "
                    "section_id; the databases' lists are interleaved by rank.")
    se.add_argument("query")
    se.add_argument("--fts", action="store_true",
                    help="pass the query through as an FTS5 expression (NEAR, OR, prefix*)")
    se.add_argument("--area", default=None, help="only sections of this area (AD-10)")
    se.add_argument("--doc", default=None, help="only sections of this document (e.g. p2-fahdl)")
    se.add_argument("--page", type=int, default=1, help="hits 10(N-1)+1 to 10N")
    se.set_defaults(func=_cmd_search)

    sh = sub.add_parser("show", help="show a section with its document, part number and release")
    sh.add_argument("section_id")
    sh.add_argument("--page", type=int, default=1, help="part N of a long section (8,000 chars each)")
    sh.set_defaults(func=_cmd_show)

    s = sub.add_parser(
        "sql", help="read-only SQL over the zone databases (max 200 rows, 48,000 chars)",
        description="One read-only SELECT over pub_model (public-fusion-model.db) and any other "
                    "zone database present (pub_guides, int). End ORDER BY in an id for stable "
                    "output. Limits: 200 rows; each cell 1,000 characters (longer cells end in "
                    "'…[+N chars; read it with kb show]'); the whole output 48,000 characters. "
                    "Output past a limit ends with a 'truncated' line.")
    s.add_argument("query")
    s.add_argument("--blocks", action="store_true", help="one 'column: value' block per row")
    s.set_defaults(func=_cmd_sql)

    pa = sub.add_parser(
        "path", help="one shortest path between two nodes over edges (max 6 hops)",
        description="One shortest path (at most 6 hops) between two nodes, walking edges in "
                    "either direction; each hop gives src, dst, kind, stored direction, detail, "
                    "section_id and zone. Nodes: a node id (fusion:table:PER_ALL_PEOPLE_F), a "
                    "table name or TABLE.COLUMN. Exit 1 when there is no path within 6 hops.")
    pa.add_argument("node_a")
    pa.add_argument("node_b")
    pa.set_defaults(func=_cmd_path)

    c = sub.add_parser(
        "cite-check", help="check citations: section exists and quote is in it (max 50)",
        description="Checks citations (AD-6): kb cite-check <section_id> [quote], or one "
                    "'section_id<TAB>quote' per line from --file F or stdin. Whitespace is "
                    "collapsed and curly quotes folded before matching. At most 50 citations "
                    "per call. One PASS/FAIL line per citation in input order; exit 1 if any "
                    "fails.")
    c.add_argument("section_id", nargs="?", default=None)
    c.add_argument("quote", nargs="?", default=None)
    c.add_argument("--file", default=None, help="citations, one 'section_id<TAB>quote' per line")
    c.set_defaults(func=_cmd_cite_check)

    g = sub.add_parser(
        "guide", help="write knowledge/guide/AGENT.md and one source card per public source",
        description="Generates knowledge/guide/AGENT.md (the 'Our implementation' block from "
                    "our-implementation.toml first, then each public source's release, the "
                    "commands and limits, a schema cheat-sheet and the answer format) and "
                    "knowledge/guide/sources/<id>.md from sources.md plus database counts "
                    "(AD-13). Byte-identical on rerun. Checks sizes (AGENT.md 24,000, cards "
                    "6,000, recipes 8,000 characters); on any error writes nothing, exit 2.")
    g.add_argument("--guide-dir", default=None, help=argparse.SUPPRESS)   # tests: scratch output
    g.add_argument("--sources-md", default=None, help=argparse.SUPPRESS)  # tests: fixture list
    g.set_defaults(func=_cmd_guide)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
