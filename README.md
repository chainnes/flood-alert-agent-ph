# Flood Alert Agent PH

GIS and remote-sensing Full-Stack AI automation pipeline for Philippine flood-risk monitoring and early community alerts. The workflow is inspired by NASA ARSET flood-mapping practice: ingest rainfall and flood-extent layers, score basin and barangay risk, write advisories, and preview dispatch.

This MVP runs **out of the box with zero spend and no API keys**. All river-basin, barangay, rainfall, and flood-extent inputs are **clearly labeled sample/synthetic data**. They are not official PAGASA, NAMRIA, or local-government warnings.

## Architecture

```
Sample GeoJSON + rainfall tables
            │
            ▼
   Ingest (basins, barangays, rivers, gauges, flood extent)
            │
            ▼
   Risk scoring (rainfall + mapped overlap + susceptibility + exposure)
            │
            ├── SQLite alert store  (runtime)
            ├── Supabase PostGIS schema  (sql/schema_supabase_postgis.sql)
            ├── Advisory agent  (optional LLM, deterministic English fallback)
            └── n8n webhook payload
            │
            ▼
   FastAPI  +  Leaflet map (severity filters, basin/barangay layers, dispatch preview)
```

| Layer | Role |
| --- | --- |
| `data/samples/` | Synthetic Philippine basins, barangays, rivers, gauges, rainfall scenarios, flood extents |
| `flood_alert/` | Ingest, GIS helpers, scoring, agent, SQLite store, n8n payload, FastAPI |
| `frontend/` | Static HTML/CSS/JS map, Cloudflare Pages compatible |
| `sql/` | SQLite runtime schema and Supabase PostGIS schema with RLS |
| `tests/` | Automated pipeline, scoring, agent, n8n, and API tests |

### Sample scenarios

| ID | What it demonstrates |
| --- | --- |
| `dry_watch` | Baseline dry-season monitoring |
| `habagat_southwest_monsoon` | Monsoon flooding in Pampanga, Agno, and Metro Manila samples |
| `typhoon_northeast` | Extreme rainfall over Cagayan, Bicol, and Agusan samples |

### Risk score

Each sample barangay receives a 0–100 score:

- 40% rainfall intensity (24h, 72h, 7-day antecedent)
- 30% flood-extent overlap
- 15% basin susceptibility
- 15% population exposure

Severity bands: low `< 25`, moderate `≥ 25`, high `≥ 50`, critical `≥ 75`. Alerts are issued at moderate and above.

## Quickstart

Requires Python 3.12+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional: regenerate the labeled sample files
python scripts/generate_sample_data.py

# Run one pipeline scenario into SQLite
python scripts/run_pipeline.py --scenario habagat_southwest_monsoon

# Start the API and map
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The first request seeds SQLite if needed.

Run tests:

```bash
pytest -q
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health |
| `GET` | `/api/scenarios` | Sample scenario catalog |
| `POST` | `/api/pipeline/run` | Run ingest → score → advise → store |
| `GET` | `/api/alerts` | Latest alerts, optional `severity` filter |
| `GET` | `/api/layers/basins` | Basin GeoJSON with risk properties |
| `GET` | `/api/layers/barangays` | Barangay GeoJSON with risk properties |
| `GET` | `/api/layers/flood-extent` | Flood-extent GeoJSON for the latest run |
| `GET` | `/api/advisory` | AI or fallback situation summary |
| `GET` | `/api/dispatch/preview` | n8n-compatible dispatch payload |
| `POST` | `/api/webhooks/n8n` | Same payload, for an n8n Webhook/HTTP node |

Example pipeline call:

```bash
curl -X POST http://127.0.0.1:8000/api/pipeline/run \
  -H "Content-Type: application/json" \
  -d '{"scenario_id":"typhoon_northeast","force_fallback":true}'
```

## Advisory agent

If `FLOOD_ALERT_LLM_API_KEY` or `OPENAI_API_KEY` is set, the agent calls an OpenAI-compatible `/chat/completions` endpoint (`FLOOD_ALERT_LLM_BASE_URL`, `FLOOD_ALERT_LLM_MODEL`). Any missing key or API error uses the deterministic English fallback. The default pipeline path forces the fallback so the MVP stays free and offline.

## SQLite and Supabase PostGIS

Runtime storage is SQLite at `data/flood_alert.db`, created from `sql/schema_sqlite.sql`.

To promote the store to Supabase:

1. Open the Supabase SQL editor.
2. Apply `sql/schema_supabase_postgis.sql`.
3. Keep writes on the service role. Anonymous clients may read published basins, barangays, scores, alerts, and advisories through the included RLS policies.

The SQL file enables PostGIS, uses `geography` columns in WGS84, indexes foreign keys and geometries, and turns on row-level security.

## n8n

`GET /api/dispatch/preview` and `POST /api/webhooks/n8n` return a JSON body with `event`, `source`, `alerts`, `channels`, and `advisory`. Point an n8n Webhook node at that payload, or have n8n poll the preview route after each pipeline run.

## Cloudflare Pages

The map is static HTML and vanilla JS in `frontend/`.

1. Deploy `frontend/` to Cloudflare Pages.
2. Set `window.FLOOD_ALERT_API` in `frontend/config.js` to the public FastAPI origin.
3. Keep the API on any host that can run Python, or proxy `/api/*` to that origin.

Leaflet and OpenStreetMap tiles load from public CDNs. No map API key is required.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `FLOOD_ALERT_DB` | `data/flood_alert.db` | SQLite path |
| `FLOOD_ALERT_DATA_DIR` | `data/samples` | Sample input folder |
| `FLOOD_ALERT_SCENARIO` | `habagat_southwest_monsoon` | Startup scenario |
| `FLOOD_ALERT_LLM_API_KEY` | empty | Optional LLM key |
| `OPENAI_API_KEY` | empty | Optional fallback key name |

## Disclaimer

Flood Alert Agent PH in this repository is a demonstration MVP. Sample geometries are simplified, rainfall totals are invented, and advisories are not official warnings. Do not use this build for life-safety decisions.

---

## Portfolio summary

**Flood Alert Agent PH** is listed on [charlenecordero.com/portfolio](https://charlenecordero.com/portfolio) under **GIS & Remote Sensing**.

A SAR satellite flood monitoring and automated alert workflow for Philippine communities.

- **Portfolio status:** Concept
- **Live demo:** None published yet
- **Portfolio tags:** SAR, Remote sensing, Alerts, n8n
- **Note:** The portfolio lists this project as a concept. Any code in this repository is an early prototype or related groundwork, not a finished product.

## Features

- Flood monitoring pipeline on labeled sample scenarios
- Risk scoring
- Advisory agent
- n8n workflow hooks

## Tech stack

- SAR
- Remote sensing
- Alerts
- n8n

## Usage

1. Run one pipeline scenario.
2. Open the map to see risk and advisories.

## Project structure

Top-level files and folders:

```
.github/
.gitignore
README.md
app.py
data/
flood_alert/
frontend/
pytest.ini
requirements.txt
scripts/
sql/
tests/
```

## Roadmap

- Connect real SAR satellite inputs
- Automated alerts for communities
- Public demo deployment

## License

No license file is included yet. Until one is added, all rights are reserved by the author. Ask before reusing the code or content.

## Author

Charlene Cordero — [charlenecordero.com](https://charlenecordero.com) · [Portfolio](https://charlenecordero.com/portfolio) · GitHub [@chainnes](https://github.com/chainnes)
