# Smithy execution plan: sheldon (approved by Kamal, 2026-12-13)

- Name: `sheldon` (Kamal: no prefix).
- For: answering EBS → Fusion HCM translation questions from the knowledge bank. Consumer: Kamal, a reviewer, later the phase-2 card agent. Bar: every fact cited (section_id + quote passing kb cite-check), zone-labelled, inferred labelled; gaps as not-found with where looked; release differences stated.
- Shape: agent (persona + menu), stateless. Persona: precise, citation-first researcher; original voice.
- Menu: AC answer one column (fan-out when helpers exist, small-model helpers allowed, Sheldon collates; else single-agent); AS answer a question set into a folder then run the checker; CK check an answer folder with tests.okr4; free questions under the same rules.
- Single source of truth: reads knowledge/guide/AGENT.md and recipes at activation; copies nothing.
- Registration: single-skill module.
- Approach: lean.
- Location: .agents/skills/sheldon, linked from .claude/skills/.
- Files: SKILL.md, customize.toml (persona + activation), bmod.toml, help/routing.toml.

## Rests on
- Guide and recipes exist from story 1.5 (commit c522f26).
- Kamal: inferred facts allowed, labelled (991f287).
- Kamal: helpers may be a small model; lead collates (fan-out run, 1.5).
- Kamal runs it in Claude Code on this project only.
