"""SQLite persistence and semantic feed deduplication for operational intelligence."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ai_core.embeddings import cosine_similarity, embed_text
from grounded_etl.extractor import FieldGrounding, IncidentRecord, verify_grounding


class IncidentStore:
    """Persists grounded records and merges near-duplicate alerts into clusters."""
