"""`kb cite-check`: check citations against the bank (AD-6, INV-8c).

A citation is a section_id plus an optional exact quote. It passes when the section exists and,
if a quote is given, the quote appears in the section text. Both texts are normalised first:
curly quotes folded (’ ‘ to ', “ ” to "), whitespace runs collapsed to one space. Results
keep input order; at most MAX_CITATIONS citations per call.
"""

from __future__ import annotations

from pathlib import Path

from kb.query.show import find_section
from kb.query.sql import QueryError

MAX_CITATIONS = 50
_FOLD = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def normalise(text: str) -> str:
    return " ".join((text or "").translate(_FOLD).split())


def parse_lines(text: str) -> list[tuple[str, str]]:
    """One `section_id<TAB>quote` (or a bare section_id) per line; blank lines are skipped."""
    out = []
    for line in text.splitlines():
        if not line.strip():
            continue
        sid, _tab, quote = line.partition("\t")
        out.append((sid.strip(), quote))
    return out


def check(citations: list[tuple[str, str]],
          databases: dict[str, tuple[Path, str]] | None = None) -> tuple[str, bool]:
    """(output, all passed)."""
    if not citations:
        raise QueryError("refused: no citations given")
    if len(citations) > MAX_CITATIONS:
        raise QueryError(f"refused: {len(citations)} citations; at most {MAX_CITATIONS} per call")
    lines = []
    passed = 0
    for sid, quote in citations:
        try:
            s = find_section(sid, databases)
        except QueryError as exc:
            if not str(exc).startswith("no section "):
                raise  # e.g. no database found: refused, not a failed citation
            lines.append(f"FAIL {sid}; zone: n/a; reason: no such section")
            continue
        where = f"zone: {s['zone']} ({s['db']}); doc: {s['doc_id']}"
        q = normalise(quote)
        if not q:
            lines.append(f"PASS {sid}; {where}; section exists (no quote)")
            passed += 1
        elif q in normalise(s["text"]):
            lines.append(f"PASS {sid}; {where}; quote found")
            passed += 1
        else:
            lines.append(f"FAIL {sid}; {where}; reason: quote not found")
    n = len(citations)
    lines.append(f"-- {n} citation{'s' if n != 1 else ''}: {passed} pass, {n - passed} fail")
    return "\n".join(lines) + "\n", passed == n
