"""OKR-4 checker: an agent's answers to the public question set, as a pass/fail citation report.

    python3 -m tests.okr4 <answers dir>

Reads every Q*.md in the directory (one answer per question of tests/okr4-questions.md, in the
format of knowledge/guide/AGENT.md "Answer format") and checks:
- the header names a question of the set (`# Qnn TABLE.COLUMN`, column as in the set);
- the five card lines are present, each with at least one fact or not-found line;
- every fact ends with its zone ([public] or [internal]) and has at least one
  `cite: section_id | "quote"` line (INV-6a);
- every not-found line says where it looked (`looked:` and a non-empty list);
- the answer cites an internal fact or says "no internal confirmation" (INV-6d);
- a `release:` line is present (INV-7b);
- every citation passes `kb cite-check` (run as `python3 -m kb cite-check --file`, 50 per call).

Prints one row per answer (facts, not-found, citations passed, sections opened but not cited,
result), the reasons for each failure, the FAIL lines of kb cite-check, then the counter-metrics
(not-found lines; sections opened but not cited). Exit 0 when every answer passes and every
citation passes, 1 otherwise, 2 when the directory or question set cannot be read.
- a release: line that names each cited source whose release differs from ours (INV-7b);
- each fact's zone label matches the zone its citations resolve to; no [internal] fact while
  no internal database exists (its citation cannot resolve).
Every question of the set must be answered; --partial allows a subset (the fan-out set).
--questions FILE checks against another set (default tests/okr4-questions.md).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
QUESTIONS = REPO / "tests" / "okr4-questions.md"
CARD_LINES = ("EBS meaning", "Fusion holds it", "HDL attribute", "Extract reads", "Back to EBS")
BATCH = 50  # kb cite-check: at most 50 citations per call

_HEADER = re.compile(r"^#\s+(Q\d{2})\s+([A-Z0-9_$#]+\.[A-Z0-9_$#]+)\s*$")
_ZONE = re.compile(r"\[(public|internal)\]\s*$")
_CITE = re.compile(r'^cite:\s*(\S+)\s*\|\s*"(.*)"\s*$')
_LOOKED = re.compile(r"\blooked:\s*(\S.*)$", re.S)


@dataclass
class Item:
    kind: str           # fact | not-found
    line: int
    text: str
    cites: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Answer:
    path: Path
    qid: str = ""
    column: str = ""
    cards: dict[str, list[Item]] = field(default_factory=dict)
    internal: str | None = None
    release: str | None = None
    opened: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    @property
    def facts(self) -> list[Item]:
        return [i for items in self.cards.values() for i in items if i.kind == "fact"]

    @property
    def not_found(self) -> list[Item]:
        return [i for items in self.cards.values() for i in items if i.kind == "not-found"]

    @property
    def citations(self) -> list[tuple[str, str]]:
        return [c for f in self.facts for c in f.cites]


def load_questions(path: Path = QUESTIONS) -> dict[str, str]:
    """Question id -> EBS column, from the table of tests/okr4-questions.md."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*(Q\d{2})\s*\|\s*([A-Z0-9_$#.]+)\s*\|", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def parse_answer(text: str, path: Path = Path("-")) -> Answer:
    """Parse one answer file; format problems are collected in Answer.problems."""
    a = Answer(path)
    lines = text.splitlines()
    card: str | None = None
    item: Item | None = None
    header_seen = False
    for n, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if not line.strip():
            continue
        if not header_seen:
            m = _HEADER.match(line)
            if not m:
                a.problems.append(f"line {n}: first line must be '# Qnn TABLE.COLUMN'")
                return a
            a.qid, a.column = m.groups()
            header_seen = True
            continue
        if line.startswith("## "):
            name = line[3:].strip()
            if name not in CARD_LINES:
                a.problems.append(f"line {n}: unknown card line '{name}'")
                card = None
            elif name in a.cards:
                a.problems.append(f"line {n}: card line '{name}' given twice")
                card = name
            else:
                card = name
                a.cards[name] = []
            item = None
            continue
        key, _, rest = line.partition(":")
        if not line[0].isspace() and key in ("internal", "release", "opened"):
            rest = rest.strip()
            if key == "internal":
                a.internal = rest
            elif key == "release":
                a.release = rest
            else:
                # section ids only (doc#anchor); words such as "none (…)" are not sections
                a.opened = sorted(set(re.findall(r"\b[a-z0-9]+-[a-z0-9]+#[\w.-]+", rest)))
            item = None
            continue
        stripped = line.strip()
        if stripped.startswith(("- fact:", "- not-found:")):
            if card is None:
                a.problems.append(f"line {n}: fact or not-found outside a card line")
                item = None
                continue
            kind = "fact" if stripped.startswith("- fact:") else "not-found"
            item = Item(kind, n, stripped.split(":", 1)[1].strip())
            a.cards[card].append(item)
            continue
        if stripped.startswith("cite:"):
            m = _CITE.match(stripped)
            if item is None or item.kind != "fact":
                a.problems.append(f"line {n}: cite: line not under a fact")
            elif not m:
                a.problems.append(f"line {n}: cite: must be 'cite: section_id | \"quote\"'")
            elif not m.group(2).strip():
                a.problems.append(f"line {n}: cite: has an empty quote")
            else:
                item.cites.append((m.group(1), m.group(2)))
            continue
        if line[0].isspace() and item is not None and not item.cites:
            item.text += " " + stripped  # continuation of a fact or not-found line
            continue
        a.problems.append(f"line {n}: not in the answer format: {stripped[:60]}")
    if not header_seen:
        a.problems.append("empty answer")
    return a


def rule_problems(a: Answer, questions: dict[str, str],
                  differing: dict[str, tuple[str, str]] | None = None) -> list[str]:
    """The matrix rules: card lines, zones, citations, not-found lists, internal, release."""
    differing = {} if differing is None else differing
    out = list(a.problems)
    if a.qid and a.qid not in questions:
        out.append(f"{a.qid} is not in the question set")
    elif a.qid and questions[a.qid] != a.column:
        out.append(f"{a.qid} asks {questions[a.qid]}, the answer names {a.column}")
    for name in CARD_LINES:
        if a.qid and name not in a.cards:
            out.append(f"card line '{name}' missing")
        elif name in a.cards and not a.cards[name]:
            out.append(f"card line '{name}' has no fact or not-found line")
    for f in a.facts:
        if not _ZONE.search(f.text):
            out.append(f"line {f.line}: fact without zone ([public] or [internal])")
        if not f.cites:
            out.append(f"line {f.line}: fact without cite:")
    for nf in a.not_found:
        if not _LOOKED.search(nf.text):
            out.append(f"line {nf.line}: not-found without 'looked:' and where it looked")
    has_internal = any(_ZONE.search(f.text) and _ZONE.search(f.text).group(1) == "internal"
                       for f in a.facts)
    if not has_internal and "no internal confirmation" not in (a.internal or "").lower():
        out.append("no internal fact and no 'internal: no internal confirmation' (INV-6d)")
    if not a.release:
        out.append("no 'release:' line (INV-7b)")
    else:
        for doc in sorted({sid.split("#")[0] for sid, _q in a.citations}):
            if doc in differing:
                src, rel = differing[doc]
                if src not in a.release and rel not in a.release:
                    out.append(f"cites {doc} ({src}, release {rel}, differs from ours) but the "
                               f"release: line names neither {src} nor {rel} (INV-7b)")
    return out


def differing_releases() -> dict[str, tuple[str, str]]:
    """doc_id -> (source_id, release) for each public document whose release differs from ours
    (documents.release against knowledge/guide/our-implementation.toml, as in AGENT.md)."""
    from kb.guide import release_note, read_impl
    from kb.paths import OUR_IMPLEMENTATION
    from kb.query.sql import run_sql

    impl = {k: (v, c) for k, _l, v, c in read_impl(OUR_IMPLEMENTATION)}
    rows = []
    for db in ("pub_model", "pub_guides"):
        try:
            rows += run_sql(f"SELECT doc_id, source_id, release FROM {db}.documents "
                            "ORDER BY doc_id", max_rows=10**6)[1]
        except Exception:  # database not present
            continue
    return {d: (s, r) for d, s, r in rows
            if r and release_note(r, impl).startswith("differs")}


def internal_db_exists() -> bool:
    from kb.paths import DATABASES
    return Path(DATABASES["int"][0]).exists()


def cite_check(citations: list[tuple[str, str]]) -> list[tuple[bool, str]]:
    """(passed, kb cite-check line) per citation, in order; kb cite-check --file, 50 per call."""
    results: list[tuple[bool, str]] = []
    for i in range(0, len(citations), BATCH):
        batch = citations[i:i + BATCH]
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", encoding="utf-8",
                                         delete=False) as f:
            for sid, quote in batch:
                f.write(f"{sid}\t{quote.replace(chr(9), ' ')}\n")
            name = f.name
        try:
            proc = subprocess.run([sys.executable, "-m", "kb", "cite-check", "--file", name],
                                  cwd=REPO, capture_output=True, text=True, timeout=600)
        finally:
            Path(name).unlink()
        if proc.returncode not in (0, 1):
            raise RuntimeError(f"kb cite-check refused: {proc.stderr.strip()}")
        lines = [l for l in proc.stdout.splitlines() if l.startswith(("PASS ", "FAIL "))]
        if len(lines) != len(batch):
            raise RuntimeError(f"kb cite-check gave {len(lines)} results for {len(batch)}")
        results += [(l.startswith("PASS "), l) for l in lines]
    return results


def check_dir(answers_dir: Path, questions: dict[str, str],
              partial: bool = False) -> tuple[str, bool]:
    files = sorted(answers_dir.glob("Q*.md"))
    answers = [parse_answer(p.read_text(encoding="utf-8"), p) for p in files]
    differing = differing_releases()
    problems = {a.path: rule_problems(a, questions, differing) for a in answers}
    seen: dict[str, Path] = {}
    for a in answers:
        if not a.qid:
            continue
        if a.qid in seen:
            problems[a.path].append(f"{a.qid} answered twice ({seen[a.qid].name})")
        seen.setdefault(a.qid, a.path)
    flat = [(a, f, c) for a in answers for f in a.facts for c in f.cites]
    results = cite_check([c for _a, _f, c in flat]) if flat else []
    by_answer: dict[Path, list[tuple[bool, str]]] = {a.path: [] for a in answers}
    no_int = not internal_db_exists()
    for (a, f, _c), r in zip(flat, results):
        by_answer[a.path].append(r)
        # INV-6a: the zone label must be the zone the citation resolves to
        label = _ZONE.search(f.text)
        m = re.search(r"; zone: (public|internal)\b", r[1])
        if label and m and r[0] and label.group(1) != m.group(1):
            problems[a.path].append(f"line {f.line}: fact labelled [{label.group(1)}] cites a "
                                    f"{m.group(1)} section")
        elif label and label.group(1) == "internal" and no_int:
            problems[a.path].append(f"line {f.line}: [internal] fact but no internal database "
                                    "exists")

    out = [f"OKR-4 check of {answers_dir}: {len(answers)} answer(s) for "
           f"{len(questions)} questions", "",
           f"{'Q':<4} {'column':<44} {'facts':>5} {'not-found':>9} {'citations':>10} "
           f"{'opened-not-cited':>16}  result"]
    total_nf = total_noise = passed_answers = 0
    all_ok = bool(answers)
    details = []
    for a in answers:
        res = by_answer[a.path]
        npass = sum(ok for ok, _l in res)
        cited = {sid for sid, _q in a.citations}
        noise = len(set(a.opened) - cited)
        total_nf += len(a.not_found)
        total_noise += noise
        ok = not problems[a.path] and npass == len(res)
        passed_answers += ok
        all_ok &= ok
        out.append(f"{a.qid or a.path.stem:<4} {a.column:<44} {len(a.facts):>5} "
                   f"{len(a.not_found):>9} {f'{npass}/{len(res)}':>10} {noise:>16}  "
                   f"{'PASS' if ok else 'FAIL'}")
        for p in problems[a.path]:
            details.append(f"  {a.path.name}: {p}")
        for good, line in res:
            if not good:
                details.append(f"  {a.path.name}: {line}")
    if details:
        out += ["", "Failures:"] + details
    n_cites = len(results)
    n_pass = sum(ok for ok, _l in results)
    missing = sorted(set(questions) - {a.qid for a in answers})
    if missing and not partial:
        all_ok = False  # every question must be answered unless --partial
    out += ["", f"answers: {passed_answers}/{len(answers)} pass; citations: {n_pass}/{n_cites} "
                f"PASS (kb cite-check)",
            f"counter-metrics: not-found lines {total_nf}; sections opened but not cited "
            f"{total_noise}",
            f"not answered in this set: {', '.join(missing) if missing else 'none'}"
            + ("" if not missing or partial else " (FAIL: use --partial for a subset)")]
    return "\n".join(out) + "\n", all_ok


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m tests.okr4", description=__doc__.split("\n")[0])
    ap.add_argument("answers_dir")
    ap.add_argument("--questions", default=str(QUESTIONS),
                    help="question set (default tests/okr4-questions.md)")
    ap.add_argument("--partial", action="store_true",
                    help="allow a subset of the questions (e.g. the fan-out comparison)")
    args = ap.parse_args(argv)
    d = Path(args.answers_dir)
    if not d.is_dir():
        print(f"okr4: no such directory: {d}", file=sys.stderr)
        return 2
    try:
        questions = load_questions(Path(args.questions))
    except OSError as exc:
        print(f"okr4: cannot read the question set: {exc}", file=sys.stderr)
        return 2
    if not questions:
        print(f"okr4: no questions in {args.questions}", file=sys.stderr)
        return 2
    try:
        out, ok = check_dir(d, questions, partial=args.partial)
    except RuntimeError as exc:
        print(f"okr4: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
