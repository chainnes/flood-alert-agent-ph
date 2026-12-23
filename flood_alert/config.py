"""Runtime configuration for the Flood Alert Agent PH MVP."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("FLOOD_ALERT_DATA_DIR", ROOT / "data" / "samples"))
DB_PATH = Path(os.environ.get("FLOOD_ALERT_DB", ROOT / "data" / "flood_alert.db"))
FRONTEND_DIR = ROOT / "frontend"
SQL_DIR = ROOT / "sql"

DEFAULT_SCENARIO = os.environ.get("FLOOD_ALERT_SCENARIO", "habagat_southwest_monsoon")

LLM_API_KEY = os.environ.get("FLOOD_ALERT_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
LLM_BASE_URL = os.environ.get("FLOOD_ALERT_LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_MODEL = os.environ.get("FLOOD_ALERT_LLM_MODEL", "gpt-4o-mini")
LLM_TIMEOUT_SECONDS = float(os.environ.get("FLOOD_ALERT_LLM_TIMEOUT", "12"))

ALERT_MIN_SEVERITY = os.environ.get("FLOOD_ALERT_MIN_SEVERITY", "moderate")
SEVERITY_ORDER = ("low", "moderate", "high", "critical")
