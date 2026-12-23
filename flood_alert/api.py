"""FastAPI application for Flood Alert Agent PH."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from flood_alert.config import DATA_DIR, DB_PATH, DEFAULT_SCENARIO, FRONTEND_DIR
from flood_alert.ingest import load_base_layers, load_scenario_inputs, load_scenarios
from flood_alert.pipeline import run_pipeline
from flood_alert.store import (
    barangay_scores,
    basin_scores,
    connect,
    get_advisory,
    get_alert,
    get_dispatch,
    init_db,
    latest_run,
    list_alerts,
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    _ensure_data()
    yield


app = FastAPI(
    title="Flood Alert Agent PH",
    description="GIS flood-risk monitoring and community alert MVP for Philippine sample basins.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class PipelineRequest(BaseModel):
    scenario_id: str = Field(default=DEFAULT_SCENARIO)
    force_fallback: bool = True


def _ensure_data() -> None:
    init_db(DB_PATH)
    with connect(DB_PATH) as conn:
        if latest_run(conn) is None:
            run_pipeline(DEFAULT_SCENARIO, force_fallback=True)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "flood-alert-agent-ph",
        "sample_data": True,
        "default_scenario": DEFAULT_SCENARIO,
    }


@app.get("/api/scenarios")
def scenarios() -> dict[str, Any]:
    return load_scenarios(DATA_DIR)


@app.get("/api/runs/latest")
def latest() -> dict[str, Any]:
    _ensure_data()
    with connect(DB_PATH) as conn:
        run = latest_run(conn)
        if not run:
            raise HTTPException(status_code=404, detail="No pipeline run found")
        return run


@app.post("/api/pipeline/run")
def pipeline_run(body: PipelineRequest | None = None) -> dict[str, Any]:
    request = body or PipelineRequest()
    try:
        result = run_pipeline(request.scenario_id, force_fallback=request.force_fallback)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "run_id": result["run_id"],
        "scenario": result["scenario"],
        "alert_count": len(result["alerts"]),
        "advisory": result["advisory"],
        "dispatch": result["dispatch"],
    }


@app.get("/api/alerts")
def alerts(severity: str | None = Query(default=None)) -> dict[str, Any]:
    _ensure_data()
    with connect(DB_PATH) as conn:
        run = latest_run(conn)
        items = list_alerts(conn, severity=severity)
        advisory = get_advisory(conn)
    return {"run": run, "count": len(items), "alerts": items, "advisory": advisory}


@app.get("/api/alerts/{alert_id}")
def alert_detail(alert_id: str) -> dict[str, Any]:
    _ensure_data()
    with connect(DB_PATH) as conn:
        item = get_alert(conn, alert_id)
    if not item:
        raise HTTPException(status_code=404, detail="Alert not found")
    return item


@app.get("/api/scores/basins")
def scores_basins() -> dict[str, Any]:
    _ensure_data()
    with connect(DB_PATH) as conn:
        return {"run": latest_run(conn), "basins": basin_scores(conn)}


@app.get("/api/scores/barangays")
def scores_barangays() -> dict[str, Any]:
    _ensure_data()
    with connect(DB_PATH) as conn:
        return {"run": latest_run(conn), "barangays": barangay_scores(conn)}


@app.get("/api/layers/basins")
def layer_basins() -> dict[str, Any]:
    _ensure_data()
    layers = load_base_layers(DATA_DIR)
    with connect(DB_PATH) as conn:
        scores = {row["basin_id"]: row for row in basin_scores(conn)}
    features = []
    for feature in layers["basins"]["features"]:
        props = dict(feature["properties"])
        score = scores.get(props["basin_id"], {})
        props.update(
            {
                "severity": score.get("severity", "low"),
                "max_risk_score": score.get("max_risk_score", 0),
                "mean_risk_score": score.get("mean_risk_score", 0),
                "mm_24h": score.get("mm_24h", 0),
                "inundated_barangays": score.get("inundated_barangays", 0),
            }
        )
        features.append({"type": "Feature", "geometry": feature["geometry"], "properties": props})
    return {"type": "FeatureCollection", "features": features}


@app.get("/api/layers/barangays")
def layer_barangays() -> dict[str, Any]:
    _ensure_data()
    layers = load_base_layers(DATA_DIR)
    with connect(DB_PATH) as conn:
        scores = {row["barangay_id"]: row for row in barangay_scores(conn)}
    features = []
    for feature in layers["barangays"]["features"]:
        props = dict(feature["properties"])
        score = scores.get(props["barangay_id"], {})
        props.update(
            {
                "severity": score.get("severity", "low"),
                "risk_score": score.get("risk_score", 0),
                "flood_overlap": score.get("flood_overlap", 0),
                "mm_24h": score.get("mm_24h", 0),
                "inundated": bool(score.get("inundated", False)),
            }
        )
        features.append({"type": "Feature", "geometry": feature["geometry"], "properties": props})
    return {"type": "FeatureCollection", "features": features}


@app.get("/api/layers/rivers")
def layer_rivers() -> dict[str, Any]:
    return load_base_layers(DATA_DIR)["rivers"]


@app.get("/api/layers/stations")
def layer_stations() -> dict[str, Any]:
    return load_base_layers(DATA_DIR)["stations"]


@app.get("/api/layers/flood-extent")
def layer_flood_extent() -> dict[str, Any]:
    _ensure_data()
    with connect(DB_PATH) as conn:
        run = latest_run(conn)
    scenario_id = run["scenario_id"] if run else DEFAULT_SCENARIO
    return load_scenario_inputs(scenario_id, DATA_DIR)["flood_extent"]


@app.get("/api/advisory")
def advisory() -> dict[str, Any]:
    _ensure_data()
    with connect(DB_PATH) as conn:
        payload = get_advisory(conn)
    if not payload:
        raise HTTPException(status_code=404, detail="No advisory found")
    return payload


@app.get("/api/dispatch/preview")
def dispatch_preview() -> dict[str, Any]:
    _ensure_data()
    with connect(DB_PATH) as conn:
        payload = get_dispatch(conn)
    if not payload:
        raise HTTPException(status_code=404, detail="No dispatch preview found")
    return payload


@app.post("/api/webhooks/n8n")
def n8n_webhook() -> dict[str, Any]:
    """Return the latest n8n-compatible payload. An n8n workflow can poll this route."""
    return dispatch_preview()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/styles.css")
def styles() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "styles.css")


@app.get("/app.js")
def script() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "app.js")


@app.get("/config.js")
def frontend_config() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "config.js")


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
