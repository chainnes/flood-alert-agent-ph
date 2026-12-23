from flood_alert.scoring import rainfall_score, run_scoring, severity_from_score
from flood_alert.ingest import load_scenario_inputs


def test_rainfall_score_increases_with_intensity():
    dry = rainfall_score(4, 9, 18)
    wet = rainfall_score(180, 320, 400)
    assert 0 <= dry < wet <= 100


def test_severity_thresholds():
    assert severity_from_score(10) == "low"
    assert severity_from_score(25) == "moderate"
    assert severity_from_score(50) == "high"
    assert severity_from_score(75) == "critical"


def test_typhoon_scores_higher_than_dry_watch():
    dry = run_scoring(load_scenario_inputs("dry_watch"))
    typhoon = run_scoring(load_scenario_inputs("typhoon_northeast"))
    dry_max = max(row["risk_score"] for row in dry["barangays"])
    typhoon_max = max(row["risk_score"] for row in typhoon["barangays"])
    assert typhoon_max > dry_max
    assert any(row["severity"] in {"high", "critical"} for row in typhoon["barangays"])
    cagayan = next(row for row in typhoon["barangays"] if row["barangay_id"] == "cagayan-01")
    assert cagayan["mm_24h"] >= 170
