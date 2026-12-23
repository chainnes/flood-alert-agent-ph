"""Deterministic flood-risk scoring inspired by NASA ARSET mapping workflows.

The score combines:
- rainfall intensity and antecedent wetness
- mapped flood-extent overlap with a barangay
- basin susceptibility
- population exposure

All inputs in this MVP are sample/synthetic.
"""

from __future__ import annotations

from typing import Any

from flood_alert.config import SEVERITY_ORDER
from flood_alert.geo import centroid, geometries_intersect, overlap_ratio, point_in_polygon


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def rainfall_score(mm_24h: float, mm_72h: float, antecedent_7d: float) -> float:
    """Map rainfall totals to a 0-100 intensity score."""
    score = (mm_24h / 180.0) * 50.0 + (mm_72h / 320.0) * 30.0 + (antecedent_7d / 400.0) * 20.0
    return clamp(score)


def exposure_score(population: float) -> float:
    if population <= 0:
        return 0.0
    # 4,000 people ~ 40; 20,000 people ~ 90. Caps at 100.
    return clamp(20.0 + (population / 250.0))


def severity_from_score(score: float) -> str:
    if score >= 75:
        return "critical"
    if score >= 50:
        return "high"
    if score >= 25:
        return "moderate"
    return "low"


def severity_at_least(severity: str, minimum: str) -> bool:
    return SEVERITY_ORDER.index(severity) >= SEVERITY_ORDER.index(minimum)


def basin_rainfall(observations: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in observations:
        grouped.setdefault(row["basin_id"], []).append(row)
    summary: dict[str, dict[str, float]] = {}
    for basin_id, rows in grouped.items():
        summary[basin_id] = {
            "mm_24h": max(float(r["mm_24h"]) for r in rows),
            "mm_72h": max(float(r["mm_72h"]) for r in rows),
            "antecedent_7d": max(float(r["antecedent_7d"]) for r in rows),
            "station_count": float(len(rows)),
        }
    return summary


def flood_overlap_for_barangay(barangay_geom: dict[str, Any], flood_features: list[dict[str, Any]]) -> float:
    best = 0.0
    for feature in flood_features:
        best = max(best, overlap_ratio(barangay_geom, feature["geometry"]))
    return best


def score_barangay(
    barangay: dict[str, Any],
    basin: dict[str, Any],
    rain: dict[str, float],
    flood_features: list[dict[str, Any]],
) -> dict[str, Any]:
    props = barangay["properties"]
    basin_props = basin["properties"]
    rain_component = rainfall_score(rain["mm_24h"], rain["mm_72h"], rain["antecedent_7d"])
    overlap = flood_overlap_for_barangay(barangay["geometry"], flood_features)
    extent_component = clamp(overlap * 100.0)
    susceptibility_component = clamp(float(basin_props["susceptibility"]) * 100.0)
    exposure_component = exposure_score(float(props["population"]))
    risk = (
        0.40 * rain_component
        + 0.30 * extent_component
        + 0.15 * susceptibility_component
        + 0.15 * exposure_component
    )
    risk = round(clamp(risk), 2)
    lon, lat = centroid(barangay["geometry"])
    return {
        "barangay_id": props["barangay_id"],
        "barangay_name": props["name"],
        "city": props["city"],
        "province": props["province"],
        "basin_id": props["basin_id"],
        "basin_name": basin_props["name"],
        "population": int(props["population"]),
        "lon": round(float(props.get("lon", lon)), 5),
        "lat": round(float(props.get("lat", lat)), 5),
        "mm_24h": rain["mm_24h"],
        "mm_72h": rain["mm_72h"],
        "antecedent_7d": rain["antecedent_7d"],
        "rainfall_score": round(rain_component, 2),
        "flood_overlap": round(overlap, 4),
        "extent_score": round(extent_component, 2),
        "susceptibility_score": round(susceptibility_component, 2),
        "exposure_score": round(exposure_component, 2),
        "risk_score": risk,
        "severity": severity_from_score(risk),
        "inundated": overlap > 0,
    }


def score_basins(
    basins: dict[str, Any],
    barangay_scores: list[dict[str, Any]],
    rain_by_basin: dict[str, dict[str, float]],
    flood_features: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_basin: dict[str, list[dict[str, Any]]] = {}
    for row in barangay_scores:
        by_basin.setdefault(row["basin_id"], []).append(row)

    results = []
    for feature in basins["features"]:
        props = feature["properties"]
        basin_id = props["basin_id"]
        members = by_basin.get(basin_id, [])
        rain = rain_by_basin.get(
            basin_id, {"mm_24h": 0.0, "mm_72h": 0.0, "antecedent_7d": 0.0, "station_count": 0.0}
        )
        max_risk = max((m["risk_score"] for m in members), default=0.0)
        mean_risk = sum(m["risk_score"] for m in members) / len(members) if members else 0.0
        inundated = sum(1 for m in members if m["inundated"])
        flood_hit = any(geometries_intersect(feature["geometry"], f["geometry"]) for f in flood_features)
        lon, lat = centroid(feature["geometry"])
        results.append(
            {
                "basin_id": basin_id,
                "name": props["name"],
                "region": props["region"],
                "island_group": props["island_group"],
                "susceptibility": props["susceptibility"],
                "mm_24h": rain["mm_24h"],
                "mm_72h": rain["mm_72h"],
                "antecedent_7d": rain["antecedent_7d"],
                "max_risk_score": round(max_risk, 2),
                "mean_risk_score": round(mean_risk, 2),
                "severity": severity_from_score(max_risk),
                "barangay_count": len(members),
                "inundated_barangays": inundated,
                "flood_extent_overlap": flood_hit,
                "lon": round(lon, 5),
                "lat": round(lat, 5),
            }
        )
    return results


def run_scoring(inputs: dict[str, Any]) -> dict[str, Any]:
    basins = {f["properties"]["basin_id"]: f for f in inputs["basins"]["features"]}
    rain_by_basin = basin_rainfall(inputs["rainfall"])
    flood_features = inputs["flood_extent"]["features"]
    barangay_scores = []
    for barangay in inputs["barangays"]["features"]:
        basin_id = barangay["properties"]["basin_id"]
        basin = basins[basin_id]
        rain = rain_by_basin.get(
            basin_id, {"mm_24h": 0.0, "mm_72h": 0.0, "antecedent_7d": 0.0, "station_count": 0.0}
        )
        # Prefer basin assignment from properties; fall back to point-in-basin.
        if not point_in_polygon(
            float(barangay["properties"]["lon"]),
            float(barangay["properties"]["lat"]),
            basin["geometry"],
        ):
            for candidate in inputs["basins"]["features"]:
                if point_in_polygon(
                    float(barangay["properties"]["lon"]),
                    float(barangay["properties"]["lat"]),
                    candidate["geometry"],
                ):
                    basin = candidate
                    basin_id = candidate["properties"]["basin_id"]
                    rain = rain_by_basin.get(basin_id, rain)
                    break
        barangay_scores.append(score_barangay(barangay, basin, rain, flood_features))

    basin_scores = score_basins(inputs["basins"], barangay_scores, rain_by_basin, flood_features)
    return {
        "barangays": barangay_scores,
        "basins": basin_scores,
        "rainfall_by_basin": rain_by_basin,
    }
