"""Repository paths. Everything is relative to the repository root (the folder holding kb/)."""

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCHEMA = REPO / "kb" / "schema.sql"
AREAS = REPO / "kb" / "config" / "areas.toml"
PUBLIC_RAW = REPO / "knowledge" / "public" / "raw"
PUBLIC_INDEX = REPO / "knowledge" / "public" / "index"
PUBLIC_WORK = REPO / "knowledge" / "public" / "work"  # ai-queue.jsonl (AD-8)
AI_OUT = PUBLIC_WORK / "ai-out"  # extraction chunk outputs before `kb ai-collect` (ignored)
PUBLIC_EXTRACTED = REPO / "knowledge" / "public" / "extracted"  # frozen AI rows (AD-8)
MODELS = REPO / "kb" / "config" / "models.toml"
EXTRACTION_PROMPTS = REPO / "kb" / "config" / "extraction"
INTERNAL_INDEX = REPO / "knowledge" / "internal" / "index"
GUIDE = REPO / "knowledge" / "guide"  # AGENT.md, sources/, recipes/ (AD-13)
OUR_IMPLEMENTATION = GUIDE / "our-implementation.toml"  # INV-7a
SOURCES_MD = (REPO / "Documents" / "planning-artifacts" / "initiative-knowledge-bank"
              / "prd-knowledge-bank" / "sources.md")  # the PRD's source list

# Zone databases as attached by `kb sql` (AD-7): alias -> (path, zone).
DATABASES = {
    "pub_model": (PUBLIC_INDEX / "public-fusion-model.db", "public"),
    "pub_guides": (PUBLIC_INDEX / "public-guides.db", "public"),
    "int": (INTERNAL_INDEX / "internal.db", "internal"),
}
