"""Runtime configuration, loaded from environment variables / .env.

Adapted from aeroproof-ai @ 4e4e560 (aeroproof/config.py); see
docs/decisions/0001-engine-reuse.md. Changes: GXPROOF_ prefix, a single
data directory holding several source kinds instead of one policy folder.

Nothing here requires an API key. The defaults run fully offline so the
prototype can be exercised without credentials; the Anthropic path is
enabled only when ANTHROPIC_API_KEY is present and GXPROOF_LLM=anthropic.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

REPO_ROOT = Path(__file__).resolve().parent.parent

BANNER = "GxProof AI — public prototype, not validated, not for GMP use. Synthetic data only."


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    # Paths
    data_dir: Path = field(default_factory=lambda: Path(_env("GXPROOF_DATA_DIR", str(REPO_ROOT / "data"))))
    db_path: Path = field(
        default_factory=lambda: Path(_env("GXPROOF_DB_PATH", str(REPO_ROOT / ".gxproof" / "index.sqlite")))
    )

    # Chunking (markdown sources; CSV records are one chunk per row)
    chunk_chars: int = field(default_factory=lambda: int(_env("GXPROOF_CHUNK_CHARS", "900")))
    chunk_overlap: int = field(default_factory=lambda: int(_env("GXPROOF_CHUNK_OVERLAP", "150")))

    # Embeddings: "tfidf" (local, no key) or "voyage" (needs VOYAGE_API_KEY)
    embedder: str = field(default_factory=lambda: _env("GXPROOF_EMBEDDER", "tfidf"))
    voyage_model: str = field(default_factory=lambda: _env("VOYAGE_MODEL", "voyage-3"))

    # LLM: "none" (extractive, no key) or "anthropic" (needs ANTHROPIC_API_KEY)
    llm: str = field(default_factory=lambda: _env("GXPROOF_LLM", "none"))
    anthropic_model: str = field(default_factory=lambda: _env("ANTHROPIC_MODEL", "claude-sonnet-5-5"))
    max_tokens: int = field(default_factory=lambda: int(_env("GXPROOF_MAX_TOKENS", "900")))

    # Retrieval
    top_k: int = field(default_factory=lambda: int(_env("GXPROOF_TOP_K", "5")))
    min_score: float = field(default_factory=lambda: float(_env("GXPROOF_MIN_SCORE", "0.05")))
    # Added to the cosine score of chunks that contain a record identifier named in the
    # query (batch, deviation, CAPA, change control or SOP number). 0 disables it.
    # Default chosen from scripts/m1_ablation.py; see docs/architecture/m1-retrieval.md.
    id_boost: float = field(default_factory=lambda: float(_env("GXPROOF_ID_BOOST", "0.1")))

    # Indexing (changing these needs a re-ingest)
    # How many times the section heading is repeated in the embedded text (field weighting).
    heading_weight: int = field(default_factory=lambda: int(_env("GXPROOF_HEADING_WEIGHT", "2")))
    # "full": embed the cited rendering of a CSV record, field labels included;
    # "values": embed only the field values (labels such as "Root cause:" are left out).
    record_embed: str = field(default_factory=lambda: _env("GXPROOF_RECORD_EMBED", "full"))


def get_settings() -> Settings:
    return Settings()
