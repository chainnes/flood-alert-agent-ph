from flood_alert.agent import deterministic_advisory, generate_advisory


CONTEXT = {
    "scenario": {
        "scenario_id": "typhoon_northeast",
        "title": "Typhoon rainfall, northeast corridor",
        "summary": "Extreme sample rainfall.",
        "observed_at": "2026-11-04T05:00:00+08:00",
    },
    "alerts": [
        {
            "alert_id": "abc-cagayan-01",
            "barangay_id": "cagayan-01",
            "barangay_name": "Sample Centro",
            "city": "Tuguegarao City",
            "province": "Cagayan",
            "basin_name": "Cagayan River Basin",
            "severity": "critical",
            "risk_score": 88.2,
            "mm_24h": 186.0,
            "mm_72h": 340.0,
            "flood_overlap": 0.8,
            "population": 18200,
        }
    ],
    "basins": [
        {
            "name": "Cagayan River Basin",
            "severity": "critical",
            "max_risk_score": 88.2,
        }
    ],
}


def test_deterministic_advisory_is_english_and_complete():
    result = deterministic_advisory(CONTEXT)
    assert result["mode"] == "deterministic_fallback"
    assert "critical" in result["headline"]
    assert "synthetic" in result["summary"].lower()
    assert result["advisories"][0]["alert_id"] == "abc-cagayan-01"
    assert "evacuation" in result["advisories"][0]["advisory"].lower()


def test_generate_advisory_falls_back_without_key(monkeypatch):
    monkeypatch.setattr("flood_alert.agent.LLM_API_KEY", "")
    result = generate_advisory(CONTEXT)
    assert result["mode"] == "deterministic_fallback"
