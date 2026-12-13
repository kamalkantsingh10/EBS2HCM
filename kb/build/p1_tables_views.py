"""P1 — Tables and Views for HCM (G34735-06): page parser and loader.

One HTML page per Fusion object. The parser returns a page record; the loader
writes fact rows, one `sections` row per page, nodes and edges.

Standard library only (AD-1). Raw files are only read (AD-2).
"""

from __future__ import annotations

import html.parser
import os
import re
import sqlite3
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

SOURCE_ID = "P1"
DOC_ID = "p1-oedmh"
RAW_REL = "knowledge/public/raw/oracle-hcm-tables-and-views"
METHOD = "parsed"
ZONE = "public"

# Grid summary -> (required headers, optional headers). Headers are matched by text.
GRID_HEADERS = {
    "Columns": (
        ("Name",),
        ("Datatype", "Length", "Precision", "Not-null", "Comments", "Flexfield-mapping", "Status"),
    ),
    "Primary Key": (("Name", "Columns"), ()),
    "Indexes": (("Index", "Uniqueness", "Columns"), ("Tablespace", "Status")),
    "Foreign Keys": (("Table", "Foreign Table", "Foreign Key Column"), ()),
    "Query": (("SQL_Statement",), ()),
}
OBJECT_TYPES = ("TABLE", "VIEW")
FK_MENTION = re.compile(r"foreign\s+key\s+to\s+([A-Za-z][A-Za-z0-9_$#]*)", re.IGNORECASE)
_WS = re.compile(r"\s+")


def collapse(text: str) -> str:
    return _WS.sub(" ", text).strip()


class PageError(Exception):
    """A page that cannot be read; the build names it and fails."""


@dataclass
class Grid:
    summary: str
    headers: list[str] = field(default_factory=list)
    rows: list[list[list[str]]] = field(default_factory=list)  # row -> cell -> lines


@dataclass
class Page:
    file: str  # file name, e.g. perallpeoplef-17159.html
    stem: str
    title: str = ""
    doc_title: str = ""
    part_number: str = ""
    release: str = ""
    description: str = ""
    details: dict[str, str] = field(default_factory=dict)
    grids: list[Grid] = field(default_factory=list)
    error: str | None = None


class _PageParser(html.parser.HTMLParser):
    """Collects title, metadata, description, Details list and summary-labelled grids."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta: dict[str, str] = {}
        self.ssot = ""
        self.description: list[str] = []
        self.details: list[str] = []
        self.grids: list[Grid] = []
        self.errors: list[str] = []
        # state
        self._in_title = False
        self._in_ssot = False
        self._in_body_div = False
        self._seen_section = False
        self._section_title = ""
        self._in_h2 = False
        self._h2_buf: list[str] = []
        self._p_depth = 0
        self._p_buf: list[str] = []
        self._grid: Grid | None = None
        self._row: list[list[str]] | None = None
        self._cell: list[str] | None = None  # buffer of text pieces; "\n" marks line breaks
        self._cell_is_header = False

    # -- helpers
    def _cell_lines(self) -> list[str]:
        text = "".join(self._cell or [])
        return [c for c in (collapse(x) for x in text.split("\n")) if c]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = a.get("name") or a.get("property")
            if name and "content" in a:
                self.meta.setdefault(name, a["content"] or "")
        elif tag == "script" and a.get("id") == "ssot-metadata":
            self._in_ssot = True
        elif tag == "div" and "body" in (a.get("class") or "").split():
            self._in_body_div = True
        elif tag == "section":
            self._seen_section = True
            self._section_title = ""
        elif tag == "h2":
            self._in_h2 = True
            self._h2_buf = []
        elif tag == "table":
            if self._grid is not None:
                self.errors.append("nested table inside a grid")
            summary = a.get("summary")
            if summary is None:
                self.errors.append("table without summary")
                summary = ""
            self._grid = Grid(summary=summary)
        elif tag == "tr" and self._grid is not None:
            self._row = []
        elif tag in ("td", "th") and self._grid is not None:
            self._cell = []
            self._cell_is_header = tag == "th"
        elif tag == "br" and self._cell is not None:
            self._cell.append("\n")
        elif tag == "p":
            if self._cell is not None:
                self._cell.append("\n")
            else:
                self._p_depth += 1
                self._p_buf = []

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "script":
            self._in_ssot = False
        elif tag == "h2" and self._in_h2:
            self._in_h2 = False
            self._section_title = collapse("".join(self._h2_buf))
        elif tag in ("td", "th") and self._cell is not None and self._grid is not None:
            lines = self._cell_lines()
            if self._cell_is_header:
                self._grid.headers.append(" ".join(lines))
            elif self._row is not None:
                self._row.append(lines)
            self._cell = None
        elif tag == "tr" and self._grid is not None and self._row is not None:
            if self._row:
                self._grid.rows.append(self._row)
            self._row = None
        elif tag == "table" and self._grid is not None:
            self.grids.append(self._grid)
            self._grid = None
        elif tag == "p":
            if self._cell is not None:
                self._cell.append("\n")
            elif self._p_depth:
                self._p_depth -= 1
                text = collapse("".join(self._p_buf))
                if text and self._in_body_div:
                    if not self._seen_section:
                        self.description.append(text)
                    elif self._section_title == "Details":
                        self.details.append(text)

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif self._in_ssot:
            self.ssot += data
        elif self._in_h2:
            self._h2_buf.append(data)
        if self._cell is not None:
            self._cell.append(data)
        elif self._p_depth:
            self._p_buf.append(data)


def parse_page(path: str | os.PathLike) -> Page:
    """Parse one raw page. Never raises: problems are returned in Page.error."""
    path = Path(path)
    page = Page(file=path.name, stem=path.stem)
    try:
        text = path.read_text(encoding="utf-8")
        p = _PageParser()
        p.feed(text)
        p.close()
    except (OSError, UnicodeDecodeError, AssertionError) as exc:  # pragma: no cover
        page.error = f"cannot read page: {exc}"
        return page
    page.title = collapse(p.title)
    page.doc_title = p.meta.get("dcterms.title", "")
    page.part_number = p.meta.get("dcterms.identifier", "")
    m = re.search(r'"release"\s*:\s*\{[^}]*"element_name"\s*:\s*"([^"]*)"', p.ssot)
    page.release = m.group(1) if m else ""
    page.description = "\n".join(p.description)
    for line in p.details:
        key, sep, value = line.partition(":")
        if sep:
            page.details[key.strip()] = value.strip()
    page.grids = p.grids
    errors = list(p.errors)
    if not page.title:
        errors.append("no <title>")
    errors.extend(_check_grids(page))
    if errors:
        page.error = "; ".join(errors)
    return page


def _check_grids(page: Page) -> list[str]:
    errors = []
    otype = page.details.get("Object type")
    if otype is None:
        if page.grids:
            errors.append("grids present but no 'Object type' in Details")
        return errors
    if otype not in OBJECT_TYPES:
        errors.append(f"unknown object type {otype!r}")
    seen = set()
    for g in page.grids:
        if g.summary not in GRID_HEADERS:
            errors.append(f"unknown grid summary {g.summary!r}")
            continue
        if g.summary in seen:
            errors.append(f"grid {g.summary!r} appears twice")
        seen.add(g.summary)
        required, optional = GRID_HEADERS[g.summary]
        missing = [h for h in required if h not in g.headers]
        unknown = [h for h in g.headers if h not in required and h not in optional]
        if missing:
            errors.append(f"grid {g.summary!r} missing headers {missing} (has {g.headers})")
        if unknown:
            errors.append(f"grid {g.summary!r} has unknown headers {unknown}")
        if len(set(g.headers)) != len(g.headers):
            errors.append(f"grid {g.summary!r} has repeated headers {g.headers}")
        for i, row in enumerate(g.rows, 1):
            if len(row) != len(g.headers):
                errors.append(
                    f"grid {g.summary!r} row {i} has {len(row)} cells, expected {len(g.headers)}"
                )
                break
    return errors


def parse_pages(paths: list[Path], jobs: int | None = None) -> list[Page]:
    """Parse pages in the given (sorted) order; parallel when jobs > 1, order kept."""
    jobs = jobs if jobs is not None else min(8, os.cpu_count() or 1)
    if jobs <= 1 or len(paths) < 200:
        return [parse_page(p) for p in paths]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        return list(ex.map(parse_page, paths, chunksize=64))


# ---------------------------------------------------------------------- page -> rows


def section_id(stem: str) -> str:
    return f"{DOC_ID}#{stem}"


def _scalar(cell: list[str]) -> str | None:
    text = " ".join(cell)
    return text if text else None


def grid_dicts(g: Grid) -> list[dict[str, str | None]]:
    return [{h: _scalar(c) for h, c in zip(g.headers, row)} for row in g.rows]


def view_columns(g: Grid) -> list[str]:
    """Columns grid with only a Name header: names may be one per row or one per line."""
    names = []
    for row in g.rows:
        for line in row[0]:
            names.append(line)
    return names


@dataclass
class LoadStats:
    loaded: list[str] = field(default_factory=list)
    audit_skipped: list[dict] = field(default_factory=list)
    no_facts: list[dict] = field(default_factory=list)
    failures: list[dict] = field(default_factory=list)
    fk_edges_skipped: int = 0
    mentions_fk: int = 0


def classify(pages: list[Page]) -> tuple[list[Page], LoadStats, dict[str, str]]:
    """Split pages into to-load / audit / no-facts / failed. Returns (to_load, stats, doc meta)."""
    stats = LoadStats()
    titles = {}
    for pg in pages:
        if not pg.error and pg.details.get("Object type"):
            titles.setdefault(pg.title, pg.stem)
    to_load: list[Page] = []
    seen: dict[str, str] = {}
    doc_meta_values: dict[str, set[str]] = {"title": set(), "part_number": set(), "release": set()}
    for pg in pages:
        rel = f"{RAW_REL}/pages/{pg.file}"
        if pg.error:
            stats.failures.append(
                {"source": SOURCE_ID, "file": rel, "page": pg.stem, "reason": pg.error}
            )
            continue
        doc_meta_values["title"].add(pg.doc_title)
        doc_meta_values["part_number"].add(pg.part_number)
        doc_meta_values["release"].add(pg.release)
        if not pg.details.get("Object type"):
            stats.no_facts.append({"page": pg.file, "title": pg.title})
            continue
        if pg.title.endswith("_"):
            base = pg.title[:-1]
            twin = base if base in titles else None
            if twin is None:  # Oracle cuts audit names to 30 chars: base is one char longer
                near = [t for t in titles if len(t) == len(base) + 1 and t.startswith(base)
                        and not t.endswith("_")]
                twin = near[0] if len(near) == 1 else None
            stats.audit_skipped.append(
                {"page": pg.file, "title": pg.title, "twin": twin or "no twin",
                 "twin_section_id": section_id(titles[twin]) if twin else None}
            )
            continue
        if pg.title in seen:
            stats.failures.append(
                {"source": SOURCE_ID, "file": rel, "page": pg.stem,
                 "reason": f"object {pg.title} also on page {seen[pg.title]}"}
            )
            continue
        seen[pg.title] = pg.stem
        to_load.append(pg)
    meta = {}
    for key, values in doc_meta_values.items():
        values.discard("")
        if len(values) > 1:
            stats.failures.append(
                {"source": SOURCE_ID, "file": RAW_REL, "page": None,
                 "reason": f"pages disagree on document {key}: {sorted(values)}"}
            )
        meta[key] = sorted(values)[0] if values else ""
    return to_load, stats, meta


def load(con: sqlite3.Connection, to_load: list[Page], stats: LoadStats, meta: dict[str, str],
         owner_areas: dict[str, str]) -> None:
    """Write documents, section rows, fact rows and mentions_fk edges for the pages to load.

    Every row's area comes from its table owner through `owner_areas` (areas.toml, AD-10);
    an owner missing from the map is a failure and leaves the area NULL (the checks fail).

    Page text, table/column nodes, has_column and foreign_key edges are views over the
    fact rows (see kb/schema.sql), so they are not written twice.
    """
    con.execute(
        "INSERT INTO documents VALUES (?,?,?,?,?,?,?)",
        (DOC_ID, SOURCE_ID, meta.get("title") or "Tables and Views for HCM",
         meta.get("part_number"), meta.get("release"), RAW_REL, ZONE),
    )
    objects = {pg.title for pg in to_load}
    to_load = sorted(to_load, key=lambda pg: section_id(pg.stem))
    for section_no, pg in enumerate(to_load, 1):
        sid = section_id(pg.stem)
        name = pg.title
        otype = pg.details["Object type"]
        owner = pg.details.get("Object owner")
        area = owner_areas.get(owner or "")
        if area is None:
            stats.failures.append(
                {"source": SOURCE_ID, "file": f"{RAW_REL}/pages/{pg.file}", "page": pg.stem,
                 "reason": f"owner {owner!r} has no area in kb/config/areas.toml"})
        con.execute(
            "INSERT INTO section_rows (section_no, section_id, doc_id, anchor, title, heading_path,"
            " page_from, page_to, source_file, text, method, zone, area)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (section_no, sid, DOC_ID, pg.stem, name, f"Tables and Views for HCM > {name}", None,
             None, f"{RAW_REL}/pages/{pg.file}", None, METHOD, ZONE, area),
        )
        con.execute(
            "INSERT INTO fusion_tables VALUES (?,?,?,?,?,?,?,?,?,?)",
            (name, otype, pg.details.get("Schema"), owner,
             pg.details.get("Tablespace"), pg.description or None, sid, METHOD, ZONE, area),
        )
        for g in pg.grids:
            if g.summary == "Columns":
                if g.headers == ["Name"]:
                    rows = [{"Name": n} for n in view_columns(g)]
                else:
                    rows = grid_dicts(g)
                seen_cols: set[str] = set()
                for pos, r in enumerate(rows, 1):
                    col = r.get("Name") or ""  # as published (a few views use quoted mixed case)
                    if not col:
                        stats.failures.append(
                            {"source": SOURCE_ID, "file": f"{RAW_REL}/pages/{pg.file}",
                             "page": pg.stem, "reason": f"Columns row {pos} has no name"})
                        continue
                    if col.upper() in seen_cols:
                        stats.failures.append(
                            {"source": SOURCE_ID, "file": f"{RAW_REL}/pages/{pg.file}",
                             "page": pg.stem, "reason": f"column {col} listed twice"})
                        continue
                    seen_cols.add(col.upper())
                    con.execute(
                        "INSERT INTO fusion_column_rows VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (name, pos, col, r.get("Datatype"), r.get("Length"), r.get("Precision"),
                         r.get("Not-null"), r.get("Comments"), r.get("Flexfield-mapping"),
                         r.get("Status")),
                    )
                    for m in FK_MENTION.finditer(r.get("Comments") or ""):
                        target = m.group(1).upper()
                        if target in objects:
                            cur = con.execute(
                                "INSERT OR IGNORE INTO edge_rows VALUES (?,?,?,?,?,?,?)",
                                (f"fusion:column:{name}.{col.upper()}", f"fusion:table:{target}",
                                 "mentions_fk", "", sid, METHOD, ZONE),
                            )
                            stats.mentions_fk += cur.rowcount
            elif g.summary == "Primary Key":
                for pos, r in enumerate(grid_dicts(g), 1):
                    con.execute(
                        "INSERT INTO fusion_keys VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (name, "PK", pos, r.get("Name"), r.get("Columns") or "", None, None,
                         sid, METHOD, ZONE, area),
                    )
            elif g.summary == "Foreign Keys":
                for pos, r in enumerate(grid_dicts(g), 1):
                    child = (r.get("Table") or "").upper()
                    parent = (r.get("Foreign Table") or "").upper()
                    column = (r.get("Foreign Key Column") or "").upper()
                    con.execute(
                        "INSERT INTO fusion_keys VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (name, "FK", pos, None, column, child, parent, sid, METHOD, ZONE, area),
                    )
                    if child not in objects or parent not in objects:
                        stats.fk_edges_skipped += 1
            elif g.summary == "Indexes":
                for pos, r in enumerate(grid_dicts(g), 1):
                    con.execute(
                        "INSERT INTO fusion_indexes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (name, pos, r.get("Index") or "", r.get("Uniqueness"), r.get("Tablespace"),
                         r.get("Columns") or "", r.get("Status"), sid, METHOD, ZONE, area),
                    )
            elif g.summary == "Query":
                lines = [line for row in g.rows for cell in row for line in cell]
                con.execute(
                    "INSERT INTO fusion_view_sql VALUES (?,?,?,?,?,?)",
                    (name, "\n".join(lines), sid, METHOD, ZONE, area),
                )
    stats.loaded = [pg.file for pg in to_load]
