"""Load rainfall, basin, barangay, and flood-extent sample inputs."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from flood_alert.config import DATA_DIR
from flood_alert.geo import as_feature_collection


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def load_geojson(path: Path) -> dict[str, Any]:
    return as_feature_collection(load_json(path))


def load_rainfall(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))
    payload = load_json(path)
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and "observations" in payload:
        return list(payload["observations"])
    raise ValueError(f"Unsupported rainfall table format: {path}")


def load_scenarios(data_dir: Path | None = None) -> dict[str, Any]:
    root = data_dir or DATA_DIR
    return load_json(root / "scenarios.json")


def get_scenario(scenario_id: str, data_dir: Path | None = None) -> dict[str, Any]:
    catalog = load_scenarios(data_dir)
    for item in catalog["scenarios"]:
        if item["scenario_id"] == scenario_id:
            return item
    known = ", ".join(s["scenario_id"] for s in catalog["scenarios"])
    raise KeyError(f"Unknown scenario '{scenario_id}'. Available: {known}")


def load_base_layers(data_dir: Path | None = None) -> dict[str, Any]:
    root = data_dir or DATA_DIR
    return {
        "basins": load_geojson(root / "basins.geojson"),
        "barangays": load_geojson(root / "barangays.geojson"),
        "rivers": load_geojson(root / "rivers.geojson"),
        "stations": load_geojson(root / "rainfall_stations.geojson"),
    }


def load_scenario_inputs(scenario_id: str, data_dir: Path | None = None) -> dict[str, Any]:
    root = data_dir or DATA_DIR
    scenario = get_scenario(scenario_id, root)
    layers = load_base_layers(root)
    layers["scenario"] = scenario
    layers["rainfall"] = load_rainfall(root / scenario["rainfall_file"])
    layers["flood_extent"] = load_geojson(root / scenario["flood_extent_file"])
    return layers
