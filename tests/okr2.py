"""OKR-2 runner: the same query gives the same output (INV-3c, AD-9).

    python3 -m tests.okr2 [--runs 3] [--save F] [--compare F]

Runs every command line of tests/okr2-queries.txt as `python3 -m kb …` and records its stdout,
stderr and exit code (as bytes). Reports each query whose output differs between runs, or
from a file saved by an earlier --save (e.g. before a rebuild), and each query whose output
breaks its command's limit (INV-8b). Exit 0 only when every query is identical and in bounds.
"""

from __future__ import annotations

import argparse
import base64
import json
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
QUERIES = REPO / "tests" / "okr2-queries.txt"

# Output limits per command (AD-7 / INV-8b), mirrored here so the runner checks the CLI's output.
SEARCH_HITS, SNIPPET_CHARS = 10, 300
SHOW_CHARS = 8000 + 1          # plus the final newline
SQL_CHARS, SQL_ROWS = 48000, 200
PATH_HOPS = 6
CITATIONS = 50


def load_queries(path: Path = QUERIES) -> list[str]:
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            lines.append(line.strip())
    return lines


def run_one(line: str) -> dict:
    proc = subprocess.run([sys.executable, "-m", "kb", *shlex.split(line)], cwd=REPO,
                          capture_output=True, timeout=600)
    return {"line": line, "exit": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}


def run_all(lines: list[str], jobs: int = 4) -> list[dict]:
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(run_one, lines))


def limit_problems(rec: dict) -> list[str]:
    """Ways a query's output breaks its command's limit (empty: within bounds)."""
    cmd = shlex.split(rec["line"])[0]
    out = rec["stdout"].decode("utf-8", "replace")
    lines = out.splitlines()
    bad = []
    if cmd == "search":
        hits = sum(1 for l in lines if l.startswith("section_id: "))
        if hits > SEARCH_HITS:
            bad.append(f"{hits} hits > {SEARCH_HITS}")
        for l in lines:
            if l.startswith("snippet: ") and len(l) - len("snippet: ") > SNIPPET_CHARS:
                bad.append(f"snippet of {len(l) - len('snippet: ')} chars > {SNIPPET_CHARS}")
    elif cmd == "show":
        if len(out) > SHOW_CHARS:
            bad.append(f"{len(out)} chars > {SHOW_CHARS}")
    elif cmd == "sql":
        if len(out) > SQL_CHARS:
            bad.append(f"{len(out)} chars > {SQL_CHARS}")
        if "--blocks" not in rec["line"] and len(lines) > SQL_ROWS + 2:
            bad.append(f"{len(lines) - 2} rows > {SQL_ROWS}")
    elif cmd == "path":
        hops = sum(1 for l in lines if l.startswith("hop: "))
        if hops > PATH_HOPS:
            bad.append(f"{hops} hops > {PATH_HOPS}")
    elif cmd == "cite-check":
        results = sum(1 for l in lines if l.startswith(("PASS ", "FAIL ")))
        if results > CITATIONS:
            bad.append(f"{results} citations > {CITATIONS}")
    return bad


def _key(rec: dict) -> tuple:
    return rec["exit"], rec["stdout"], rec["stderr"]


def _encode(records: list[dict]) -> str:
    return json.dumps([{"line": r["line"], "exit": r["exit"],
                        "stdout": base64.b64encode(r["stdout"]).decode("ascii"),
                        "stderr": base64.b64encode(r["stderr"]).decode("ascii")}
                       for r in records], indent=1, ensure_ascii=False) + "\n"


def _decode(text: str) -> list[dict]:
    return [{"line": r["line"], "exit": r["exit"], "stdout": base64.b64decode(r["stdout"]),
             "stderr": base64.b64decode(r["stderr"])} for r in json.loads(text)]


def compare(lines: list[str], runs: list[list[dict]], saved: list[dict] | None = None
            ) -> list[str]:
    """Report lines naming every query that differs or breaks a limit."""
    problems = []
    saved_by_line = {r["line"]: r for r in saved} if saved is not None else None
    for i, line in enumerate(lines):
        first = runs[0][i]
        for k, run in enumerate(runs[1:], 2):
            if _key(run[i]) != _key(first):
                problems.append(f"DIFF #{i + 1} run {k} vs run 1: {line}")
        if saved_by_line is not None:
            old = saved_by_line.get(line)
            if old is None:
                problems.append(f"DIFF #{i + 1} not in the saved file: {line}")
            elif _key(old) != _key(first):
                problems.append(f"DIFF #{i + 1} vs saved: {line}")
        for p in limit_problems(first):
            problems.append(f"LIMIT #{i + 1} {p}: {line}")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m tests.okr2", description=__doc__.split("\n")[0])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--save", default=None, help="write run 1's outputs to this file")
    ap.add_argument("--compare", default=None, help="compare run 1 with a file from --save")
    ap.add_argument("--queries", default=str(QUERIES), help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.runs < 1:
        ap.error("--runs must be 1 or more")

    lines = load_queries(Path(args.queries))
    runs = [run_all(lines) for _ in range(args.runs)]
    saved = None
    if args.compare:
        saved = _decode(Path(args.compare).read_text(encoding="utf-8"))
    if args.save:
        Path(args.save).write_text(_encode(runs[0]), encoding="utf-8")

    problems = compare(lines, runs, saved)
    for p in problems:
        print(p)
    differ = {p.split()[1] for p in problems if p.startswith("DIFF")}
    against = f"{args.runs} run{'s' if args.runs != 1 else ''}" + (
        f" and {args.compare}" if args.compare else "")
    print(f"OKR-2: {len(lines) - len(differ)}/{len(lines)} identical across {against}; "
          f"{sum(1 for p in problems if p.startswith('LIMIT'))} over a limit")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
