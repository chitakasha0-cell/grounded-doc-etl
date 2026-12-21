"""CLI demo for Project 07: Source-Grounded Document ETL & Intelligence Monitor."""

from __future__ import annotations

import argparse
import json

from grounded_etl.api import SAMPLE_ADVISORIES
from grounded_etl.extractor import GroundedExtractor
from grounded_etl.monitor import IncidentStore


def run_demo() -> dict[str, object]:
    extractor = GroundedExtractor()
    store = IncidentStore(":memory:")
    ingested = []
    for title, text in SAMPLE_ADVISORIES:
        rec = extractor.extract(title, text)
        inc_id, dedup = store.upsert_with_dedup(rec)
        ingested.append({"title": title, "incident_id": inc_id, "deduplicated": dedup})
    return {
        "project": "07-grounded-doc-etl",
        "ingestion_events": ingested,
        "clustered_incidents": [
            {
                "incident_id": i["incident_id"],
                "service": i["service"],
                "severity": i["severity"],
                "impact_usd": i["impact_usd"],
                "cluster_count": i["cluster_count"],
                "all_spans_verified": i["all_spans_verified"],
                "groundings": i["groundings"],
            }
            for i in store.list_incidents()
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Source-Grounded ETL & Ops Monitor CLI")
    parser.add_argument("--demo", action="store_true", help="Run grounded extraction + dedup demo")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(run_demo(), indent=2))


if __name__ == "__main__":
    main()
