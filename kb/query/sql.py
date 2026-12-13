"""`kb sql`: read-only SQL over the zone databases (AD-7).

Every existing zone database is attached read-only (`mode=ro` URI) as pub_model,
pub_guides and int; an authorizer denies anything but reading. Unqualified table
names resolve to the first attached database that has them (pub_model first).
Output is capped at MAX_ROWS rows.
"""

from __future__ import annotations

import sqlite3
import urllib.parse
from pathlib import Path

from kb.paths import DATABASES

MAX_ROWS = 200

_ALLOWED = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}
_READ_PRAGMAS = {"table_info", "table_xinfo", "table_list", "index_list", "index_info",
                 "index_xinfo", "foreign_key_list", "database_list",
                 "data_version"}  # data_version: read by FTS5 when it opens an index


class QueryError(Exception):
    """A query that is refused or fails; the CLI prints it on stderr with exit code != 0."""


def _authorizer(action, arg1, arg2, dbname, source):
    if action in _ALLOWED:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_PRAGMA and (arg1 or "").lower() in _READ_PRAGMAS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def _ro_uri(path: Path) -> str:
    return "file:" + urllib.parse.quote(str(path.resolve())) + "?mode=ro"


def connect(databases: dict[str, tuple[Path, str]] | None = None) -> sqlite3.Connection:
    """Open an in-memory connection with every existing zone database attached read-only."""
    databases = DATABASES if databases is None else databases
    con = sqlite3.connect(":memory:", uri=True)
    attached = 0
    for alias, (path, _zone) in databases.items():
        if Path(path).exists():
            con.execute(f"ATTACH DATABASE ? AS {alias}", (_ro_uri(Path(path)),))
            attached += 1
    if not attached:
        con.close()
        names = ", ".join(str(p) for p, _ in databases.values())
        raise QueryError(f"no database found ({names}); run: python3 -m kb build --source P1")
    con.execute("PRAGMA query_only = ON")
    con.set_authorizer(_authorizer)
    return con


def run_sql(query: str, max_rows: int = MAX_ROWS,
            databases: dict[str, tuple[Path, str]] | None = None
            ) -> tuple[list[str], list[tuple], bool]:
    """Run one read-only statement. Returns (column names, rows, truncated)."""
    con = connect(databases)
    try:
        try:
            cur = con.execute(query)
        except (sqlite3.Warning, sqlite3.ProgrammingError) as exc:
            if "one statement at a time" in str(exc):
                raise QueryError(f"refused: one statement per call ({exc})") from None
            raise QueryError(f"error: {exc}") from None
        except sqlite3.DatabaseError as exc:
            msg = str(exc)
            if "not authorized" in msg or "readonly" in msg or "read-only" in msg:
                raise QueryError(f"refused: kb sql is read-only ({msg})") from None
            raise QueryError(f"error: {msg}") from None
        if cur.description is None:
            raise QueryError("refused: kb sql runs SELECT statements only")
        cols = [d[0] for d in cur.description]
        try:
            rows = cur.fetchmany(max_rows + 1)
        except sqlite3.DatabaseError as exc:
            raise QueryError(f"error: {exc}") from None
        truncated = len(rows) > max_rows
        return cols, rows[:max_rows], truncated
    finally:
        con.close()


def zone_label(databases: dict[str, tuple[Path, str]] | None = None) -> str:
    """Zones of the attached databases, e.g. 'public (pub_model)' (AD-7: results name zones)."""
    databases = DATABASES if databases is None else databases
    return ", ".join(f"{zone} ({alias})" for alias, (path, zone) in databases.items()
                     if Path(path).exists())


def _cell(value) -> str:
    if value is None:
        return ""
    return str(value).replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")


def format_tsv(cols: list[str], rows: list[tuple], truncated: bool, max_rows: int = MAX_ROWS,
               zones: str = "") -> str:
    out = ["\t".join(cols)]
    out.extend("\t".join(_cell(v) for v in row) for row in rows)
    out.append(_footer(len(rows), truncated, max_rows, zones))
    return "\n".join(out) + "\n"


def format_blocks(cols: list[str], rows: list[tuple], truncated: bool,
                  max_rows: int = MAX_ROWS, zones: str = "") -> str:
    blocks = []
    for row in rows:
        lines = []
        for c, v in zip(cols, row):
            text = "" if v is None else str(v)
            if "\n" in text:
                lines.append(f"{c}:")
                lines.extend("    " + l for l in text.split("\n"))
            else:
                lines.append(f"{c}: {text}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks + [_footer(len(rows), truncated, max_rows, zones)]) + "\n"


def _footer(n: int, truncated: bool, max_rows: int, zones: str = "") -> str:
    zone = f"; zone: {zones}" if zones else ""
    if truncated:
        return f"-- truncated: first {max_rows} rows shown; narrow the query (WHERE / LIMIT){zone}"
    return f"-- {n} row{'s' if n != 1 else ''}{zone}"
