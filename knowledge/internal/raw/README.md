# knowledge/internal/raw — TEST DATA ONLY

**Everything in this folder is TEST data. None of it is company data, and none of it was
exported from our own Oracle E-Business Suite R12 or Fusion system.** The project has no real
internal data yet; these sources stand in for it so the pipeline can be built and tested.
Replace them with real company exports when those exist. Each folder has a SOURCE.md with
origin, URL, licence and download date (2026-12-13).

- `test-poc-inf2pyspark/` — hand-made test fixtures (R12/Fusion column, flexfield, lookup CSVs, queries, notes) copied unchanged from the earlier POC-Inf2PySpark project; not Oracle content.

Internal means information about the organisation's actual implementation. Anything downloadable online (including through an Oracle account) is public and lives in `knowledge/public/raw/`.

## Searched for but not obtained (2026-12-13)
- Oracle EBS eTRM (full R12 table/column descriptions, etrm.oracle.com) and EBS data-model notes: My Oracle Support login required; skipped.
- GitHub code search (would find DDL/column lists): needs a GitHub login for the API; grep.app returned HTTP 429. Only repository-name search was used.
- No public repository with R12 HR DDL or a column dictionary for the core HR tables was found. Rejected: QuintonMcReynolds/oracle-ebs-finhr-lab ("simplified learning model, not Oracle's product code", no licence), alantelford/ebs_schema_notes (1.8 KB XML, Projects tables, almost no HR).
- Enginatics example outputs (www.enginatics.com/example/...): HTTP 403.
