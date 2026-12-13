"""Build pipeline: raw files -> zone databases (AD-2, AD-3, AD-11).

The database is written under a temporary name and renamed into place only after
every check passes; a failed build leaves the previous database untouched.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import platform
import sqlite3
import tomllib
from pathlib import Path

from kb.paths import AREAS, REPO, SCHEMA, PUBLIC_EXTRACTED, PUBLIC_INDEX, PUBLIC_RAW, PUBLIC_WORK
from kb.build import ai_jobs
from kb.build import ai_load
from kb.build import code_facts
from kb.build import p1_tables_views as p1
from kb.build import pdf_sections as pdfs
from kb.build.guides import GUIDES, SECTION_SPLIT
from kb.build.report import write_report

MAX_DB_BYTES = 45_000_000  # INV-5 / AD-3: 45 MB per database
FUSION_DB_NAME = "public-fusion-model.db"
COUNTED = ("documents", "sections", "nodes", "edges", "fusion_tables", "fusion_columns",
           "fusion_keys", "fusion_indexes", "fusion_view_sql")
FACT_TABLES = ("fusion_tables", "fusion_columns", "fusion_keys", "fusion_indexes", "fusion_view_sql")
GUIDES_DB_NAME = "public-guides.db"
GUIDES_COUNTED = ("documents", "sections", "hdl_examples", "hdl_attributes", "stated_mappings",
                  "glossary")
GUIDES_FACT_TABLES = ("hdl_examples", "hdl_attributes", "stated_mappings", "glossary")
GUIDES_MODEL_TABLES = ("hdl_attributes", "stated_mappings", "glossary")  # carry page, model
QUEUE_NAME = "ai-queue.jsonl"
# Worker child objects no downloaded guide prints attributes for (Kamal, 2026-12-13: the rule
# stands, nothing inferred); the report lists each while no row names it.
NOT_PRINTED = (("Worker", "PersonAddress"), ("Worker", "PersonEmail"))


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


def load_areas(path: Path | None = None) -> dict:
    """kb/config/areas.toml (AD-10), with every area value checked against its area list."""
    cfg = tomllib.loads(Path(path or AREAS).read_text(encoding="utf-8"))
    allowed = set(cfg["areas"])
    values = list(cfg.get("p1", {}).get("owners", {}).values())
    for doc in cfg.get("documents", {}).values():
        values.append(doc["default"])
        values.extend(doc.get("chapters", {}).values())
    bad = sorted({v for v in values if v not in allowed})
    if bad:
        raise ValueError(f"areas.toml: unknown area(s) {bad}; allowed: {sorted(allowed)}")
    return cfg


def run_checks(con: sqlite3.Connection, fact_tables: tuple[str, ...],
               methods: tuple[str, ...] = ("parsed",)) -> list[dict]:
    """Database checks run before the rename (AD-2), over the given fact tables."""
    checks = []
    integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
    checks.append({"name": "integrity_check", "ok": integrity == "ok", "detail": integrity})
    union = " UNION ALL ".join(f"SELECT section_id, method, zone FROM {t}" for t in fact_tables)
    marks = ",".join("?" * len(methods))
    bad_meta = con.execute(
        f"SELECT count(*) FROM ({union}) WHERE method NOT IN ({marks}) OR zone <> 'public'",
        methods).fetchone()[0]
    checks.append({"name": "method/zone on fact rows", "ok": bad_meta == 0,
                   "detail": f"{bad_meta} row(s) not {'/'.join(methods)}/public"})
    orphans = con.execute(
        f"SELECT count(*) FROM ({union} UNION ALL SELECT section_id, method, zone FROM edge_rows"
        f" UNION ALL SELECT section_id, method, zone FROM node_rows) f"
        f" WHERE NOT EXISTS (SELECT 1 FROM section_rows s WHERE s.section_id = f.section_id)"
    ).fetchone()[0]
    checks.append({"name": "every fact row cites a section", "ok": orphans == 0,
                   "detail": f"{orphans} row(s) with an unknown section_id"})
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
    null_area = {t: con.execute(f"SELECT count(*) FROM {t} WHERE area IS NULL").fetchone()[0]
                 for t in ("section_rows",) + fact_tables}
    bad = {t: n for t, n in null_area.items() if n}
    checks.append({"name": "area on every section and fact row", "ok": not bad,
                   "detail": ", ".join(f"{t}: {n} NULL" for t, n in bad.items())
                   or "no NULL area"})
    return checks


def build_p1(raw_dir: Path | None = None, index_dir: Path | None = None,
             max_bytes: int = MAX_DB_BYTES, jobs: int | None = None,
             areas_path: Path | None = None) -> dict:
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

    owner_areas = load_areas(areas_path).get("p1", {}).get("owners", {})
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
            p1.load(con, to_load, stats, meta, owner_areas)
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
        checks.extend(run_checks(con, FACT_TABLES))
        orphan_cols = con.execute(
            "SELECT count(*) FROM fusion_column_rows c WHERE NOT EXISTS "
            "(SELECT 1 FROM fusion_tables t WHERE t.table_name = c.table_name)"
        ).fetchone()[0]
        checks.insert(3, {"name": "every column row has its table", "ok": orphan_cols == 0,
                          "detail": f"{orphan_cols} orphan column row(s)"})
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


# ------------------------------------------------------------------------------ P2–P7 guides


def _queue_section(sections: list[pdfs.Section], page: int) -> str | None:
    """Anchor of the section that holds the top of `page`: the first one in document order
    whose page range holds it; else the last one starting on or before it."""
    for s in sections:
        if s.page_from <= page <= s.page_to:
            return s.anchor
    hit = None
    for s in sections:
        if s.page_from <= page:
            hit = s.anchor
    return hit


def _section_infos(doc_id: str, sections: list[pdfs.Section], area_of: dict[str, str]
                   ) -> dict[str, ai_load.SectionInfo]:
    return {f"{doc_id}#{s.anchor}": ai_load.SectionInfo(
        section_id=f"{doc_id}#{s.anchor}", page_from=s.page_from, page_to=s.page_to,
        text=ai_load._cite_norm(s.text), area=area_of[s.anchor], order=k)
        for k, s in enumerate(sections)}


def build_guides(raw_dir: Path | None = None, index_dir: Path | None = None,
                 work_dir: Path | None = None, max_bytes: int = MAX_DB_BYTES,
                 docs: list[str] | None = None, areas_path: Path | None = None,
                 extracted_dir: Path | None = None) -> dict:
    """Build public-guides.db from the PDF guides P2–P7. Returns the report entry.

    `raw_dir` is the public raw root (one folder per source). `docs` limits the build to
    some doc_ids (tests); by default every guide in kb/build/guides.py is required.
    `extracted_dir` holds the frozen AI rows (AD-8); the build never calls a model.
    """
    raw_dir = Path(raw_dir or PUBLIC_RAW)
    index_dir = Path(index_dir or PUBLIC_INDEX)
    work_dir = Path(work_dir or PUBLIC_WORK)
    extracted_dir = Path(extracted_dir or PUBLIC_EXTRACTED)
    index_dir.mkdir(parents=True, exist_ok=True)
    final = index_dir / GUIDES_DB_NAME
    tmp = index_dir / (GUIDES_DB_NAME + ".tmp")
    areas = load_areas(areas_path)
    doc_areas = areas.get("documents", {})
    guides = [g for g in GUIDES if docs is None or g.doc_id in docs]
    unknown = sorted(set(docs or []) - {g.doc_id for g in GUIDES})
    if unknown:
        raise ValueError(f"unknown doc id(s): {unknown}")

    sources: list[dict] = []
    loaded: list[tuple] = []  # (guide, result, rel file)
    jobs: list[dict] = []  # section-split / section-start jobs (stories 1.2, 1.4 later)
    ai_job_list: list[dict] = []  # AI extraction jobs (this story)
    page_text: dict[str, tuple[list[str], list[str]]] = {}  # doc -> (plain, layout)
    section_info: dict[str, dict[str, ai_load.SectionInfo]] = {}
    attr_rows: list[tuple] = []  # parsed hdl_attributes
    gloss_rows: list[tuple] = []  # parsed glossary
    code_notes: dict[str, dict] = {}
    for g in guides:  # sorted by doc_id (AD-9)
        pdf = raw_dir / g.folder / g.file
        rel = _rel(pdf)
        entry = {"source": g.source_id, "doc_id": g.doc_id, "title": g.title,
                 "part_number": g.part_number, "release": g.release, "raw": rel,
                 "counts": {"in_sections": 0, "blank": 0, "queued": 0, "total": 0,
                            "pdfinfo_pages": 0},
                 "sections": 0, "hdl_examples": 0, "section_start_jobs": 0,
                 "failures": [], "notes": []}
        sources.append(entry)

        def fail(reason: str, page: int | None = None) -> None:
            entry["failures"].append({"source": g.source_id, "file": rel, "page": page,
                                      "reason": reason})

        if g.doc_id not in doc_areas:
            fail(f"no [documents.\"{g.doc_id}\"] in kb/config/areas.toml")
            continue
        if not pdf.exists():
            fail("file missing")
            continue
        p6 = None
        try:
            if g.family == "p6":
                toc_path = raw_dir / g.folder / g.toc
                if not toc_path.exists():
                    fail(f"table of contents {_rel(toc_path)} missing")
                    continue
                p6 = {"contents": g.contents,
                      "toc": pdfs.toc_chapters(toc_path.read_text(encoding="utf-8",
                                                                  errors="replace"))}
            res = pdfs.process_pdf(pdf, family=g.family, book_head=g.head, root_title=g.title,
                                   p6=p6, part_number=g.part_number)
            plain = pdfs.read_plain_pages(pdf, res.total_pages)
        except pdfs.PdfError as exc:
            fail(exc.reason, exc.page)
            continue
        cfg = doc_areas[g.doc_id]
        chapters = {s.chapter for s in res.sections}
        for title in sorted(set(cfg.get("chapters", {})) - chapters):
            fail(f"areas.toml chapter rule {title!r} matches no chapter of this book")
        if g.doc_id in SECTION_SPLIT:
            for p in range(1, res.total_pages + 1):
                res.jobs.append({"page": p, "kind": "section-split",
                                 "anchor": _queue_section(res.sections, p),
                                 "why": SECTION_SPLIT[g.doc_id]})
                res.pages_queued.add(p)
        for j in res.jobs:
            if j["kind"] == "section-split" and j.get("anchor") is None:
                j["anchor"] = _queue_section(res.sections, j["page"])
            jobs.append({"source": g.source_id, "doc_id": g.doc_id, "file": rel,
                         "page": j["page"], "kind": j["kind"],
                         "section_id": f"{g.doc_id}#{j['anchor']}" if j["anchor"] else None,
                         "why": j["why"]})

        # code facts (decisions 2, 3) and AI jobs (CAP-4)
        area_of = {s.anchor: pdfs.area_for(s.chapter, cfg) for s in res.sections}
        notes = {"glossary_terms": 0, "glossary_misfit_pages": [], "metadata_attributes": 0,
                 "metadata_names_not_in_section": 0}
        misfit: set[int] = set()
        if g.family in ("ebs", "p6"):
            for gs in code_facts.glossary_sections(res.sections):
                entries, bad = code_facts.glossary_entries(gs, g.family)
                misfit |= bad
                per_page: dict[int, int] = {}
                for e in entries:
                    per_page[e["page"]] = per_page.get(e["page"], 0) + 1
                    gloss_rows.append((f"{g.doc_id}#{gs.anchor}", e["page"], per_page[e["page"]],
                                       e["term"], e["definition"], pdfs.METHOD, pdfs.ZONE,
                                       area_of[gs.anchor], None))
                notes["glossary_terms"] += len(entries)
        notes["glossary_misfit_pages"] = sorted(misfit)
        if g.doc_id == ai_jobs.P3_DOC:
            attrs, dropped = code_facts.metadata_attributes(res.sections, res.hdl, res.hdl_pages)
            per_key: dict[tuple[str, int], int] = {}
            for a in attrs:
                sid = f"{g.doc_id}#{a['anchor']}"
                per_key[(sid, a["page"])] = per_key.get((sid, a["page"]), 0) + 1
                attr_rows.append((sid, a["page"], per_key[(sid, a["page"])], a["object"],
                                  a["attribute"], None, None, None, None, pdfs.METHOD,
                                  pdfs.ZONE, area_of[a["anchor"]], None))
            notes["metadata_attributes"] = len(attrs)
            notes["metadata_names_not_in_section"] = dropped
        code_notes[g.doc_id] = notes
        for j in ai_jobs.detect(g.doc_id, g.source_id, res.layout, plain, misfit):
            anchor = _queue_section(res.sections, j["page"])
            ai_job_list.append({"source": g.source_id, "doc_id": g.doc_id, "file": rel,
                                "page": j["page"], "kind": j["kind"],
                                "section_id": f"{g.doc_id}#{anchor}" if anchor else None,
                                "why": j["why"],
                                "job_id": ai_jobs.job_id(g.doc_id, j["page"], j["kind"])})
        page_text[g.doc_id] = (plain, res.layout)
        section_info[g.doc_id] = _section_infos(g.doc_id, res.sections, area_of)

        queued = res.pages_queued
        blank = res.pages_blank - queued
        in_sections = res.pages_in_sections - queued - blank
        unaccounted = sorted(set(range(1, res.total_pages + 1)) - queued - blank - in_sections)
        for p in unaccounted:
            fail("page in no section, not blank, not queued", p)
        entry["counts"] = {"in_sections": len(in_sections), "blank": len(blank),
                           "queued": len(queued),
                           "total": len(in_sections) + len(blank) + len(queued),
                           "pdfinfo_pages": res.total_pages}
        entry["sections"] = len(res.sections)
        entry["hdl_examples"] = len(res.hdl)
        entry["section_start_jobs"] = sum(1 for j in res.jobs if j["kind"] == "section-start")
        entry["notes"] = list(res.notes)
        if g.doc_id in SECTION_SPLIT:
            entry["notes"].append(f"every page queued (section-split): {SECTION_SPLIT[g.doc_id]}")
        loaded.append((g, res, rel))

    # AI rows (AD-8): every extracted line checked against its page and section
    failures = [f for e in sources for f in e["failures"]]
    extracted_lines: list[dict] = []
    extracted_error = None
    try:
        extracted_lines = ai_load.read_extracted(extracted_dir)
    except ValueError as exc:
        extracted_error = str(exc)
    built_docs = set(page_text)
    variants_cache: dict[tuple[str, int], tuple[str, ...]] = {}

    def page_variants(doc: str, page: int) -> tuple[str, ...]:
        if (doc, page) not in variants_cache:
            plain, layout = page_text[doc]
            variants_cache[(doc, page)] = ai_load.page_variants(plain[page - 1], layout[page - 1])
        return variants_cache[(doc, page)]

    results, stale = ai_load.evaluate(
        ai_job_list, [ln for ln in extracted_lines
                      if ln.get("job_id", "").split(":")[0] in built_docs],
        page_variants, lambda doc: section_info[doc])
    ai_rows: dict[str, list[tuple]] = {"hdl_attributes": [], "stated_mappings": [],
                                       "glossary": []}
    for r in results:
        if r.rows:
            spec = ai_load.KIND_SPECS[r.job["kind"]]
            area = {sid: si.area for sid, si in section_info[r.job["doc_id"]].items()}
            ai_rows[spec.table].extend(ai_load.db_rows(r.job["kind"], r.rows, area))
        if r.status == "pending":
            jobs.append(dict(r.job, tier=r.tier))

    for j in jobs:  # every queued job: id and tier (section jobs: tier haiku)
        j.setdefault("job_id", ai_jobs.job_id(j["doc_id"], j["page"], j["kind"]))
        j.setdefault("tier", ai_jobs.TIERS[0])
    jobs.sort(key=lambda j: (j["doc_id"], j["page"], j["kind"], j["section_id"] or ""))
    checks: list[dict] = []
    rows: dict[str, int] = {}
    con = create_db(tmp)
    try:
        with con:
            section_rows = []
            hdl_rows = []
            for g, res, rel in loaded:
                cfg = doc_areas[g.doc_id]
                con.execute("INSERT INTO documents VALUES (?,?,?,?,?,?,?)",
                            (g.doc_id, g.source_id, g.title, g.part_number, g.release, rel,
                             pdfs.ZONE))
                area_of = {}
                for s in res.sections:
                    sid = f"{g.doc_id}#{s.anchor}"
                    area_of[s.anchor] = pdfs.area_for(s.chapter, cfg)
                    section_rows.append((sid, g.doc_id, s.anchor, s.title, s.heading_path,
                                         s.page_from, s.page_to, rel, s.text, pdfs.METHOD,
                                         pdfs.ZONE, area_of[s.anchor]))
                for anchor, pos, obj, kind, line in res.hdl:
                    hdl_rows.append((f"{g.doc_id}#{anchor}", pos, obj, kind, line, pdfs.METHOD,
                                     pdfs.ZONE, area_of[anchor]))
            section_rows.sort(key=lambda r: r[0])
            con.executemany(
                "INSERT INTO section_rows (section_no, section_id, doc_id, anchor, title,"
                " heading_path, page_from, page_to, source_file, text, method, zone, area)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [(n,) + r for n, r in enumerate(section_rows, 1)])
            hdl_rows.sort(key=lambda r: (r[0], r[1]))
            con.executemany("INSERT INTO hdl_examples VALUES (?,?,?,?,?,?,?,?)", hdl_rows)
            attrs = sorted(attr_rows + ai_rows["hdl_attributes"],
                           key=lambda r: (r[0], r[1], r[9], r[2]))
            con.executemany("INSERT INTO hdl_attributes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            attrs)
            maps = sorted(ai_rows["stated_mappings"], key=lambda r: (r[0], r[1], r[8], r[3], r[2]))
            con.executemany("INSERT INTO stated_mappings VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", maps)
            gl = sorted(gloss_rows + ai_rows["glossary"], key=lambda r: (r[0], r[1], r[5], r[2]))
            con.executemany("INSERT INTO glossary VALUES (?,?,?,?,?,?,?,?,?)", gl)
            con.execute("INSERT INTO sections_fts(sections_fts) VALUES ('rebuild')")
            info = {
                "built_at": _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat(),
                "zone": "public",
                "sources": ",".join(sorted({g.source_id for g in guides})),
                "python": platform.python_version(),
                "sqlite": sqlite3.sqlite_version,
                "pages": str(sum(e["counts"]["pdfinfo_pages"] for e in sources)),
            }
            con.executemany("INSERT INTO build_info VALUES (?,?)", sorted(info.items()))
        for t in GUIDES_COUNTED:
            rows[t] = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        checks.extend(run_checks(con, GUIDES_FACT_TABLES, methods=("parsed", "ai-parsed")))
        bad_model = sum(con.execute(
            f"SELECT count(*) FROM {t} WHERE page IS NULL OR (method = 'ai-parsed') <> "
            f"(model IS NOT NULL)").fetchone()[0] for t in GUIDES_MODEL_TABLES)
        checks.append({"name": "page on every row, model on every ai-parsed row (INV-3b)",
                       "ok": bad_model == 0, "detail": f"{bad_model} row(s) without"})
        ai_report = _ai_report(con, results, stale, code_notes,
                               {g.doc_id: res for g, res, _ in loaded})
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
    bad_pages = [e["doc_id"] for e in sources
                 if e["counts"]["total"] != e["counts"]["pdfinfo_pages"]
                 or e["counts"]["pdfinfo_pages"] == 0]
    total = sum(e["counts"]["pdfinfo_pages"] for e in sources)
    accounted = sum(e["counts"]["total"] for e in sources)
    checks.append({"name": "every page accounted for", "ok": not bad_pages,
                   "detail": f"{accounted:,} of {total:,} pages in {len(sources)} PDF(s)"
                   + (f"; not accounted: {', '.join(bad_pages)}" if bad_pages else "")})
    checks.append({"name": "no failed PDFs", "ok": not failures,
                   "detail": f"{len(failures)} failure(s)"})
    checks.append({"name": "extracted AI files readable", "ok": extracted_error is None,
                   "detail": extracted_error or f"{len(extracted_lines):,} line(s) in "
                   f"{_rel(extracted_dir)}"})
    ok = all(c["ok"] for c in checks)

    queue_path = work_dir / QUEUE_NAME
    if ok:
        os.replace(tmp, final)
        work_dir.mkdir(parents=True, exist_ok=True)
        qtmp = work_dir / (QUEUE_NAME + ".tmp")
        qtmp.write_text("".join(json.dumps(j, sort_keys=True, ensure_ascii=False) + "\n"
                                for j in jobs), encoding="utf-8")
        os.replace(qtmp, queue_path)
    else:
        tmp.unlink(missing_ok=True)

    by_kind: dict[str, int] = {}
    for j in jobs:
        by_kind[j["kind"]] = by_kind.get(j["kind"], 0) + 1
    report = {
        "zone": "public",
        "status": "ok" if ok else "failed",
        "database": _rel(final),
        "database_bytes": db_bytes if ok else None,
        "rejected_build_bytes": None if ok else db_bytes,
        "max_bytes": max_bytes,
        "ai_queue": len(jobs),
        "ai_queue_file": _rel(queue_path),
        "ai_queue_by_kind": dict(sorted(by_kind.items())),
        "rows": rows,
        "ai_extraction": ai_report,
        "sources": sources,
        "checks": checks,
    }
    write_report(index_dir, report)
    return report


def _ai_report(con: sqlite3.Connection, results: list[ai_load.JobResult], stale: list[dict],
               code_notes: dict[str, dict], res_by_doc: dict[str, pdfs.DocResult]) -> dict:
    """The AI-extraction part of the guides report (CAP-7): job outcomes per kind, failed
    rows with reasons, P3 objects without attributes and why, code-parsed counts."""
    by_kind: dict[str, dict[str, int]] = {}
    for k in ai_jobs.KINDS:
        by_kind[k] = {"jobs": 0, "loaded": 0, "empty": 0, "failed": 0, "pending": 0,
                      "pending_larger": 0, "rows": 0}
    failed_rows: list[dict] = []
    for r in results:
        c = by_kind[r.job["kind"]]
        c["jobs"] += 1
        c[r.status] += 1
        if r.status == "pending" and r.tier == ai_jobs.TIERS[1]:
            c["pending_larger"] += 1
        c["rows"] += len(r.rows)
        for f in r.failures:
            failed_rows.append({"job_id": r.job["job_id"],  # tier whose output failed
                                "tier": ai_jobs.TIERS[0] if r.status == "pending" else r.tier,
                                "job_status": r.status, **f})
    # P3 objects (decision 2): named in a METADATA/MERGE/DELETE line or an attribute table
    p3 = res_by_doc.get(ai_jobs.P3_DOC)
    objects: dict[str, set[str]] = {}
    if p3 is not None:
        for _a, _p, obj, kind, _l in p3.hdl:
            if obj:
                objects.setdefault(obj, set()).add(kind)
    with_rows = {o for (o,) in con.execute(
        "SELECT DISTINCT object FROM hdl_attributes WHERE object IS NOT NULL "
        "AND section_id LIKE ? ORDER BY object", (ai_jobs.P3_DOC + "#%",))}
    for o in with_rows:
        objects.setdefault(o, set()).add("table")
    without = []
    for o in sorted(set(objects) - with_rows):
        kinds = objects[o]
        if "METADATA" in kinds:
            why = "METADATA line printed, but no attribute name found in its section's text"
        else:
            why = (f"named only in {'/'.join(sorted(kinds))} line(s): no METADATA line or "
                   "attribute table prints its attributes")
        without.append({"object": o, "reason": why})
    all_rows = {o for (o,) in con.execute(
        "SELECT DISTINCT object FROM hdl_attributes WHERE object IS NOT NULL ORDER BY object")}
    not_printed = [{"parent": p, "object": o, "reason": "not printed in any downloaded guide"}
                   for p, o in NOT_PRINTED if o not in all_rows]
    null_object = con.execute("SELECT count(*) FROM hdl_attributes WHERE method = 'ai-parsed' "
                              "AND object IS NULL").fetchone()[0]
    return {
        "by_kind": by_kind,
        "pending": sum(c["pending"] for c in by_kind.values()),
        "failed_rows": failed_rows,
        "stale_lines": len(stale),
        "stale_jobs": sorted({ln.get("job_id", "?") for ln in stale}),
        "p3_objects": len(objects),
        "p3_objects_with_attributes": len(set(objects) & with_rows),
        "p3_objects_without_attributes": without,
        "ai_rows_without_object": null_object,
        "not_printed": not_printed,
        "code_facts": code_notes,
    }
