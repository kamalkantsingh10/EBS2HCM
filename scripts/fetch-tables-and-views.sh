#!/usr/bin/env bash
# Downloads Oracle's "Tables and Views for HCM" (latest) into knowledge/public/raw.
# Polite: one request at a time, 1 second apart. Re-runnable: skips pages already saved.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/knowledge/public/raw/oracle-hcm-tables-and-views"
BASE="https://docs.oracle.com/en/cloud/saas/human-resources/oedmh"
UA="Mozilla/5.0 (X11; Linux x86_64)"
mkdir -p "$OUT/pages"
[ -f "$OUT/toc.htm" ] || curl -sf -A "$UA" "$BASE/toc.htm" -o "$OUT/toc.htm"
grep -o 'href="[^"#]*\.html' "$OUT/toc.htm" | sed 's/href="//' | sort -u > "$OUT/pages.txt"
total=$(wc -l < "$OUT/pages.txt"); n=0; failed=0
while read -r p; do
  n=$((n+1))
  [ -s "$OUT/pages/$p" ] && continue
  if ! curl -sf --retry 3 --retry-delay 5 -A "$UA" "$BASE/$p" -o "$OUT/pages/$p.part"; then
    echo "FAILED $p" >> "$OUT/fetch-errors.txt"; failed=$((failed+1)); rm -f "$OUT/pages/$p.part"
  else
    mv "$OUT/pages/$p.part" "$OUT/pages/$p"
  fi
  [ $((n % 250)) -eq 0 ] && echo "$n/$total done, $failed failed"
  sleep 1
done < "$OUT/pages.txt"
echo "finished: $total pages listed, $failed failed"
