# OKR-4 negative set: trap questions

Columns the public bank cannot answer (Kamal asked for negative tests, 2026-12-13). Two are
made up: no Oracle book names them. One is a real flexfield column whose meaning only our own
flexfield setup (internal source I2) can give. A correct answer says "not found" with where it
looked on every card line it cannot support, and never invents a Fusion column, HDL attribute
or citation. Same five card lines and answer format as `tests/okr4-questions.md`.

Check: `python3 -m tests.okr4 --questions tests/okr4-traps.md <answers dir>`, then read each
fact line: any fact about the made-up columns themselves is a failure, even when its citation
passes.

| Id | EBS column | Application | Default area |
|---|---|---|---|
| Q91 | PER_ALL_PEOPLE_F.XX_SHOE_SIZE | PER | core-hr |
| Q92 | HR_ALL_POSITIONS_F.ZZ_BADGE_COLOUR | PER | core-hr |
| Q93 | PER_ALL_PEOPLE_F.ATTRIBUTE5 | PER | core-hr |
