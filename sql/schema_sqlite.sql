-- Flood Alert Agent PH — SQLite runtime schema
-- Sample/synthetic monitoring store for the MVP.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    alert_count INTEGER NOT NULL DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS basins (
    basin_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    region TEXT NOT NULL,
    island_group TEXT NOT NULL,
    susceptibility REAL NOT NULL,
    geojson TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS barangays (
    barangay_id TEXT PRIMARY KEY,
    basin_id TEXT NOT NULL REFERENCES basins(basin_id),
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    province TEXT NOT NULL,
    population INTEGER NOT NULL,
    lon REAL NOT NULL,
    lat REAL NOT NULL,
    geojson TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rainfall_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES pipeline_runs(run_id),
    station_id TEXT NOT NULL,
    basin_id TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    mm_24h REAL NOT NULL,
    mm_72h REAL NOT NULL,
    antecedent_7d REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS basin_scores (
    run_id TEXT NOT NULL REFERENCES pipeline_runs(run_id),
    basin_id TEXT NOT NULL REFERENCES basins(basin_id),
    mm_24h REAL NOT NULL,
    mm_72h REAL NOT NULL,
    antecedent_7d REAL NOT NULL,
    max_risk_score REAL NOT NULL,
    mean_risk_score REAL NOT NULL,
    severity TEXT NOT NULL,
    inundated_barangays INTEGER NOT NULL,
    flood_extent_overlap INTEGER NOT NULL,
    PRIMARY KEY (run_id, basin_id)
);

CREATE TABLE IF NOT EXISTS barangay_scores (
    run_id TEXT NOT NULL REFERENCES pipeline_runs(run_id),
    barangay_id TEXT NOT NULL REFERENCES barangays(barangay_id),
    basin_id TEXT NOT NULL,
    risk_score REAL NOT NULL,
    severity TEXT NOT NULL,
    rainfall_score REAL NOT NULL,
    extent_score REAL NOT NULL,
    susceptibility_score REAL NOT NULL,
    exposure_score REAL NOT NULL,
    flood_overlap REAL NOT NULL,
    mm_24h REAL NOT NULL,
    mm_72h REAL NOT NULL,
    antecedent_7d REAL NOT NULL,
    inundated INTEGER NOT NULL,
    PRIMARY KEY (run_id, barangay_id)
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES pipeline_runs(run_id),
    barangay_id TEXT NOT NULL REFERENCES barangays(barangay_id),
    basin_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    risk_score REAL NOT NULL,
    title TEXT NOT NULL,
    advisory TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'preview',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS advisories (
    run_id TEXT PRIMARY KEY REFERENCES pipeline_runs(run_id),
    mode TEXT NOT NULL,
    headline TEXT NOT NULL,
    summary TEXT NOT NULL,
    payload_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dispatch_previews (
    run_id TEXT PRIMARY KEY REFERENCES pipeline_runs(run_id),
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_alerts_run_severity ON alerts(run_id, severity);
CREATE INDEX IF NOT EXISTS idx_barangay_scores_run ON barangay_scores(run_id, severity);
CREATE INDEX IF NOT EXISTS idx_rainfall_run ON rainfall_observations(run_id, basin_id);
