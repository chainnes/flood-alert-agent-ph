from flood_alert.n8n import build_dispatch_payload


def test_n8n_payload_shape():
    payload = build_dispatch_payload(
        run_id="run123",
        scenario={"scenario_id": "dry_watch", "title": "Dry-season watch"},
        alerts=[
            {
                "alert_id": "a1",
                "severity": "moderate",
                "risk_score": 33.0,
                "barangay_id": "bicol-01",
                "barangay_name": "Sample Naga Centro",
                "city": "Naga City",
                "province": "Camarines Sur",
                "basin_id": "bicol",
                "basin_name": "Bicol River Basin",
                "population": 12800,
                "lon": 123.19,
                "lat": 13.62,
                "mm_24h": 36.0,
                "flood_overlap": 0.1,
            }
        ],
        advisory={
            "mode": "deterministic_fallback",
            "headline": "Watch",
            "summary": "Sample summary",
            "advisories": [{"alert_id": "a1", "advisory": "Monitor hourly."}],
        },
    )
    assert payload["event"] == "flood_alert.dispatch"
    assert payload["source"] == "flood-alert-agent-ph"
    assert payload["n8n"]["webhook_hint"]
    assert payload["alerts"][0]["message"] == "Monitor hourly."
    assert payload["sample_data"] is True
