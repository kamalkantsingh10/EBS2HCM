"""PDF guides (P2–P7): outline, layout pages, sections, HDL example lines, areas (CAP-3).

Standard library plus poppler only (AD-1): `pdfinfo` for the page count, `pdftohtml -xml`
for the outline (bookmarks with physical 1-based pages), `pdftotext -layout` for the text
(pages split on form feed). Raw files are only read (AD-2).

Cut rule (AD-5): every bookmark at any level is one section. On its start page the lines
after the previous cut are searched for a line equal to the bookmark title (whitespace
collapsed, curly quotes straightened, optional leading chapter number) or for the start of
a title wrapped over up to three lines. The section runs to the next bookmark's cut, so a
parent holds only its own text before its first child. A title not found on its page
starts the section at the page top (or the previous cut) and queues a `section-start` job.

P6 (no outline) is cut on its printed Contents (chapters and entries with `N-M` page
labels), mapped to physical pages through the footer labels; its chapter list is checked
against the HTML table of contents. A chapter that does not match is queued
(`section-split`) and kept as one section per page.
"""

from __future__ import annotations

import html
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

METHOD = "parsed"
ZONE = "public"


class PdfError(Exception):
    """A PDF that cannot be read; carries the page (or None) and the reason."""

    def __init__(self, reason: str, page: int | None = None):
        super().__init__(reason)
        self.reason = reason
        self.page = page


# ------------------------------------------------------------------------------ poppler


def _run(args: list[str]) -> str:
    try:
        proc = subprocess.run(args, capture_output=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PdfError(f"{args[0]} could not run: {exc}") from exc
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise PdfError(f"{args[0]} exit {proc.returncode}: {err[-1] if err else 'no message'}")
    return proc.stdout.decode("utf-8", "replace")


def pdf_page_count(path: Path) -> int:
    out = _run(["pdfinfo", str(path)])
    m = re.search(r"^Pages:\s+(\d+)\s*$", out, re.M)
    if not m:
        raise PdfError("pdfinfo printed no page count")
    return int(m.group(1))


@dataclass
class Bookmark:
    title: str
    page: int  # physical, 1-based
    level: int  # 0 = book root
    chapter: str = ""  # level-1 ancestor title (area rules); "" for the root
    path: tuple[str, ...] = ()  # titles from the root down to this bookmark


def read_outline(path: Path) -> list[Bookmark]:
    """Bookmarks in outline (document) order. An empty list when the PDF has no outline."""
    out = _run(["pdftohtml", "-xml", "-i", "-stdout", "-q", "-f", "1", "-l", "1", str(path)])
    start = out.find("<outline>")
    if start < 0:
        return []
    end = out.rfind("</outline>")
    if end < start:
        raise PdfError("outline XML is not closed")
    try:
        root = ET.fromstring(out[start:end + len("</outline>")])
    except ET.ParseError as exc:
        raise PdfError(f"outline XML does not parse: {exc}") from exc
    marks: list[Bookmark] = []

    def walk(el: ET.Element, level: int, parents: tuple[str, ...]) -> None:
        last: tuple[str, ...] | None = None
        for child in el:
            if child.tag == "item":
                title = collapse(html.unescape(child.text or ""))
                try:
                    page = int(child.get("page", ""))
                except ValueError as exc:
                    raise PdfError(f"bookmark {title!r} has no page number") from exc
                p = parents + (title,)
                chapter = p[1] if len(p) > 1 else ""
                marks.append(Bookmark(title=title, page=page, level=level, chapter=chapter, path=p))
                last = p
            elif child.tag == "outline":
                walk(child, level + 1, last if last is not None else parents)

    walk(root, 0, ())
    return marks


def read_layout_pages(path: Path, expected: int) -> list[str]:
    """Physical pages of `pdftotext -layout`, 1-based index i -> pages[i - 1]."""
    return _read_pages(path, expected, ["-layout"])


def read_plain_pages(path: Path, expected: int) -> list[str]:
    """Physical pages of plain-mode `pdftotext` (reading order: a table cell's wrapped text
    stays contiguous, where layout mode interleaves the columns)."""
    return _read_pages(path, expected, [])


def read_page(path: Path, page: int, layout: bool = False) -> str:
    """One physical page of `pdftotext` (plain or layout mode)."""
    args = ["pdftotext"] + (["-layout"] if layout else []) + \
        ["-enc", "UTF-8", "-f", str(page), "-l", str(page), str(path), "-"]
    return _run(args).split("\f")[0]


def _read_pages(path: Path, expected: int, mode: list[str]) -> list[str]:
    out = _run(["pdftotext", *mode, "-enc", "UTF-8", str(path), "-"])
    pages = out.split("\f")
    if pages and pages[-1].strip() == "":
        pages = pages[:-1]
    if len(pages) != expected:
        raise PdfError(f"pdftotext gave {len(pages)} pages, pdfinfo says {expected}")
    return pages


# ------------------------------------------------------------------------------ text helpers

_WS = re.compile(r"\s+")
_QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"',
                         " ": " ", "–": "-", "—": "-"})


def collapse(text: str) -> str:
    return _WS.sub(" ", text).strip()


def norm(text: str) -> str:
    """Matching form: quotes straightened, whitespace collapsed, case kept."""
    return collapse(text.translate(_QUOTES))


def slug(title: str) -> str:
    s = "-".join(re.findall(r"[a-z0-9]+", title.lower()))
    return s or "untitled"


def keep_line(line: str) -> str:
    """Stored form of a layout line: leading/trailing spaces stripped, 3+ spaces -> 2."""
    return re.sub(r" {3,}", "  ", line.strip())


# ------------------------------------------------------------------------------ running heads

_LABEL = r"(?:\d+-\d+|[ivxlcdm]+|Index-\d+|Glossary-\d+|[A-Z]-\d+)"
_FUSION_FOOT = re.compile(r"^(?:\d+|[ivxlcdm]+)$")
_EBS_FOOT = re.compile(rf"^(?:(?P<a>{_LABEL})(?:\s{{2,}}.*)?|.*\s{{2,}}(?P<b>{_LABEL}))$")
_P6_FOOT = re.compile(rf"^(?:(?P<a>{_LABEL})(?:\s+.*)?|.*\s(?P<b>{_LABEL}))$")
_BLANK_TEXT = re.compile(r"^(this page (is )?intentionally left blank\.?)$", re.I)


@dataclass
class PageText:
    lines: list[str]  # stored form, running header/footer dropped; blank lines kept
    label: str | None  # printed page label from the footer, if any


def strip_page(raw: str, family: str, book_head: str = "") -> PageText:
    """Drop the running header and footer of one layout page for a book family.

    fusion: 'Oracle Fusion Cloud HCM' + book title lines (a wrapped chapter title on a third,
            far-indented line), footer = page number alone.
    ebs:    footer only: label and running title separated by 2+ spaces, or a label alone.
    p6:     footer only: label and title separated by a space (label `N-M`).
    """
    lines = raw.split("\n")
    nb = [i for i, l in enumerate(lines) if l.strip()]
    drop: set[int] = set()
    label = None
    if family == "fusion" and nb and lines[nb[0]].strip().startswith("Oracle Fusion Cloud HCM"):
        drop.add(nb[0])
        if len(nb) > 1 and book_head and lines[nb[1]].strip().startswith(book_head):
            drop.add(nb[1])
            nxt = nb[1] + 1
            if nxt < len(lines) and lines[nxt].strip() and \
                    len(lines[nxt]) - len(lines[nxt].lstrip()) >= 40 and len(nb) > 3:
                drop.add(nxt)
    rest = [i for i in nb if i not in drop]
    if rest:
        last = lines[rest[-1]].strip()
        if family == "fusion":
            if _FUSION_FOOT.match(last):
                drop.add(rest[-1])
                label = last
        else:
            m = (_EBS_FOOT if family == "ebs" else _P6_FOOT).match(last)
            if m and ".." not in last:  # a Contents line ends in a label too
                drop.add(rest[-1])
                label = m.group("a") or m.group("b")
    kept = [keep_line(l) for i, l in enumerate(lines) if i not in drop]
    if all(not l or _BLANK_TEXT.match(l) for l in kept):
        kept = []
    # trim blank lines at both ends, collapse runs of blank lines to one
    out: list[str] = []
    for l in kept:
        if not l and (not out or not out[-1]):
            continue
        out.append(l)
    while out and not out[-1]:
        out.pop()
    return PageText(lines=out, label=label)


# ------------------------------------------------------------------------------ sections


@dataclass
class Section:
    anchor: str
    title: str
    heading_path: str
    page_from: int
    page_to: int
    text: str
    chapter: str
    level: int
    found: bool  # heading line found on its page
    line_pages: list[int] = field(default_factory=list)  # physical page of each text line


@dataclass
class DocResult:
    sections: list[Section] = field(default_factory=list)
    jobs: list[dict] = field(default_factory=list)  # AI queue jobs (without source/file)
    hdl: list[tuple[str, int, str | None, str, str]] = field(default_factory=list)
    # (anchor, position, object, line_kind, line_text)
    pages_in_sections: set[int] = field(default_factory=set)
    pages_blank: set[int] = field(default_factory=set)
    pages_queued: set[int] = field(default_factory=set)
    total_pages: int = 0
    notes: list[str] = field(default_factory=list)
    hdl_pages: dict[tuple[str, int], int] = field(default_factory=dict)  # (anchor, pos) -> page
    pages: list[PageText] = field(default_factory=list)  # stripped layout pages
    layout: list[str] = field(default_factory=list)  # raw layout pages (AI row checks)


_CHAPNO = re.compile(r"^(?:\d{1,2}|[A-Z])\s+")


def _match_at(lines: list[str], i: int, title: str) -> bool:
    """Does the heading `title` start at lines[i] (alone, numbered, or wrapped over ≤3 lines)?"""
    t = norm(title)
    if not t:
        return False
    cand = norm(lines[i])
    if not cand:
        return False
    variants = [cand]
    m = _CHAPNO.match(cand)
    if m:
        variants.append(cand[m.end():])
    for v in variants:
        if v == t:
            return True
        if len(v) >= 8 and t.startswith(v) and (t[len(v):len(v) + 1] in (" ", "-")
                                                or v.endswith("-")):
            joined = v
            j = i + 1
            while j < len(lines) and j <= i + 3 and len(joined) < len(t):
                nxt = norm(lines[j])
                if not nxt:
                    break
                joined = joined + nxt if joined.endswith("-") else joined + " " + nxt
                if joined == t:
                    return True
                if not t.startswith(joined):
                    break
                j += 1
    return False


def _number_line(line: str) -> bool:
    return bool(re.fullmatch(r"\d{1,2}|[A-Z]", line.strip()))


def cut_sections(marks: list[Bookmark], pages: list[PageText], *, root_title: str) -> DocResult:
    """Cut the pages into one section per bookmark (in outline order)."""
    res = DocResult(total_pages=len(pages))
    n = len(pages)
    # cut positions: (page, line index); the root starts at page 1, line 0
    cuts: list[tuple[int, int]] = []
    found: list[bool] = []
    prev = (1, 0)
    for k, bm in enumerate(marks):
        if k == 0 and bm.level == 0:
            cuts.append((1, 0))
            found.append(True)
            prev = (1, 0)
            continue
        page = min(max(bm.page, 1), n)
        lines = pages[page - 1].lines
        start = prev[1] if prev[0] == page else 0
        hit = None
        if page >= prev[0]:
            for i in range(start, len(lines)):
                if _match_at(lines, i, bm.title):
                    hit = i
                    break
        if hit is not None:
            # a chapter number printed on its own line just above the title belongs to it
            j = hit - 1
            while j >= start and not lines[j]:
                j -= 1
            if j >= start and _number_line(lines[j]):
                hit = j
            pos = (page, hit)
        else:
            pos = (page, start) if page > prev[0] else prev
        cuts.append(pos)
        found.append(hit is not None)
        prev = pos
    kept: list[Bookmark] = []  # bookmarks that got a section, parallel to res.sections
    for k, bm in enumerate(marks):
        a = cuts[k]
        b = cuts[k + 1] if k + 1 < len(marks) else (n + 1, 0)
        text_lines: list[str] = []
        line_pages: list[int] = []
        contributed: list[int] = []
        p, i = a
        while (p, i) < b and p <= n:
            lines = pages[p - 1].lines
            stop = b[1] if p == b[0] else len(lines)
            chunk = lines[i:stop]
            if any(chunk):
                contributed.append(p)
                if text_lines and text_lines[-1]:
                    text_lines.append("")
                    line_pages.append(p)
                text_lines.extend(chunk)
                line_pages.extend([p] * len(chunk))
            p, i = p + 1, 0
        while text_lines and not text_lines[-1]:
            text_lines.pop()
            line_pages.pop()
        while text_lines and not text_lines[0]:
            text_lines.pop(0)
            line_pages.pop(0)
        text = "\n".join(text_lines)
        if not text.strip():
            if not bm.title:  # untitled and empty: no section (never store text not on the page)
                continue
            text = bm.title
            line_pages = [a[0] if a[0] <= n else n]
        kept.append(bm)
        res.pages_in_sections.update(contributed)
        res.sections.append(Section(
            anchor="", title=bm.title, heading_path=" > ".join(bm.path),
            page_from=a[0] if a[0] <= n else n,
            page_to=max(contributed) if contributed else min(a[0], n),
            text=text, chapter=bm.chapter, level=bm.level, found=found[k],
            line_pages=line_pages))
    # anchors: slug of the title, -2, -3 … in document order (AD-4)
    seen: dict[str, int] = {}
    for s in res.sections:
        base = slug(s.title)
        seen[base] = seen.get(base, 0) + 1
        s.anchor = base if seen[base] == 1 else f"{base}-{seen[base]}"
    # a later bookmark whose anchor collides with an earlier "-2" form: make unique
    used: set[str] = set()
    for s in res.sections:
        a, k = s.anchor, 2
        while s.anchor in used:
            s.anchor = f"{a}-{k}"
            k += 1
        used.add(s.anchor)
    for s, bm in zip(res.sections, kept):
        if not s.found:
            res.jobs.append({"page": min(max(bm.page, 1), n), "kind": "section-start",
                             "anchor": s.anchor,
                             "why": f"bookmark title {bm.title!r} not found on page {bm.page}; "
                                    "section starts at the page top"})
    res.pages_blank = {p for p in range(1, n + 1) if not pages[p - 1].lines}
    return res


# ------------------------------------------------------------------------------ P6 (no outline)

_LEADER = re.compile(r"^(?P<title>.*?)\s*\.{2,}\s*(?P<label>\d+-\d+)\s*$")
_CHAPTER = re.compile(r"^(?P<no>\d{1,2})\s+(?P<title>\S.*)$")


def parse_contents(pages: list[PageText], first: int, last: int) -> list[dict]:
    """Printed Contents -> [{'no', 'title', 'entries': [(title, label)]}] in order."""
    chapters: list[dict] = []
    pending = ""
    for p in range(first, last + 1):
        for line in pages[p - 1].lines:
            if not line or line == "Contents":
                pending = ""
                continue
            m = _LEADER.match(line)
            if m:
                title = norm((pending + " " + m.group("title")).strip())
                pending = ""
                if chapters:
                    chapters[-1]["entries"].append((title, m.group("label")))
                continue
            c = _CHAPTER.match(line)
            if c and not pending and int(c.group("no")) == len(chapters) + 1:
                chapters.append({"no": int(c.group("no")), "title": norm(c.group("title")),
                                 "entries": []})
                continue
            pending = (pending + " " + line).strip()
    return chapters


def toc_chapters(toc_html: str) -> list[tuple[int, str]]:
    """Chapter list ("N Title") from the HTML table of contents."""
    out = []
    for piece in re.split(r"<[^>]+>", toc_html):  # one text node per piece
        m = re.fullmatch(r"(\d{1,2})\s+(\S.*)", norm(html.unescape(piece)))
        if m and int(m.group(1)) == len(out) + 1:
            out.append((int(m.group(1)), norm(m.group(2))))
    return out


def label_pages(pages: list[PageText]) -> dict[str, int]:
    """Footer label -> physical page; a page without a label continues its predecessor's."""
    labels: dict[str, int] = {}
    prev = None
    for p, pt in enumerate(pages, 1):
        lab = pt.label
        if lab is None and prev is not None:
            m = re.fullmatch(r"(\d+|Glossary|Index|[A-Z])-(\d+)", prev)
            if m:
                lab = f"{m.group(1)}-{int(m.group(2)) + 1}"
        if lab is not None:
            labels.setdefault(lab, p)
        prev = lab
    return labels


def p6_outline(pages: list[PageText], *, book_title: str, contents: tuple[int, int],
               toc: list[tuple[int, str]]) -> tuple[list[Bookmark], dict[int, dict], list[str]]:
    """Bookmarks for a book without outline, built from its printed Contents.

    Returns (bookmarks, mismatched chapters by number, notes). Mismatched chapters keep one
    bookmark per page (title '<chapter> (page N)') and are queued by the caller.
    """
    chapters = parse_contents(pages, contents[0], contents[1])
    labels = label_pages(pages)
    toc_map = dict(toc)
    notes: list[str] = []
    marks = [Bookmark(title=book_title, page=1, level=0, chapter="", path=(book_title,))]
    first_ch = labels.get("1-1", contents[1] + 1)
    for p in range(contents[1] + 1, first_ch):  # Preface between Contents and chapter 1
        if pages[p - 1].lines and norm(pages[p - 1].lines[0]) == "Preface":
            marks.append(Bookmark("Preface", p, 1, "Preface", (book_title, "Preface")))
            break
    mismatched: dict[int, dict] = {}
    starts: list[tuple[int, int]] = []  # (chapter no, first page)
    for ch in chapters:
        no = ch["no"]
        page = labels.get(f"{no}-1")
        if page is None:  # its pages cannot be found, so they cannot be queued either
            raise PdfError(f"P6 Contents chapter {no} {ch['title']!r}: no page labelled {no}-1")
        ok = page is not None and toc_map.get(no) == ch["title"]
        if not ok:
            why = (f"chapter {no} {ch['title']!r}: "
                   + ("no page labelled " + f"{no}-1" if page is None else
                      f"toc.htm has {toc_map.get(no)!r}"))
            mismatched[no] = {"title": ch["title"], "why": why}
            notes.append(why)
        if page is not None:
            starts.append((no, page))
    if len(toc) != len(chapters):
        notes.append(f"Contents lists {len(chapters)} chapters, toc.htm {len(toc)}")
        for no, title in toc:
            if no not in {c['no'] for c in chapters}:
                raise PdfError(f"toc.htm chapter {no} {title!r} not in the printed Contents")
    gloss = labels.get("Glossary-1")
    ends = {no: (starts[k + 1][1] - 1 if k + 1 < len(starts) else
                 (gloss - 1 if gloss else len(pages)))
            for k, (no, _p) in enumerate(starts)}
    for ch in chapters:
        no, title = ch["no"], ch["title"]
        page = dict(starts).get(no)
        if page is None:
            continue
        path = (book_title, title)
        if no in mismatched:
            mismatched[no]["pages"] = (page, ends[no])
            for p in range(page, ends[no] + 1):
                t = f"{title} (page {p})"
                marks.append(Bookmark(t, p, 1, title, (book_title, t)))
            continue
        marks.append(Bookmark(title, page, 1, title, path))
        for etitle, label in ch["entries"]:
            ep = labels.get(label)
            if ep is None:
                notes.append(f"chapter {no}: entry {etitle!r} label {label} not on any page")
                ep = page
            marks.append(Bookmark(etitle, ep, 2, title, path + (etitle,)))
    if gloss:
        marks.append(Bookmark("Glossary", gloss, 1, "Glossary", (book_title, "Glossary")))
    return marks, mismatched, notes


# ------------------------------------------------------------------------------ HDL lines

_HDL_START = re.compile(r"^(METADATA|MERGE|DELETE)\|")
_HDL_SET = re.compile(r"^SET [A-Z][A-Z0-9_]+\b")
_HDL_COMMENT = re.compile(r"^COMMENT\s")


def _kind(line: str) -> str | None:
    m = _HDL_START.match(line)
    if m:
        return m.group(1)
    if _HDL_SET.match(line):
        return "SET"
    if _HDL_COMMENT.match(line):
        return "COMMENT"
    return None


def hdl_lines(text: str) -> list[tuple[str | None, str, str]]:
    """Logical HDL example lines in a section's text: (object, line_kind, line_text).

    A physical line that does not start with a keyword continues the previous HDL line when
    the previous piece ends with '|' or the new piece holds a '|'. A data line (MERGE or
    DELETE) is also held to the pipe count of the current METADATA line of its object: it
    takes a piece only while the joined line has no more pipes than that METADATA line; while
    it has fewer, it also takes a piece without '|' that directly follows (same page).
    Blank lines (a page break) are skipped only while a data line has fewer pipes than its
    METADATA line, or while a METADATA line ends with '|'. Pieces are joined with nothing
    after a '|', else with one space (the PDF wraps at '|' or at a space).
    """
    return [(obj, kind, line) for _i, obj, kind, line in hdl_lines_at(text)]


def hdl_lines_at(text: str) -> list[tuple[int, str | None, str, str]]:
    """hdl_lines with the index of each logical line's first physical line in the text."""
    lines = [l.strip() for l in text.split("\n")]
    out: list[tuple[int, str | None, str, str]] = []
    meta_pipes: dict[str, int] = {}
    i = 0
    while i < len(lines):
        kind = _kind(lines[i])
        if kind is None:
            i += 1
            continue
        cur = lines[i]
        j = i + 1
        obj = None
        if kind in ("METADATA", "MERGE", "DELETE"):
            obj = cur.split("|")[1]
            limit = meta_pipes.get(obj) if kind != "METADATA" else None
            while j < len(lines):
                k = j
                while k < len(lines) and not lines[k]:
                    k += 1
                if k == len(lines):
                    break
                if k > j:  # blank line(s) in between
                    if limit is not None and cur.count("|") >= limit:
                        break
                    if limit is None and not (kind == "METADATA" and cur.endswith("|")):
                        break
                nxt = lines[k]
                if _kind(nxt) is not None:
                    break
                # a data line short of its METADATA's pipes also takes a pipe-less piece
                # wrapped at a space inside its last field (same page: no blank between)
                short = limit is not None and k == j and cur.count("|") < limit
                if not (cur.endswith("|") or "|" in nxt or short):
                    break
                if k > j and "|" not in nxt:  # across a break, only a piece holding a '|'
                    break
                if limit is not None and cur.count("|") + nxt.count("|") > limit:
                    break
                cur = cur + nxt if cur.endswith("|") else cur + " " + nxt
                j = k + 1
            if kind == "METADATA":
                meta_pipes[obj] = cur.count("|")
        out.append((i, obj, kind, cur))
        i = j
    return out


# ------------------------------------------------------------------------------ areas


def area_for(chapter: str, doc_areas: dict) -> str:
    """Area of a section: its chapter's rule, else the document default (AD-10)."""
    return doc_areas.get("chapters", {}).get(chapter) or doc_areas["default"]


# ------------------------------------------------------------------------------ one PDF


def process_pdf(path: Path, *, family: str, book_head: str, root_title: str,
                p6: dict | None = None, part_number: str | None = None) -> DocResult:
    """Read one PDF and cut it. Raises PdfError with page and reason on failure.

    `part_number`, when given, must be printed on one of the first six pages (it is the
    part number the documents table records for this PDF).
    """
    total = pdf_page_count(path)
    raw_pages = read_layout_pages(path, total)
    if part_number and not any(part_number in t for t in raw_pages[:6]):
        raise PdfError(f"part number {part_number} not printed on pages 1-6")
    pages = [strip_page(t, family, book_head) for t in raw_pages]
    mismatched: dict[int, dict] = {}
    notes: list[str] = []
    if p6 is not None:
        marks, mismatched, notes = p6_outline(pages, book_title=root_title,
                                              contents=p6["contents"], toc=p6["toc"])
    else:
        marks = read_outline(path)
        if not marks:
            raise PdfError("PDF has no outline (bookmarks)")
        if marks[0].level != 0 or sum(1 for m in marks if m.level == 0) != 1:
            raise PdfError("outline does not have exactly one root bookmark")
    res = cut_sections(marks, pages, root_title=root_title)
    res.pages = pages
    res.layout = raw_pages
    res.notes.extend(notes)
    for no, info in sorted(mismatched.items()):
        if "pages" not in info:
            continue
        for p in range(info["pages"][0], info["pages"][1] + 1):
            res.jobs.append({"page": p, "kind": "section-split", "anchor": None,
                             "why": f"P6 Contents chapter not matched to toc.htm: {info['why']}"})
            res.pages_queued.add(p)
    # HDL is Fusion's loader: only the Fusion guides print HDL examples (the EBS books'
    # SQL*Plus `SET` lines are not HDL)
    for s in (res.sections if family == "fusion" else []):
        for pos, (i, obj, kind, line) in enumerate(hdl_lines_at(s.text), 1):
            res.hdl.append((s.anchor, pos, obj, kind, line))
            res.hdl_pages[(s.anchor, pos)] = s.line_pages[i]
    return res
