"""End-to-end flood-risk pipeline: ingest, score, advise, store, preview dispatch."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flood_alert.agent import generate_advisory
from flood_alert.config import ALERT_MIN_SEVERITY, DATA_DIR, DB_PATH, DEFAULT_SCENARIO
from flood_alert.ingest import load_scenario_inputs
from flood_alert.n8n import build_dispatch_payload
from flood_alert.scoring import run_scoring, severity_at_least
from flood_alert.store import connect, init_db, upsert_layers


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_alerts(
    run_id: str,
    barangay_scores: list[dict[str, Any]],
    minimum: str = ALERT_MIN_SEVERITY,
) -> list[dict[str, Any]]:
    alerts = []
    for row in barangay_scores:
        if not severity_at_least(row["severity"], minimum):
            continue
        alert_id = f"{run_id[:8]}-{row['barangay_id']}"
        title = (
            f"{row['severity'].title()} flood risk: {row['barangay_name']}, {row['city']}"
        )
        alerts.append(
            {
                **row,
                "alert_id": alert_id,
                "run_id": run_id,
                "title": title,
                "status": "preview",
            }
        )
    alerts.sort(key=lambda item: item["risk_score"], reverse=True)
    return alerts


def persist_run(
    *,
    db_path: Path,
    run_id: str,
    scenario: dict[str, Any],
    inputs: dict[str, Any],
    scores: dict[str, Any],
    alerts: list[dict[str, Any]],
    advisory: dict[str, Any],
    dispatch: dict[str, Any],
    started_at: str,
) -> None:
    init_db(db_path)
    with connect(db_path) as conn:
        upsert_layers(conn, inputs["basins"], inputs["barangays"])
        conn.execute(
            """
            INSERT INTO pipeline_runs (run_id, scenario_id, started_at, finished_at, status, alert_count, notes)
            VALUES (?, ?, ?, ?, 'succeeded', ?, ?)
            """,
            (
                run_id,
                scenario["scenario_id"],
                started_at,
                _now(),
                len(alerts),
                scenario["summary"],
            ),
        )
        for obs in inputs["rainfall"]:
            conn.execute(
                """
                INSERT INTO rainfall_observations
                    (run_id, station_id, basin_id, observed_at, mm_24h, mm_72h, antecedent_7d)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    obs["station_id"],
                    obs["basin_id"],
                    obs["observed_at"],
                    float(obs["mm_24h"]),
                    float(obs["mm_72h"]),
                    float(obs["antecedent_7d"]),
                ),
            )
        for basin in scores["basins"]:
            conn.execute(
                """
                INSERT INTO basin_scores (
                    run_id, basin_id, mm_24h, mm_72h, antecedent_7d, max_risk_score,
                    mean_risk_score, severity, inundated_barangays, flood_extent_overlap
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    basin["basin_id"],
                    basin["mm_24h"],
                    basin["mm_72h"],
                    basin["antecedent_7d"],
                    basin["max_risk_score"],
                    basin["mean_risk_score"],
                    basin["severity"],
                    basin["inundated_barangays"],
                    1 if basin["flood_extent_overlap"] else 0,
                ),
            )
        for row in scores["barangays"]:
            conn.execute(
                """
                INSERT INTO barangay_scores (
                    run_id, barangay_id, basin_id, risk_score, severity, rainfall_score,
                    extent_score, susceptibility_score, exposure_score, flood_overlap,
                    mm_24h, mm_72h, antecedent_7d, inundated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    row["barangay_id"],
                    row["basin_id"],
                    row["risk_score"],
                    row["severity"],
                    row["rainfall_score"],
                    row["extent_score"],
                    row["susceptibility_score"],
                    row["exposure_score"],
                    row["flood_overlap"],
                    row["mm_24h"],
                    row["mm_72h"],
                    row["antecedent_7d"],
                    1 if row["inundated"] else 0,
                ),
            )
        advisory_by_alert = {item["alert_id"]: item["advisory"] for item in advisory.get("advisories", [])}
        created = _now()
        for alert in alerts:
            text = advisory_by_alert.get(alert["alert_id"]) or advisory["summary"]
            alert["advisory"] = text
            conn.execute(
                """
                INSERT INTO alerts (
                    alert_id, run_id, barangay_id, basin_id, severity, risk_score,
                    title, advisory, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    alert["alert_id"],
                    run_id,
                    alert["barangay_id"],
                    alert["basin_id"],
                    alert["severity"],
                    alert["risk_score"],
                    alert["title"],
                    text,
                    "preview",
                    created,
                ),
            )
        conn.execute(
            """
            INSERT INTO advisories (run_id, mode, headline, summary, payload_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (run_id, advisory["mode"], advisory["headline"], advisory["summary"], json.dumps(advisory)),
        )
        conn.execute(
            """
            INSERT INTO dispatch_previews (run_id, payload_json, created_at)
            VALUES (?, ?, ?)
            """,
            (run_id, json.dumps(dispatch), created),
        )
        conn.commit()


def run_pipeline(
    scenario_id: str | None = None,
    *,
    data_dir: Path | None = None,
    db_path: Path | None = None,
    force_fallback: bool = True,
) -> dict[str, Any]:
    scenario_id = scenario_id or DEFAULT_SCENARIO
    data_dir = data_dir or DATA_DIR
    db_path = Path(db_path or DB_PATH)
    started_at = _now()
    run_id = uuid.uuid4().hex
    inputs = load_scenario_inputs(scenario_id, data_dir)
    scores = run_scoring(inputs)
    alerts = build_alerts(run_id, scores["barangays"])
    advisory = generate_advisory(
        {"scenario": inputs["scenario"], "alerts": alerts, "basins": scores["basins"]},
        force_fallback=force_fallback,
    )
    advisory_by_alert = {item.get("alert_id"): item.get("advisory") for item in advisory.get("advisories", [])}
    for alert in alerts:
        alert["advisory"] = advisory_by_alert.get(alert["alert_id"]) or advisory["summary"]
    dispatch = build_dispatch_payload(
        run_id=run_id,
        scenario=inputs["scenario"],
        alerts=alerts,
        advisory=advisory,
    )
    persist_run(
        db_path=db_path,
        run_id=run_id,
        scenario=inputs["scenario"],
        inputs=inputs,
        scores=scores,
        alerts=alerts,
        advisory=advisory,
        dispatch=dispatch,
        started_at=started_at,
    )
    return {
        "run_id": run_id,
        "scenario": inputs["scenario"],
        "scores": scores,
        "alerts": alerts,
        "advisory": advisory,
        "dispatch": dispatch,
        "flood_extent": inputs["flood_extent"],
        "rivers": inputs["rivers"],
        "stations": inputs["stations"],
        "basins_geojson": inputs["basins"],
        "barangays_geojson": inputs["barangays"],
    }
