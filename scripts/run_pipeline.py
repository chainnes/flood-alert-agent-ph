#!/usr/bin/env python3
"""Run the flood-risk pipeline from the command line."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from flood_alert.config import DEFAULT_SCENARIO
from flood_alert.pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Flood Alert Agent PH pipeline")
    parser.add_argument("--scenario", default=DEFAULT_SCENARIO)
    parser.add_argument("--use-llm", action="store_true", help="Attempt the optional LLM advisory path")
    args = parser.parse_args()
    result = run_pipeline(args.scenario, force_fallback=not args.use_llm)
    print(
        json.dumps(
            {
                "run_id": result["run_id"],
                "scenario_id": result["scenario"]["scenario_id"],
                "alert_count": len(result["alerts"]),
                "advisory_mode": result["advisory"]["mode"],
                "headline": result["advisory"]["headline"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
