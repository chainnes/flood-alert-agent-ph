from flood_alert.pipeline import run_pipeline
from flood_alert.store import connect, latest_run, list_alerts


def test_pipeline_writes_alerts_and_dispatch(db_path, data_dir):
    result = run_pipeline(
        "habagat_southwest_monsoon",
        data_dir=data_dir,
        db_path=db_path,
        force_fallback=True,
    )
    assert result["alerts"]
    assert result["advisory"]["mode"] == "deterministic_fallback"
    assert result["dispatch"]["event"] == "flood_alert.dispatch"
    with connect(db_path) as conn:
        run = latest_run(conn)
        stored = list_alerts(conn)
    assert run["scenario_id"] == "habagat_southwest_monsoon"
    assert len(stored) == len(result["alerts"])
    assert stored[0]["advisory"]


def test_dry_watch_issues_fewer_or_equal_alerts(db_path, data_dir):
    dry = run_pipeline("dry_watch", data_dir=data_dir, db_path=db_path, force_fallback=True)
    wet = run_pipeline(
        "typhoon_northeast",
        data_dir=data_dir,
        db_path=db_path,
        force_fallback=True,
    )
    assert len(wet["alerts"]) >= len(dry["alerts"])
