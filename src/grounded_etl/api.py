"""FastAPI API and interactive Ops Monitor dashboard for Project 07."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from grounded_etl.extractor import FieldGrounding, GroundedExtractor, verify_grounding
from grounded_etl.monitor import IncidentStore
