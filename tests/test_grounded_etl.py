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
        self.assertEqual(rec.region, "us-west-2")
        self.assertAlmostEqual(rec.impact_usd, 185.5)
        self.assertTrue(all(verify_grounding(text, g) for g in rec.groundings))

        forged = FieldGrounding(
            field_name="service",
            value="fake-svc",
            start_char=0,
            end_char=8,
            quote="fake-svc",
        )
        self.assertFalse(verify_grounding(text, forged))
