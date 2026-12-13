"""`kb path A B`: one shortest path between two nodes over `edges` (CAP-2, AD-7).

The path is undirected (an agent needs the join route whichever side holds the key); each hop
states the stored direction. Every database's edges are loaded once into an adjacency map;
a breadth-first search of at most MAX_HOPS hops expands neighbours in sorted
(node, kind, section_id, …) order, so the one path printed is always the same.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path

from kb.paths import DATABASES
from kb.query.sql import QueryError, connect

MAX_HOPS = 6
MAX_CANDIDATES = 20


class NoPath(Exception):
    """The nodes are not connected within MAX_HOPS hops (CLI: exit 1)."""


def _attached(databases: dict[str, tuple[Path, str]] | None) -> list[tuple[str, str]]:
    dbs = DATABASES if databases is None else databases
    return sorted((a, z) for a, (p, z) in dbs.items() if Path(p).exists())


def resolve(con, attached: list[tuple[str, str]], arg: str) -> str:
    """A node id from a node id, a bare name (PER_ALL_PEOPLE_F) or TABLE.COLUMN."""
    for alias, _z in attached:
        if con.execute(f"SELECT 1 FROM {alias}.nodes WHERE node_id = ?", (arg,)).fetchone():
            return arg
    found: set[str] = set()
    for alias, _z in attached:
        found.update(r[0] for r in con.execute(
            f"SELECT node_id FROM {alias}.nodes WHERE name = ? ORDER BY node_id", (arg.upper(),)))
    if len(found) == 1:
        return found.pop()
    if found:
        cands = sorted(found)
        raise QueryError(f"{arg!r} matches {len(cands)} nodes; give a node id: "
                         + ", ".join(cands[:MAX_CANDIDATES])
                         + (" …" if len(cands) > MAX_CANDIDATES else ""))
    raise QueryError(f"no node {arg!r} (give a node id like fusion:table:PER_ALL_PEOPLE_F, "
                     f"a table name or TABLE.COLUMN)")


def _load(con, attached: list[tuple[str, str]]) -> dict[str, list[tuple]]:
    """node -> sorted list of (neighbour, kind, section_id, direction, detail, alias, zone)."""
    adj: dict[str, list[tuple]] = {}
    for alias, _db_zone in attached:
        for src, dst, kind, detail, sid, zone in con.execute(
                f"SELECT src, dst, kind, detail, section_id, zone FROM {alias}.edges "
                f"ORDER BY src, dst, kind, detail, section_id"):
            adj.setdefault(src, []).append((dst, kind, sid, "→", detail or "", alias, zone))
            adj.setdefault(dst, []).append((src, kind, sid, "←", detail or "", alias, zone))
    for lst in adj.values():
        lst.sort()
    return adj


def find_path(a: str, b: str, databases: dict[str, tuple[Path, str]] | None = None
              ) -> tuple[str, str, list[tuple]]:
    """(start id, end id, hops); each hop is (from, to, kind, direction, detail, section_id,
    alias, zone). Raises NoPath when none is found within MAX_HOPS."""
    attached = _attached(databases)
    con = connect(databases)
    try:
        start, end = resolve(con, attached, a), resolve(con, attached, b)
        if start == end:
            return start, end, []
        adj = _load(con, attached)
    finally:
        con.close()
    parent: dict[str, tuple] = {start: None}
    frontier = deque([(start, 0)])
    while frontier:
        node, depth = frontier.popleft()
        if depth == MAX_HOPS:
            continue
        for nb, kind, sid, direction, detail, alias, zone in adj.get(node, ()):
            if nb in parent:
                continue
            parent[nb] = (node, kind, direction, detail, sid, alias, zone)
            if nb == end:
                hops = []
                cur = end
                while parent[cur] is not None:
                    prev, *rest = parent[cur]
                    hops.append((prev, cur, *rest))
                    cur = prev
                return start, end, hops[::-1]
            frontier.append((nb, depth + 1))
    raise NoPath(f"-- no path within {MAX_HOPS} hops from {start} to {end}")


def path(a: str, b: str, databases: dict[str, tuple[Path, str]] | None = None) -> str:
    start, end, hops = find_path(a, b, databases)
    blocks = []
    for k, (frm, to, kind, direction, detail, sid, alias, zone) in enumerate(hops, 1):
        stored = "stored as src → dst" if direction == "→" else "stored as dst → src"
        blocks.append("\n".join([
            f"hop: {k} of {len(hops)}",
            f"src: {frm}",
            f"dst: {to}",
            f"kind: {kind}   direction: {direction} ({stored})",
            f"detail: {detail}",
            f"section_id: {sid}",
            f"zone: {zone} ({alias})",
        ]))
    zones = ", ".join(sorted({f"{h[7]} ({h[6]})" for h in hops}))
    n = len(hops)
    footer = f"-- {n} hop{'s' if n != 1 else ''} from {start} to {end}"
    footer += f"; zone: {zones}" if zones else "; same node"
    return "\n\n".join(blocks + [footer]) + "\n"
