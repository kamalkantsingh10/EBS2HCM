"""`kb show <section_id>`: one section with its document title, part number and release (AD-6/7).

Output is at most MAX_CHARS characters per call; longer sections are split into parts
on line boundaries and read with --page N.
"""

from __future__ import annotations

from pathlib import Path

from kb.paths import DATABASES
from kb.query.sql import QueryError, connect

MAX_CHARS = 8000


def _chunks(text: str, size: int) -> list[str]:
    parts: list[str] = []
    cur = ""
    for line in text.split("\n"):
        while len(line) > size:  # a single line longer than a part
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(line[:size])
            line = line[size:]
        candidate = line if not cur else cur + "\n" + line
        if len(candidate) > size:
            parts.append(cur)
            cur = line
        else:
            cur = candidate
    parts.append(cur)
    return parts


def find_section(section_id: str, databases: dict[str, tuple[Path, str]] | None = None) -> dict:
    con = connect(databases)
    try:
        aliases = [a for a, (path, _z) in (databases or DATABASES).items() if Path(path).exists()]
        for alias in aliases:
            row = con.execute(
                f"SELECT s.section_id, s.zone, d.title, d.doc_id, d.part_number, d.release, "
                f"s.heading_path, s.source_file, s.page_from, s.page_to, s.text "
                f"FROM {alias}.sections s JOIN {alias}.documents d ON d.doc_id = s.doc_id "
                f"WHERE s.section_id = ? ORDER BY s.section_id",
                (section_id,),
            ).fetchone()
            if row:
                keys = ("section_id", "zone", "doc_title", "doc_id", "part_number", "release",
                        "heading_path", "source_file", "page_from", "page_to", "text")
                return {**dict(zip(keys, row)), "db": alias}
    finally:
        con.close()
    raise QueryError(f"no section {section_id!r}")


def show(section_id: str, page: int = 1, max_chars: int = MAX_CHARS,
         databases: dict[str, tuple[Path, str]] | None = None) -> str:
    s = find_section(section_id, databases)
    pages = "n/a" if s["page_from"] is None else (
        f"{s['page_from']}" if s["page_to"] in (None, s["page_from"])
        else f"{s['page_from']}-{s['page_to']}")

    def header(k: int, n: int) -> str:
        return "\n".join([
            f"section_id: {s['section_id']}",
            f"zone: {s['zone']}",
            f"document: {s['doc_title']} ({s['doc_id']})",
            f"part number: {s['part_number'] or ''}",
            f"release: {s['release'] or ''}",
            f"heading: {s['heading_path']}",
            f"source: {s['source_file']}",
            f"pages: {pages}",
            f"part: {k} of {n}" + (" (use --page N)" if n > 1 else ""),
            "",
            "",
        ])

    body_size = max_chars - len(header(99999, 99999))
    parts = _chunks(s["text"], body_size)
    if not 1 <= page <= len(parts):
        raise QueryError(f"--page {page} out of range: section has {len(parts)} part(s)")
    out = header(page, len(parts)) + parts[page - 1]
    assert len(out) <= max_chars
    return out + "\n"
