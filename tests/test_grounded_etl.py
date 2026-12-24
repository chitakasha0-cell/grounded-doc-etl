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

    def test_semantic_dedup_clusters_mirror_alerts(self) -> None:
        extractor = GroundedExtractor()
        store = IncidentStore(":memory:")
        r1 = extractor.extract(
            "Feed A",
            "Critical alert on service smart-gateway in us-east-1 with $420.50 spike.",
        )
        r2 = extractor.extract(
            "Feed B",
            "Critical alert on service smart-gateway in us-east-1 with $420.50 usage spike.",
        )
        _, d1 = store.upsert_with_dedup(r1)
        _, d2 = store.upsert_with_dedup(r2)
        self.assertFalse(d1)
        self.assertTrue(d2)
        incidents = store.list_incidents()
        self.assertEqual(len(incidents), 1)
        self.assertEqual(incidents[0]["cluster_count"], 2)

    def test_fastapi_dashboard_and_ingest_endpoints(self) -> None:
        app = create_app(preload_demo=True)
        s_html, _, html = invoke_asgi(app, "GET", "/")
        self.assertEqual(s_html, 200)
        self.assertIn("Source-Grounded AI Ops Monitor", html)

        s_inc, _, payload = invoke_asgi(app, "GET", "/incidents")
        self.assertEqual(s_inc, 200)
        self.assertEqual(len(payload["incidents"]), 2)
        inc_id = payload["incidents"][0]["incident_id"]

        s_ver, _, ver = invoke_asgi(app, "GET", f"/incidents/{inc_id}/verify")
        self.assertEqual(s_ver, 200)
        self.assertTrue(all(c["verified"] for c in ver["checks"]))

    def test_ingest_endpoint_404_and_cli_demo(self) -> None:
        from grounded_etl.cli import run_demo

        app = create_app(preload_demo=False)
        s_ing, _, res = invoke_asgi(
            app,
            "POST",
            "/ingest",
            json_body={
                "title": "Latency Incident",
                "source_text": "Medium alert on service eval-runner in ap-south-1 costing $99.00.",
            },
        )
        self.assertEqual(s_ing, 200)
        self.assertEqual(res["record"]["service"], "eval-runner")

        s_missing, _, _ = invoke_asgi(app, "GET", "/incidents/missing-id/verify")
        self.assertEqual(s_missing, 404)
        demo = run_demo()
        self.assertEqual(demo["project"], "07-grounded-doc-etl")


if __name__ == "__main__":
    unittest.main()
