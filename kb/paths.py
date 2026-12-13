"""Repository paths. Everything is relative to the repository root (the folder holding kb/)."""

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCHEMA = REPO / "kb" / "schema.sql"
PUBLIC_RAW = REPO / "knowledge" / "public" / "raw"
PUBLIC_INDEX = REPO / "knowledge" / "public" / "index"
INTERNAL_INDEX = REPO / "knowledge" / "internal" / "index"

# Zone databases as attached by `kb sql` (AD-7): alias -> (path, zone).
DATABASES = {
    "pub_model": (PUBLIC_INDEX / "public-fusion-model.db", "public"),
    "pub_guides": (PUBLIC_INDEX / "public-guides.db", "public"),
    "int": (INTERNAL_INDEX / "internal.db", "internal"),
}
