---
type: epic
title: "Public bank and agent"
parent: initiative-knowledge-bank
covers: [E01, E02, CAP-1, CAP-2, CAP-3, CAP-4, CAP-6, CAP-7]
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
invariants: [INV-1, INV-3a, INV-3b, INV-3c, INV-4a, INV-5, INV-6a, INV-6d, INV-6e, INV-7a, INV-7b, INV-8a, INV-8b, INV-8c, INV-8d, INV-9a]
sources:
  - Documents/planning-artifacts/initiative-knowledge-bank/prd-knowledge-bank/prd-knowledge-bank.md
  - Documents/planning-artifacts/initiative-knowledge-bank/prd-knowledge-bank/sources.md
companions:
  - Documents/planning-artifacts/initiative-knowledge-bank/arch-spine-knowledge-bank/arch-spine-knowledge-bank.md
after: []
refined: false
risk: medium
---

# Public bank and agent

## Description

Processes every public source (P1–P7) in full, with no sampling, into the two public databases. Then puts the bounded `kb` command and an agent guide on top, so an agent answers public questions and cites document and section. This is PRD epics E01 and E02 as one epic.

## Outcome

Kamal asks a question about the Fusion or EBS data model and gets an exact answer that cites document and section, every citation passing `kb cite-check`.

## OKRs

OKR-1 (exact lookups), OKR-2 (same query, same rows), OKR-3 (extraction accuracy) and OKR-4 (agent answers) as in the PRD, section OKRs.

## Invariants

Binding: the `invariants:` list above, worded as in the PRD, section Invariants.

## Done when

- The OKR-1 lookup set passes at the PRD's Passable band or better.
- The 30 fixed queries in OKR-2 give identical rows across reruns and a rebuild (INV-3c).
- Every page of P1–P7 is accounted for in the build reports: loaded, skipped with a reason, or queued.
- The agent answers the OKR-4 public questions with citations that pass `kb cite-check` (INV-8c).

## Boundaries

- Non-goal: internal inputs I1–I14 (PRD E03, later epic).
- Non-goal: translation cards (phase 2).

## References

- parent — Documents/planning-artifacts/initiative-knowledge-bank/initiative-knowledge-bank.md, section Epics
- prd — Documents/planning-artifacts/initiative-knowledge-bank/prd-knowledge-bank/prd-knowledge-bank.md, section Epic map
- architecture — Documents/planning-artifacts/initiative-knowledge-bank/arch-spine-knowledge-bank/arch-spine-knowledge-bank.md

## Notes

- Decision (Kamal, 2026-12-13): one epic for E01 + E02; stories stay thin and are refined at pickup.
