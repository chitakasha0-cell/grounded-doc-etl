"""Tests for Project 07: Source-Grounded Document ETL & Ops Monitor."""

from __future__ import annotations

import unittest

from ai_core.telemetry import invoke_asgi
from grounded_etl.api import create_app
from grounded_etl.extractor import FieldGrounding, GroundedExtractor, verify_grounding
from grounded_etl.monitor import IncidentStore


class GroundedEtlTests(unittest.TestCase):
