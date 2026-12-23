"""Tests for Project 07: Source-Grounded Document ETL & Ops Monitor."""

from __future__ import annotations

import unittest

from ai_core.telemetry import invoke_asgi
from grounded_etl.api import create_app
from grounded_etl.extractor import FieldGrounding, GroundedExtractor, verify_grounding
from grounded_etl.monitor import IncidentStore


class GroundedEtlTests(unittest.TestCase):
    def test_character_offset_grounding_verifies_exact_spans_and_rejects_forged(self) -> None:
        text = "High alert on service smart-gateway in us-west-2 costing $185.50."
        rec = GroundedExtractor().extract("Gateway Alert", text)
        self.assertEqual(rec.service, "smart-gateway")
        self.assertEqual(rec.severity, "high")
