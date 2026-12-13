"""Build pipeline: raw files -> zone databases (AD-2, AD-3, AD-11).

The database is written under a temporary name and renamed into place only after
every check passes; a failed build leaves the previous database untouched.
"""

from __future__ import annotations

import datetime as _dt
import os
import platform
import sqlite3
from pathlib import Path

from kb.paths import REPO, SCHEMA, PUBLIC_INDEX, PUBLIC_RAW
from kb.build import p1_tables_views as p1
from kb.build.report import write_report

MAX_DB_BYTES = 45_000_000  # INV-5 / AD-3: 45 MB per database
FUSION_DB_NAME = "public-fusion-model.db"
COUNTED = ("documents", "sections", "nodes", "edges", "fusion_tables", "fusion_columns",
           "fusion_keys", "fusion_indexes", "fusion_view_sql")
FACT_TABLES = ("fusion_tables", "fusion_columns", "fusion_keys", "fusion_indexes", "fusion_view_sql")


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO))
    except ValueError:
        return str(path)


def create_db(path: Path) -> sqlite3.Connection:
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))
    return con


def run_checks(con: sqlite3.Connection) -> list[dict]:
    """Database checks run before the rename (AD-2)."""
    checks = []
    integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
    checks.append({"name": "integrity_check", "ok": integrity == "ok", "detail": integrity})
    union = " UNION ALL ".join(f"SELECT section_id, method, zone FROM {t}" for t in FACT_TABLES)
    bad_meta = con.execute(
        f"SELECT count(*) FROM ({union}) WHERE method <> 'parsed' OR zone <> 'public'"
    ).fetchone()[0]
    checks.append({"name": "method/zone on fact rows", "ok": bad_meta == 0,
                   "detail": f"{bad_meta} row(s) not parsed/public"})
    orphans = con.execute(
        f"SELECT count(*) FROM ({union} UNION ALL SELECT section_id, method, zone FROM edge_rows"
        f" UNION ALL SELECT section_id, method, zone FROM node_rows) f"
        f" WHERE NOT EXISTS (SELECT 1 FROM section_rows s WHERE s.section_id = f.section_id)"
    ).fetchone()[0]
    checks.append({"name": "every fact row cites a section", "ok": orphans == 0,
                   "detail": f"{orphans} row(s) with an unknown section_id"})
    orphan_cols = con.execute(
        "SELECT count(*) FROM fusion_column_rows c WHERE NOT EXISTS "
        "(SELECT 1 FROM fusion_tables t WHERE t.table_name = c.table_name)"
    ).fetchone()[0]
    checks.append({"name": "every column row has its table", "ok": orphan_cols == 0,
                   "detail": f"{orphan_cols} orphan column row(s)"})
    dup_nodes = con.execute(
        "SELECT count(*) FROM (SELECT node_id FROM nodes GROUP BY node_id HAVING count(*) > 1)"
    ).fetchone()[0]
    checks.append({"name": "node ids unique", "ok": dup_nodes == 0,
                   "detail": f"{dup_nodes} duplicate node id(s)"})
    dangling = con.execute(
        "WITH n AS MATERIALIZED (SELECT node_id FROM nodes) "
        "SELECT count(*) FROM edge_rows e WHERE e.src NOT IN (SELECT node_id FROM n)"
        " OR e.dst NOT IN (SELECT node_id FROM n)"
    ).fetchone()[0]
    checks.append({"name": "stored edges join nodes", "ok": dangling == 0,
                   "detail": f"{dangling} edge(s) with a missing end"})
    empty = con.execute("SELECT count(*) FROM sections WHERE text IS NULL OR text = ''").fetchone()[0]
    checks.append({"name": "every section has text", "ok": empty == 0,
                   "detail": f"{empty} section(s) without text"})
    return checks


def build_p1(raw_dir: Path | None = None, index_dir: Path | None = None,
             max_bytes: int = MAX_DB_BYTES, jobs: int | None = None) -> dict:
    """Build public-fusion-model.db from P1. Returns the report dict (status ok|failed)."""
    raw_dir = Path(raw_dir or PUBLIC_RAW / "oracle-hcm-tables-and-views")
    index_dir = Path(index_dir or PUBLIC_INDEX)
    index_dir.mkdir(parents=True, exist_ok=True)
    final = index_dir / FUSION_DB_NAME
    tmp = index_dir / (FUSION_DB_NAME + ".tmp")

    pages_dir = raw_dir / "pages"
    files = sorted(p.name for p in pages_dir.glob("*.html"))
    listed_path = raw_dir / "pages.txt"
    listed = sorted({l.strip() for l in listed_path.read_text(encoding="utf-8").splitlines()
                     if l.strip()}) if listed_path.exists() else None

    pages = p1.parse_pages([pages_dir / f for f in files], jobs=jobs)
    to_load, stats, meta = p1.classify(pages)

    notes: list[str] = []
    if listed is None:
        stats.failures.append({"source": p1.SOURCE_ID, "file": _rel(listed_path), "page": None,
                               "reason": "pages.txt missing"})
    else:
        for name in sorted(set(listed) - set(files)):
            stats.failures.append({"source": p1.SOURCE_ID, "file": _rel(pages_dir / name),
                                   "page": Path(name).stem,
                                   "reason": "listed in pages.txt but not downloaded"})
        extra = sorted(set(files) - set(listed))
        if extra:
            notes.append(f"{len(extra)} page(s) on disk not in pages.txt: {', '.join(extra)}")

    checks: list[dict] = []
    rows: dict[str, int] = {}
    db_bytes = None
    con = create_db(tmp)
    try:
        with con:
            p1.load(con, to_load, stats, meta)
            con.execute("INSERT INTO sections_fts(sections_fts) VALUES ('rebuild')")
            info = {
                "built_at": _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat(),
                "zone": "public",
                "sources": p1.SOURCE_ID,
                "python": platform.python_version(),
                "sqlite": sqlite3.sqlite_version,
                "pages": str(len(files)),
            }
            con.executemany("INSERT INTO build_info VALUES (?,?)", sorted(info.items()))
        for t in COUNTED:
            rows[t] = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        checks.extend(run_checks(con))
        con.execute("VACUUM")
    except BaseException:
        con.close()
        tmp.unlink(missing_ok=True)  # AD-2: a crashed build leaves the previous database only
        raise
    finally:
        con.close()
    db_bytes = tmp.stat().st_size
    checks.append({"name": "size", "ok": db_bytes <= max_bytes,
                   "detail": f"{db_bytes:,} bytes (limit {max_bytes:,})"})
    total = len(files)
    failed_set = {f["page"] for f in stats.failures if f["page"] and f["page"] + ".html" in files}
    accounted = len([f for f in stats.loaded if Path(f).stem not in failed_set]) + \
        len(stats.audit_skipped) + len(stats.no_facts) + len(failed_set)
    checks.append({"name": "every page accounted for", "ok": accounted == total,
                   "detail": f"{accounted:,} of {total:,}"})
    checks.append({"name": "no failed pages", "ok": not stats.failures,
                   "detail": f"{len(stats.failures)} failure(s)"})
    ok = all(c["ok"] for c in checks)

    if ok:
        os.replace(tmp, final)
    else:
        tmp.unlink(missing_ok=True)

    failed_pages = {f["page"] for f in stats.failures if f["page"] and f["page"] + ".html" in files}
    loaded = [f for f in stats.loaded if Path(f).stem not in failed_pages]
    if stats.fk_edges_skipped:
        notes.append(f"{stats.fk_edges_skipped:,} Foreign Keys row(s) name a table that has no "
                     "page (or only an audit page): kept in fusion_keys, no foreign_key edge")
    notes.append(f"{stats.mentions_fk:,} mentions_fk edge(s) from column comments "
                 "('Foreign key to <loaded object>')")
    report = {
        "zone": "public",
        "status": "ok" if ok else "failed",
        "database": _rel(final),
        "database_bytes": db_bytes if ok else None,
        "rejected_build_bytes": None if ok else db_bytes,  # temp file deleted, not the database
        "max_bytes": max_bytes,
        "ai_queue": 0,
        "sources": [{
            "source": p1.SOURCE_ID,
            "doc_id": p1.DOC_ID,
            "title": meta.get("title"),
            "part_number": meta.get("part_number"),
            "release": meta.get("release"),
            "raw": _rel(raw_dir),
            "counts": {
                "loaded": len(loaded),
                "audit_skipped": len(stats.audit_skipped),
                "no_facts": len(stats.no_facts),
                "failed": len(failed_pages),
                "total": total,
                "expected": len(listed) if listed is not None else 0,
            },
            "rows": rows,
            "failures": stats.failures,
            "no_facts": stats.no_facts,
            "audit_skipped": stats.audit_skipped,
            "notes": notes,
        }],
        "checks": checks,
    }
    write_report(index_dir, report)
    return report
