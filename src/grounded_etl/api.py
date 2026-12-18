"""FastAPI API and interactive Ops Monitor dashboard for Project 07."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from grounded_etl.extractor import FieldGrounding, GroundedExtractor, verify_grounding
from grounded_etl.monitor import IncidentStore

SAMPLE_ADVISORIES = [
    (
        "GPU Inference Spike Alert",
        (
            "Critical alert on service smart-gateway in us-east-1: reasoning traffic surge drove "
            "hourly spend to $420.50 before SLM cache routing kicked in."
        ),
    ),
    (
        "GPU Inference Spike Alert (Mirror Feed)",
        (
            "Critical alert on service smart-gateway in us-east-1: reasoning traffic surge drove "
            "hourly spend to $420.50 before SLM fallback mitigated latency."
        ),
    ),
    (
        "MCP Registry Drift Notice",
        (
            "Medium advisory on service mcp-registry in eu-central-1: 2 legacy stateful servers need "
            "migration to 2026-07-28 stateless transport; estimated migration cost $150.00."
        ),
    ),
]

_DASHBOARD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Grounded AI Ops Monitor</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 920px; background: #0f172a; color: #e2e8f0; }
    h1 { color: #38bdf8; margin-bottom: 0.25rem; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 1rem 1.25rem; margin: 1rem 0; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; background: #0ea5e9; color: #082f49; }
    mark { background: #fde047; color: #0f172a; padding: 1px 3px; border-radius: 3px; }
    pre { white-space: pre-wrap; background: #0b1120; padding: 0.75rem; border-radius: 6px; }
  </style>
</head>
<body>
  <h1>Source-Grounded AI Ops Monitor</h1>
  <p>Extracted operational records with character-offset source provenance and feed deduplication.</p>
  <div id="feed">Loading incidents...</div>
  <script>
    async function load() {
      const res = await fetch('/incidents');
      const data = await res.json();
      const root = document.getElementById('feed');
      root.innerHTML = data.incidents.map(inc => `
        <div class="card">
          <div><span class="badge">${inc.severity.toUpperCase()}</span> <strong>${inc.title}</strong> (clusters: ${inc.cluster_count})</div>
          <p>Service: <code>${inc.service}</code> | Region: <code>${inc.region}</code> | Impact: $${inc.impact_usd.toFixed(2)} | Grounded: ${inc.all_spans_verified}</p>
          <pre>${inc.source_text}</pre>
        </div>
      `).join('');
    }
    load();
  </script>
</body>
</html>"""


class IngestDocumentRequest(BaseModel):
    title: str
    source_text: str


def create_app(*, preload_demo: bool = True) -> FastAPI:
    app = FastAPI(title="Source-Grounded Document ETL & Ops Monitor", version="1.0.0")
    extractor = GroundedExtractor()
    store = IncidentStore(":memory:")

    if preload_demo:
        for title, text in SAMPLE_ADVISORIES:
            store.upsert_with_dedup(extractor.extract(title, text))

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/", response_class=HTMLResponse)
    def dashboard() -> str:
        return _DASHBOARD_HTML

    @app.post("/ingest")
    def ingest(req: IngestDocumentRequest) -> dict[str, Any]:
        record = extractor.extract(req.title, req.source_text)
        inc_id, deduplicated = store.upsert_with_dedup(record)
        return {
            "incident_id": inc_id,
            "deduplicated": deduplicated,
            "record": record.model_dump(),
        }

    @app.get("/incidents")
    def list_incidents() -> dict[str, Any]:
        return {"incidents": store.list_incidents()}

    @app.get("/incidents/{incident_id}/verify")
    def verify_incident(incident_id: str) -> dict[str, Any]:
        inc = store.get_incident(incident_id)
        if inc is None:
            raise HTTPException(status_code=404, detail="Incident not found")
        checks = [
            {
                "field_name": g["field_name"],
                "verified": verify_grounding(inc["source_text"], FieldGrounding.model_validate(g)),
            }
            for g in inc["groundings"]
        ]
        return {"incident_id": incident_id, "checks": checks}

    return app


app = create_app(preload_demo=True)
