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

    def __init__(self, db_path: str | Path = ":memory:", dedup_threshold: float = 0.80) -> None:
        self.db_path = str(db_path)
        self.dedup_threshold = dedup_threshold
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                service TEXT NOT NULL,
                severity TEXT NOT NULL,
                region TEXT NOT NULL,
                impact_usd REAL NOT NULL,
                summary TEXT NOT NULL,
                source_text TEXT NOT NULL,
                groundings_json TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                cluster_count INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL
            )
            """
        )
        self._conn.commit()
