"""Central settings. Every path and tunable lives here.

SCOPE: the system predicts ONLY three US releases: NFP, CPI, PPI.
Other indicators (ADP, claims, oil, yields, ...) are supporting inputs only.
"""
from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"                    # gitignored download cache
ECON = DATA / "economic"
PRICES = DATA / "prices"
NEWS = DATA / "news"
PROCESSED = DATA / "processed"
DB_DIR = DATA / "database"
PREDICTIONS = DATA / "predictions"
REPORTS = ROOT / "reports"
RESEARCH = ROOT / "research"
MODELS = DATA / "models"
DASHBOARD_DATA = ROOT / "dashboard" / "frontend" / "data"

# The only events this project may predict. Do not extend without owner approval.
ALLOWED_EVENTS = ("NFP", "CPI", "PPI")

HISTORY_START = "2017-01-01"          # 10-year research window
HOLDOUT_START = "2025-07-01"          # final untouched holdout; never used for model selection
FIRST_TEST_YEAR = 2019                # walk-forward needs >= 2 years of training

FRED_API_KEY = os.environ.get("FRED_API_KEY", "")
HTTP_USER_AGENT = os.environ.get("NEWSAI_USER_AGENT", "news-candle-research/1.0 (research bot)")


def load_yaml(name: str) -> dict:
    with open(ROOT / "config" / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


INSTRUMENTS: dict = load_yaml("instruments.yaml")["instruments"]
EVENTS: dict = load_yaml("event_config.yaml")["events"]

assert set(EVENTS) == set(ALLOWED_EVENTS), "event_config.yaml must contain exactly NFP, CPI, PPI"


def ensure_dirs() -> None:
    for p in (RAW, ECON, PRICES, NEWS, PROCESSED, DB_DIR, PREDICTIONS, REPORTS, RESEARCH, MODELS, DASHBOARD_DATA):
        p.mkdir(parents=True, exist_ok=True)
