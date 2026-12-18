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
