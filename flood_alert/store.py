"""SQLite persistence for pipeline runs, scores, alerts, and dispatch previews."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from flood_alert.config import DB_PATH, SQL_DIR


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | None = None) -> None:
    schema = (SQL_DIR / "schema_sqlite.sql").read_text(encoding="utf-8")
    with connect(db_path) as conn:
        conn.executescript(schema)


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def upsert_layers(conn: sqlite3.Connection, basins: dict[str, Any], barangays: dict[str, Any]) -> None:
    for feature in basins["features"]:
        props = feature["properties"]
        conn.execute(
            """
            INSERT INTO basins (basin_id, name, region, island_group, susceptibility, geojson)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(basin_id) DO UPDATE SET
                name=excluded.name,
                region=excluded.region,
                island_group=excluded.island_group,
                susceptibility=excluded.susceptibility,
                geojson=excluded.geojson
            """,
            (
                props["basin_id"],
                props["name"],
                props["region"],
                props["island_group"],
                props["susceptibility"],
                json.dumps(feature),
            ),
        )
    for feature in barangays["features"]:
        props = feature["properties"]
        conn.execute(
            """
            INSERT INTO barangays (barangay_id, basin_id, name, city, province, population, lon, lat, geojson)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(barangay_id) DO UPDATE SET
                basin_id=excluded.basin_id,
                name=excluded.name,
                city=excluded.city,
                province=excluded.province,
                population=excluded.population,
                lon=excluded.lon,
                lat=excluded.lat,
                geojson=excluded.geojson
            """,
            (
                props["barangay_id"],
                props["basin_id"],
                props["name"],
                props["city"],
                props["province"],
                props["population"],
                props["lon"],
                props["lat"],
                json.dumps(feature),
            ),
        )


def latest_run(conn: sqlite3.Connection) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM pipeline_runs WHERE status = 'succeeded' ORDER BY finished_at DESC LIMIT 1"
    ).fetchone()
    return _row_to_dict(row)


def get_run(conn: sqlite3.Connection, run_id: str) -> dict[str, Any] | None:
    return _row_to_dict(conn.execute("SELECT * FROM pipeline_runs WHERE run_id = ?", (run_id,)).fetchone())


def list_alerts(
    conn: sqlite3.Connection,
    run_id: str | None = None,
    severity: str | None = None,
) -> list[dict[str, Any]]:
    run = run_id or (latest_run(conn) or {}).get("run_id")
    if not run:
        return []
    sql = """
        SELECT a.*, b.name AS barangay_name, b.city, b.province, b.population, b.lon, b.lat,
               bs.flood_overlap, bs.mm_24h, bs.mm_72h, bs.antecedent_7d,
               basins.name AS basin_name
        FROM alerts a
        JOIN barangays b ON b.barangay_id = a.barangay_id
        JOIN barangay_scores bs ON bs.run_id = a.run_id AND bs.barangay_id = a.barangay_id
        JOIN basins ON basins.basin_id = a.basin_id
        WHERE a.run_id = ?
    """
    params: list[Any] = [run]
    if severity:
        sql += " AND a.severity = ?"
        params.append(severity)
    sql += " ORDER BY a.risk_score DESC"
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def get_alert(conn: sqlite3.Connection, alert_id: str) -> dict[str, Any] | None:
    rows = list_alerts(conn)
    for row in rows:
        if row["alert_id"] == alert_id:
            return row
    # Search older runs as well.
    found = conn.execute("SELECT run_id FROM alerts WHERE alert_id = ?", (alert_id,)).fetchone()
    if not found:
        return None
    for row in list_alerts(conn, run_id=found["run_id"]):
        if row["alert_id"] == alert_id:
            return row
    return None


def basin_scores(conn: sqlite3.Connection, run_id: str | None = None) -> list[dict[str, Any]]:
    run = run_id or (latest_run(conn) or {}).get("run_id")
    if not run:
        return []
    rows = conn.execute(
        """
        SELECT s.*, b.name, b.region, b.island_group, b.susceptibility, b.geojson
        FROM basin_scores s
        JOIN basins b ON b.basin_id = s.basin_id
        WHERE s.run_id = ?
        ORDER BY s.max_risk_score DESC
        """,
        (run,),
    ).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["geojson"] = json.loads(item["geojson"])
        item["flood_extent_overlap"] = bool(item["flood_extent_overlap"])
        results.append(item)
    return results


def barangay_scores(conn: sqlite3.Connection, run_id: str | None = None) -> list[dict[str, Any]]:
    run = run_id or (latest_run(conn) or {}).get("run_id")
    if not run:
        return []
    rows = conn.execute(
        """
        SELECT s.*, b.name, b.city, b.province, b.population, b.lon, b.lat, b.geojson
        FROM barangay_scores s
        JOIN barangays b ON b.barangay_id = s.barangay_id
        WHERE s.run_id = ?
        ORDER BY s.risk_score DESC
        """,
        (run,),
    ).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["geojson"] = json.loads(item["geojson"])
        item["inundated"] = bool(item["inundated"])
        results.append(item)
    return results


def get_advisory(conn: sqlite3.Connection, run_id: str | None = None) -> dict[str, Any] | None:
    run = run_id or (latest_run(conn) or {}).get("run_id")
    if not run:
        return None
    row = conn.execute("SELECT * FROM advisories WHERE run_id = ?", (run,)).fetchone()
    if not row:
        return None
    payload = json.loads(row["payload_json"])
    payload["run_id"] = run
    return payload


def get_dispatch(conn: sqlite3.Connection, run_id: str | None = None) -> dict[str, Any] | None:
    run = run_id or (latest_run(conn) or {}).get("run_id")
    if not run:
        return None
    row = conn.execute("SELECT payload_json FROM dispatch_previews WHERE run_id = ?", (run,)).fetchone()
    return json.loads(row["payload_json"]) if row else None
