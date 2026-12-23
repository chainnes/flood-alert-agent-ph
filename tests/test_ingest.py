from flood_alert.ingest import load_base_layers, load_rainfall, load_scenario_inputs, load_scenarios


def test_sample_layers_are_labeled(data_dir):
    layers = load_base_layers(data_dir)
    assert layers["basins"]["features"]
    assert layers["barangays"]["features"]
    for feature in layers["basins"]["features"] + layers["barangays"]["features"]:
        assert feature["properties"]["sample"] is True
        assert "SAMPLE" in feature["properties"]["label"]


def test_scenarios_and_rainfall_tables(data_dir):
    catalog = load_scenarios(data_dir)
    ids = {item["scenario_id"] for item in catalog["scenarios"]}
    assert {"dry_watch", "habagat_southwest_monsoon", "typhoon_northeast"} <= ids
    inputs = load_scenario_inputs("habagat_southwest_monsoon", data_dir)
    rows = load_rainfall(data_dir / "rainfall_habagat_southwest_monsoon.json")
    assert len(rows) == len(inputs["rainfall"])
    assert inputs["flood_extent"]["features"]
    assert all(row["sample"] is True for row in rows)
