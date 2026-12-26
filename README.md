# Source-Grounded Document ETL & Intelligence Monitor

Combines 2026 **source-grounded structured extraction** (inspired by `LangExtract`) with **"Build-over-Buy" internal operational monitoring** (inspired by `WorldMonitor`). Every extracted Pydantic field is anchored to an exact verified character-offset span in the raw text, deduplicated via embedding similarity, stored in SQLite, and rendered on an interactive HTML monitor dashboard.

## Features
- **Exact Character-Offset Grounding:** Every extracted `service`, `severity`, `impact_usd`, and `region` field stores `(start_char, end_char, quote)` verified directly against `source_text[start:end]`.
- **Semantic Feed Deduplication:** Clusters near-duplicate incident advisories (`cosine_similarity >= 0.80`) so ops dashboards track occurrence counts without alert fatigue.
- **Interactive Ops Monitor Dashboard (`/`):** FastAPI + clean HTML/JS UI displaying severity metrics, clustered incidents, and highlighted source spans.

## Quickstart
```bash
PYTHONPATH=src python3 -m grounded_etl.cli --demo
```

## Standalone Setup & Verification

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Run unit and integration tests
make test

# Run lint checks
make lint
```

## Optional Live LLM Configuration

Copy `.env.example` to `.env` and set `LLM_BASE_URL` (e.g., Ollama `http://localhost:11434/v1`) or `OPENAI_API_KEY` to switch from `LocalEngineProvider` to a live model backend.
