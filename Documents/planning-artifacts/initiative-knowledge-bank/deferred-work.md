- source_plan: `Documents/planning-artifacts/initiative-knowledge-bank/tickets/epic-public-bank-and-agent/tickets/story-bounded-query-commands-plan.md`
  summary: P1 holds no foreign key from PER_ALL_ASSIGNMENTS_M.PERSON_ID to PER_ALL_PEOPLE_F, so `kb path PER_ALL_ASSIGNMENTS_M PER_ALL_PEOPLE_F` takes a 4-hop route through HRE_TOUCHPT_SUMMARY.
  evidence: Found while building `kb path` (story 1.3); a source-data gap, not a query bug. Agents need a recipe for the person/assignment join, or a curated edge, before OKR-4 (story 1.5).
