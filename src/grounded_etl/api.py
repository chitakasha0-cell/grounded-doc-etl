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
