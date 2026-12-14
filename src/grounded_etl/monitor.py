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

    def upsert_with_dedup(self, record: IncidentRecord) -> tuple[str, bool]:
        """Insert record or merge into an existing semantically similar cluster.

        Returns `(incident_id, deduplicated)`.
        """
        vec = embed_text(f"{record.service} {record.region} {record.source_text}")
        rows = self._conn.execute(
            "SELECT incident_id, service, embedding_json FROM incidents"
        ).fetchall()

        for row in rows:
            if row["service"] != record.service:
                continue
            existing_vec = json.loads(row["embedding_json"])
            if cosine_similarity(vec, existing_vec) >= self.dedup_threshold:
                now = datetime.now(UTC).isoformat()
                self._conn.execute(
                    """
                    UPDATE incidents
                    SET cluster_count = cluster_count + 1, updated_at = ?
                    WHERE incident_id = ?
                    """,
                    (now, row["incident_id"]),
                )
                self._conn.commit()
                return str(row["incident_id"]), True

        now = datetime.now(UTC).isoformat()
        self._conn.execute(
            """
            INSERT INTO incidents (
                incident_id, title, service, severity, region, impact_usd,
                summary, source_text, groundings_json, embedding_json, cluster_count, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                record.incident_id,
                record.title,
                record.service,
                record.severity,
                record.region,
                record.impact_usd,
                record.summary,
                record.source_text,
                json.dumps([g.model_dump() for g in record.groundings]),
                json.dumps(vec),
                now,
            ),
        )
        self._conn.commit()
        return record.incident_id, False

    def list_incidents(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM incidents ORDER BY updated_at DESC"
        ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            groundings = [FieldGrounding.model_validate(g) for g in json.loads(r["groundings_json"])]
            out.append(
                {
                    "incident_id": r["incident_id"],
                    "title": r["title"],
                    "service": r["service"],
                    "severity": r["severity"],
                    "region": r["region"],
                    "impact_usd": r["impact_usd"],
                    "summary": r["summary"],
                    "source_text": r["source_text"],
                    "groundings": [g.model_dump() for g in groundings],
                    "all_spans_verified": all(
                        verify_grounding(r["source_text"], g) for g in groundings
                    ),
                    "cluster_count": r["cluster_count"],
                    "updated_at": r["updated_at"],
                }
            )
        return out

    def get_incident(self, incident_id: str) -> dict[str, Any] | None:
        return next((i for i in self.list_incidents() if i["incident_id"] == incident_id), None)
