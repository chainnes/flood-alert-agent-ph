"""n8n-compatible webhook payload builder."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def build_dispatch_payload(
    *,
    run_id: str,
    scenario: dict[str, Any],
    alerts: list[dict[str, Any]],
    advisory: dict[str, Any],
    channels: list[str] | None = None,
) -> dict[str, Any]:
    issued_at = datetime.now(timezone.utc).isoformat()
    return {
        "event": "flood_alert.dispatch",
        "source": "flood-alert-agent-ph",
        "schema_version": "1.0",
        "issued_at": issued_at,
        "pipeline_run_id": run_id,
        "scenario_id": scenario["scenario_id"],
        "scenario_title": scenario["title"],
        "sample_data": True,
        "disclaimer": "Synthetic sample alerts for demonstration. Not an official warning.",
        "channels": channels or ["lgu_dashboard", "barangay_ops", "sms_preview"],
        "advisory": {
            "mode": advisory["mode"],
            "headline": advisory["headline"],
            "summary": advisory["summary"],
        },
        "alerts": [
            {
                "alert_id": alert["alert_id"],
                "severity": alert["severity"],
                "risk_score": alert["risk_score"],
                "barangay_id": alert["barangay_id"],
                "barangay_name": alert["barangay_name"],
                "city": alert["city"],
                "province": alert["province"],
                "basin_id": alert["basin_id"],
                "basin_name": alert["basin_name"],
                "population": alert["population"],
                "coordinates": {"lon": alert["lon"], "lat": alert["lat"]},
                "rainfall_mm_24h": alert["mm_24h"],
                "flood_overlap": alert["flood_overlap"],
                "message": next(
                    (
                        item["advisory"]
                        for item in advisory.get("advisories", [])
                        if item.get("alert_id") == alert["alert_id"]
                    ),
                    alert.get("advisory") or advisory["headline"],
                ),
            }
            for alert in alerts
        ],
        "n8n": {
            "webhook_hint": "POST this JSON body to an n8n Webhook node.",
            "binary": False,
        },
    }
