"""Facts read by code from the guides' sections (decisions 2 and 3 of story 1.4):

- METADATA attribute names (P3): every attribute of every `METADATA|<object>|…` line, one
  row per (section, object, attribute), citing the line's section and its first page.
- Glossaries (the EBS HRMS glossaries and the P6 glossary): term and definition by layout.
  EBS: a term line, its definition lines directly below, a blank line between entries.
  P6: a term line, a blank line, the definition lines, a blank line.
  An entry whose definition runs over a page break is joined (the term's page is cited).
  A page holding an entry that does not fit the layout is returned as a "bad" page: its
  entries are not loaded and the caller queues it as a `glossary` AI job.

Every row returned is checked against its section's stored text (key and value found after
whitespace and quote normalisation), so `kb cite-check '<section_id>' '<key>'` passes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from kb.build import pdf_sections as pdfs

GLOSSARY_TITLES = ("Glossary", "HRMS Glossary")
DEBUG = False
_TERM_MAX = 100
_CLOSED = re.compile(r"(?:[.!?)\"']|Glossary-\d+)$")
_BULLET = re.compile(r"^(?:[•\-*]\s|\d{1,2}\.\s|See(?: also)?:|Additional Information:)")


def _cite_norm(text: str) -> str:
    """The normalisation `kb cite-check` applies (curly quotes folded, whitespace collapsed)."""
    from kb.query.cite import normalise
    return normalise(text)


# ------------------------------------------------------------------------------ METADATA


def metadata_attributes(sections: list[pdfs.Section], hdl: list[tuple],
                        hdl_pages: dict[tuple[str, int], int]) -> tuple[list[dict], int]:
    """(rows, attribute names not found in their section's text).

    rows: {anchor, page, object, attribute} in section order, then first appearance; one per
    (anchor, object, attribute)."""
    text_of = {s.anchor: _cite_norm(s.text) for s in sections}
    seen: set[tuple[str, str, str]] = set()
    rows: list[dict] = []
    dropped = 0
    for anchor, pos, obj, kind, line in hdl:
        if kind != "METADATA" or not obj:
            continue
        for attr in line.split("|")[2:]:
            attr = attr.strip()
            if not attr or (anchor, obj, attr) in seen:
                continue
            seen.add((anchor, obj, attr))
            if _cite_norm(attr) not in text_of[anchor]:
                dropped += 1  # wrapped inside the name: the quote would not cite-check
                continue
            rows.append({"anchor": anchor, "page": hdl_pages[(anchor, pos)], "object": obj,
                         "attribute": attr})
    return rows, dropped


# ------------------------------------------------------------------------------ glossary


@dataclass
class _Entry:
    term: str
    page: int
    lines: list[str] = field(default_factory=list)  # definition lines
    pages: set[int] = field(default_factory=set)  # pages the entry spans


def _blocks(section: pdfs.Section) -> list[tuple[int, list[str], bool]]:
    """(page, lines, first block on its page) for each blank-line separated block."""
    out: list[tuple[int, list[str], bool]] = []
    cur: list[str] = []
    cur_page = None
    last_page = None
    lines = section.text.split("\n")
    for line, page in zip(lines + [""], section.line_pages + [None]):
        if line and cur and page != cur_page:  # a page break without a blank line
            out.append((cur_page, cur, cur_page != last_page))
            last_page, cur = cur_page, []
        if not line:
            if cur:
                out.append((cur_page, cur, cur_page != last_page))
                last_page, cur = cur_page, []
            continue
        if not cur:
            cur_page = page
        cur.append(line)
    return out


def _open(e: _Entry) -> bool:
    return not e.lines or not _CLOSED.search(e.lines[-1])


def glossary_entries(section: pdfs.Section, family: str) -> tuple[list[dict], set[int]]:
    """(entries, bad pages) of one glossary section. Entries: {term, definition, page}."""
    blocks = _blocks(section)
    # the heading printed on the first page
    while blocks and pdfs.norm(blocks[0][1][0]) in GLOSSARY_TITLES:
        page, lines, first = blocks[0]
        blocks[0] = (page, lines[1:], first)
        if not blocks[0][1]:
            blocks.pop(0)
    entries: list[_Entry] = []
    bad: set[int] = set()
    expect_def = False  # a term printed alone: the next block is its definition
    for k, (page, lines, first) in enumerate(blocks):
        prev = entries[-1] if entries else None
        last_on_page = k + 1 == len(blocks) or blocks[k + 1][0] != page

        def extend() -> None:
            prev.lines.extend(lines)
            prev.pages.add(page)

        if expect_def:
            extend()
            expect_def = False
            continue
        if prev is not None and _BULLET.match(lines[0]):
            extend()  # a list inside a definition (blank lines between its items)
            continue
        if first and prev is not None and (len(lines[0]) >= 50 or _open(prev) and (
                (len(lines) == 1 and _CLOSED.search(lines[0]))
                or (family == "ebs" and (len(lines) == 1 or lines[0][:1].islower())))):
            extend()  # definition continued over the page break
            continue
        if len(lines) == 1:
            # P6 prints a term alone above its definition block; an EBS term stands alone
            # only at the foot of a page (its definition starts the next page)
            if family == "p6" or last_on_page:
                entries.append(_Entry(term=lines[0], page=page, pages={page}))
                expect_def = True
            else:
                if DEBUG:
                    print("glossary misfit line", page, repr(lines[0]))
                bad.add(page)
            continue
        term, rest = lines[0], lines[1:]
        if term.count("(") > term.count(")") and rest:  # a term wrapped inside parentheses
            term, rest = term + " " + rest[0], rest[1:]
        entries.append(_Entry(term=term, page=page, lines=rest, pages={page}))
    text = _cite_norm(section.text)
    out: list[dict] = []
    for e in entries:
        definition = " ".join(e.lines)
        t = e.term
        ok = (0 < len(t) <= _TERM_MAX and not t.endswith((".", ",", ";", ":")) and ":" not in t
              and len(t.split()) <= 12 and definition.strip()
              and _cite_norm(t) in text and _cite_norm(definition) in text)
        if not ok:
            if DEBUG:
                print("glossary misfit", sorted(e.pages), repr(t), repr(definition[:80]))
            bad.update(e.pages)
            continue
        out.append({"term": t, "definition": pdfs.collapse(definition), "page": e.page,
                    "pages": e.pages})
    grown = True
    while grown:  # an entry running onto a misfit page makes its own pages misfits too
        grown = False
        for e in out:
            if e["pages"] & bad and not e["pages"] <= bad:
                bad |= e["pages"]
                grown = True
    out = [e for e in out if not (e["pages"] & bad)]
    for e in out:
        del e["pages"]
    return out, bad


def glossary_sections(sections: list[pdfs.Section]) -> list[pdfs.Section]:
    return [s for s in sections if s.level == 1 and s.title in GLOSSARY_TITLES]
