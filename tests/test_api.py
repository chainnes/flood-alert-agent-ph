def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["sample_data"] is True


def test_dashboard_endpoints(client):
    scenarios = client.get("/api/scenarios")
    assert scenarios.status_code == 200
    assert scenarios.json()["scenarios"]

    latest = client.get("/api/runs/latest")
    assert latest.status_code == 200

    alerts = client.get("/api/alerts")
    assert alerts.status_code == 200
    payload = alerts.json()
    assert "alerts" in payload

    basins = client.get("/api/layers/basins")
    barangays = client.get("/api/layers/barangays")
    flood = client.get("/api/layers/flood-extent")
    assert basins.json()["features"]
    assert barangays.json()["features"]
    assert flood.json()["type"] == "FeatureCollection"

    advisory = client.get("/api/advisory")
    dispatch = client.get("/api/dispatch/preview")
    n8n = client.post("/api/webhooks/n8n")
    assert advisory.json()["headline"]
    assert dispatch.json()["event"] == "flood_alert.dispatch"
    assert n8n.json()["schema_version"] == "1.0"


def test_run_pipeline_endpoint(client):
    response = client.post(
        "/api/pipeline/run",
        json={"scenario_id": "typhoon_northeast", "force_fallback": True},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["alert_count"] >= 1
    filtered = client.get("/api/alerts", params={"severity": "critical"})
    assert filtered.status_code == 200
    index = client.get("/")
    assert index.status_code == 200
    assert "Flood Alert Agent PH" in index.text
