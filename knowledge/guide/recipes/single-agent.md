# Recipe: single agent (no helpers)

Hand-written (AD-13). For runtimes without subagents, or a single model that answers one
EBS column on its own. Same steps as [fan-out.md](fan-out.md), done in turn by one agent.

## Steps

1. Read [../AGENT.md](../AGENT.md): "Our implementation" (note which values are
   unconfirmed), the releases, the commands, the schema cheat-sheet and the answer format.
2. Read [search.md](search.md). Pick the column's default area from its prefix table.
3. Write a short plan: for each of the five card lines (EBS meaning, Fusion holds it,
   HDL attribute, Extract reads, Back to EBS), which source and which first `kb` command.
4. Work the card lines in order. For each:
   - facts first: one or two `kb sql` queries on the fact tables named in search.md;
   - then prose: `kb search "<2-3 words>" --doc <doc_id>`;
   - `kb show` only the one or two sections you will cite; copy a short exact quote that
     states the fact itself (a sentence or grid row that says it), not just a name;
   - keep a running list of every section you opened;
   - budget: about 15 `kb` commands per card line. When it is spent, write not-found with
     the commands you ran.
5. Put all citations in one scratch file outside the repository (e.g. in the system temp
   dir), `section_id<TAB>quote` per line, with your file tool, and run `kb cite-check --file F` once. Fix or drop each FAIL.
6. Write the answer in the format of AGENT.md ("Answer format"):

```text
# Q<nn> <TABLE.COLUMN>
## EBS meaning
- fact: <one sentence> [public]
  cite: <section_id> | "<exact quote>"
## Fusion holds it
...
## HDL attribute
...
## Extract reads
...
## Back to EBS
...
internal: no internal confirmation
release: ours Fusion 26D (unconfirmed), EBS 12.2 (unconfirmed); <sources that differ>
opened: <every section you opened, comma separated>
```

## Rules

- Only `kb` commands (`kb X` is `python3 -m kb X` from the repository root). Never open raw
  files or database files.
- One fact per line, each with its zone and at least one `cite:` line.
- A fact you combined yourself is "inferred": say so in its text.
- Two sources that disagree: report both, cited; never choose silently.
- Not found is a correct answer when it names where you looked.
- Keep the context small: no `kb show` "just to see"; prefer `kb sql` with few columns and
  a `LIMIT`.
