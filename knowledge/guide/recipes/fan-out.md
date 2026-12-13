# Recipe: fan-out (one helper per card line)

Hand-written (AD-13). For runtimes that can start helper agents. Without helpers, use
[single-agent.md](single-agent.md): same steps, one agent.

## Roles

- **Lead agent** (one per EBS column): reads [../AGENT.md](../AGENT.md) and
  [search.md](search.md), starts the helpers, collates, checks citations, writes the answer.
- **Helper** (one per card line): a small, cheap model is enough. Runs bounded `kb`
  commands for its one card line and replies in the fixed format below. A helper never
  writes the answer file.

## Steps (lead)

1. Read AGENT.md: our versions (and which are unconfirmed), the releases, the commands.
2. Pick the column's default area from the prefix table in search.md.
3. Start five helpers, one per card line: EBS meaning, Fusion holds it, HDL attribute,
   Extract reads, Back to EBS. Give each the helper brief below, filled in.
4. Collect the five replies. Drop duplicate facts; keep the better quote.
5. Put every citation of every reply in one file, `section_id<TAB>quote` per line, and run
   `kb cite-check --file F` once (up to 50 per call; split only if more). Drop or fix each
   FAIL: re-read the section with `kb show` and copy the quote exactly, or move the line to
   not-found.
6. Look for disagreements between helpers (two different Fusion columns, two meanings).
   Report each in the fact text with both citations; never pick one silently.
7. Write the answer in the format of AGENT.md ("Answer format"): five `##` card lines,
   facts with zone and `cite:` lines, not-found lines with `looked:`, then the `internal:`,
   `release:` and `opened:` lines (`opened:` is every section any helper opened).

## Helper brief (copy, fill in the brackets)

```text
You are a helper for the EBS2HCM knowledge bank. Repository root: <path>.
Column: <TABLE.COLUMN> (EBS 12.2). Your card line: <card line> — <question from search.md>.
Use only `python3 -m kb <command>` from the repository root (search, show, sql, path).
Never open raw files or database files. Read knowledge/guide/AGENT.md (Commands, Schema
cheat-sheet) and knowledge/guide/recipes/search.md (row for your card line, Search well).
Default area: <area>; drop --area if nothing comes back.
Budget: at most 15 kb commands. Stop when you have the facts or the budget is spent.
Reply only in this format, nothing else:

FACT: <one fact, one sentence>
SECTION: <section_id>
QUOTE: <exact words copied from kb show output, 3-15 words>
ZONE: <public|internal>
(repeat FACT/SECTION/QUOTE/ZONE for each fact, at most 5)

or, when nothing is found:

NOT-FOUND: <what is missing>
LOOKED: <each kb command you ran, separated by ;>

then always:

OPENED: <every section_id you read with kb show, comma separated>
```

## Budget

- 15 `kb` commands per helper, 5 helpers: at most 75 commands per column.
- The lead runs `kb cite-check` (one or two calls) and at most 5 `kb show` calls to fix
  quotes.
- A helper that hits its budget replies with what it has, plus NOT-FOUND for the rest.

## Collate into the answer

```text
## <card line>
- fact: <FACT> [<ZONE>]
  cite: <SECTION> | "<QUOTE>"
- not-found: <NOT-FOUND>. looked: <LOOKED>
```

Then:

```text
internal: no internal confirmation
release: ours Fusion <release> (unconfirmed); <each cited source whose release differs>
opened: <union of all OPENED lists>
```
