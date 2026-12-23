#!/usr/bin/env python3
"""Generate clearly labeled synthetic Philippine flood-monitoring sample data.

Coordinates are approximate and for demonstration only. They are not official
PAGASA, NAMRIA, or PSA products and must not be used for operational decisions.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "samples"


def polygon(coords: list[list[float]]) -> dict:
    ring = coords + [coords[0]]
    return {"type": "Polygon", "coordinates": [ring]}


def feature(geom: dict, props: dict) -> dict:
    return {"type": "Feature", "geometry": geom, "properties": props}


def collection(features: list[dict], name: str) -> dict:
    return {
        "type": "FeatureCollection",
        "name": name,
        "crs_note": "WGS84 lon/lat. SAMPLE / SYNTHETIC — not for operational use.",
        "features": features,
    }


BASINS = [
    {
        "basin_id": "cagayan",
        "name": "Cagayan River Basin",
        "region": "Cagayan Valley",
        "island_group": "Luzon",
        "susceptibility": 0.82,
        "coords": [
            [121.15, 16.05],
            [122.05, 16.10],
            [122.35, 16.85],
            [122.20, 17.70],
            [121.85, 18.45],
            [121.35, 18.40],
            [121.05, 17.55],
            [121.10, 16.70],
        ],
    },
    {
        "basin_id": "agno",
        "name": "Agno River Basin",
        "region": "Ilocos / Central Luzon",
        "island_group": "Luzon",
        "susceptibility": 0.74,
        "coords": [
            [120.15, 15.70],
            [120.85, 15.65],
            [121.05, 16.10],
            [120.80, 16.45],
            [120.25, 16.40],
            [120.05, 16.05],
        ],
    },
    {
        "basin_id": "pampanga",
        "name": "Pampanga River Basin",
        "region": "Central Luzon",
        "island_group": "Luzon",
        "susceptibility": 0.88,
        "coords": [
            [120.45, 14.85],
            [121.15, 14.80],
            [121.25, 15.35],
            [121.05, 15.85],
            [120.55, 15.90],
            [120.35, 15.40],
        ],
    },
    {
        "basin_id": "marikina",
        "name": "Pasig-Marikina-Laguna Basin",
        "region": "NCR / CALABARZON",
        "island_group": "Luzon",
        "susceptibility": 0.91,
        "coords": [
            [120.90, 14.30],
            [121.35, 14.28],
            [121.40, 14.70],
            [121.15, 14.82],
            [120.92, 14.68],
        ],
    },
    {
        "basin_id": "bicol",
        "name": "Bicol River Basin",
        "region": "Bicol",
        "island_group": "Luzon",
        "susceptibility": 0.79,
        "coords": [
            [123.05, 13.20],
            [123.55, 13.15],
            [123.70, 13.55],
            [123.40, 13.80],
            [123.00, 13.65],
        ],
    },
    {
        "basin_id": "cdo",
        "name": "Cagayan de Oro River Basin",
        "region": "Northern Mindanao",
        "island_group": "Mindanao",
        "susceptibility": 0.70,
        "coords": [
            [124.45, 8.15],
            [124.85, 8.12],
            [124.90, 8.50],
            [124.55, 8.55],
            [124.40, 8.35],
        ],
    },
    {
        "basin_id": "agusan",
        "name": "Agusan River Basin",
        "region": "Caraga",
        "island_group": "Mindanao",
        "susceptibility": 0.84,
        "coords": [
            [125.70, 7.85],
            [126.20, 7.90],
            [126.15, 8.70],
            [125.85, 9.15],
            [125.50, 8.90],
            [125.55, 8.25],
        ],
    },
    {
        "basin_id": "mindanao",
        "name": "Mindanao River Basin",
        "region": "SOCCSKSARGEN / BARMM",
        "island_group": "Mindanao",
        "susceptibility": 0.86,
        "coords": [
            [124.20, 6.70],
            [125.10, 6.65],
            [125.25, 7.15],
            [124.85, 7.45],
            [124.25, 7.30],
            [124.05, 6.95],
        ],
    },
]


BARANGAYS = [
    # Cagayan
    ("cagayan-01", "Sample Centro", "Tuguegarao City", "Cagayan", "cagayan", 18200, 121.73, 17.61),
    ("cagayan-02", "Sample Riverside", "Ilagan City", "Isabela", "cagayan", 9400, 121.89, 17.15),
    ("cagayan-03", "Sample Floodplain", "Tuguegarao City", "Cagayan", "cagayan", 12100, 121.76, 17.64),
    ("cagayan-04", "Sample Upland", "Tabuk City", "Kalinga", "cagayan", 4100, 121.44, 17.45),
    # Agno
    ("agno-01", "Sample Delta", "Dagupan City", "Pangasinan", "agno", 15600, 120.34, 16.04),
    ("agno-02", "Sample Estuary", "Lingayen", "Pangasinan", "agno", 8700, 120.23, 16.02),
    ("agno-03", "Sample Midbasin", "Urdaneta City", "Pangasinan", "agno", 11200, 120.57, 15.98),
    # Pampanga
    ("pampanga-01", "Sample Candaba", "Candaba", "Pampanga", "pampanga", 7800, 120.83, 15.09),
    ("pampanga-02", "Sample Calumpit", "Calumpit", "Bulacan", "pampanga", 13400, 120.77, 14.92),
    ("pampanga-03", "Sample San Fernando", "San Fernando City", "Pampanga", "pampanga", 16900, 120.69, 15.03),
    ("pampanga-04", "Sample Arayat", "Arayat", "Pampanga", "pampanga", 9100, 120.77, 15.15),
    # Marikina
    ("marikina-01", "Sample Tumana", "Marikina City", "Metro Manila", "marikina", 22100, 121.10, 14.66),
    ("marikina-02", "Sample Malanday", "Marikina City", "Metro Manila", "marikina", 19800, 121.09, 14.64),
    ("marikina-03", "Sample Rosario", "Pasig City", "Metro Manila", "marikina", 17500, 121.08, 14.58),
    ("marikina-04", "Sample Lakeshore", "Taytay", "Rizal", "marikina", 14300, 121.13, 14.56),
    # Bicol
    ("bicol-01", "Sample Naga Centro", "Naga City", "Camarines Sur", "bicol", 12800, 123.19, 13.62),
    ("bicol-02", "Sample Bula", "Bula", "Camarines Sur", "bicol", 6400, 123.28, 13.47),
    ("bicol-03", "Sample Minalabac", "Minalabac", "Camarines Sur", "bicol", 5200, 123.18, 13.53),
    # CDO
    ("cdo-01", "Sample Carmen", "Cagayan de Oro City", "Misamis Oriental", "cdo", 14700, 124.66, 8.48),
    ("cdo-02", "Sample Macasandig", "Cagayan de Oro City", "Misamis Oriental", "cdo", 11900, 124.64, 8.46),
    ("cdo-03", "Sample Upland CDO", "Cagayan de Oro City", "Misamis Oriental", "cdo", 4800, 124.70, 8.40),
    # Agusan
    ("agusan-01", "Sample Butuan", "Butuan City", "Agusan del Norte", "agusan", 13200, 125.54, 8.95),
    ("agusan-02", "Sample Libertad", "Butuan City", "Agusan del Norte", "agusan", 8600, 125.52, 8.93),
    ("agusan-03", "Sample Bunawan", "Bunawan", "Agusan del Sur", "agusan", 3900, 125.99, 8.18),
    # Mindanao
    ("mindanao-01", "Sample Cotabato", "Cotabato City", "Maguindanao del Norte", "mindanao", 15100, 124.25, 7.22),
    ("mindanao-02", "Sample Tamontaka", "Cotabato City", "Maguindanao del Norte", "mindanao", 7300, 124.22, 7.18),
    ("mindanao-03", "Sample Datu Piang", "Datu Piang", "Maguindanao del Sur", "mindanao", 6100, 124.50, 7.03),
]


def barangay_polygon(lon: float, lat: float, size: float = 0.018) -> dict:
    return polygon(
        [
            [lon - size, lat - size],
            [lon + size, lat - size],
            [lon + size, lat + size],
            [lon - size, lat + size],
        ]
    )


STATIONS = [
    ("st-tuguegarao", "Sample Tuguegarao Gauge", "cagayan", 121.73, 17.61),
    ("st-ilagan", "Sample Ilagan Gauge", "cagayan", 121.89, 17.15),
    ("st-dagupan", "Sample Dagupan Gauge", "agno", 120.34, 16.04),
    ("st-urdaneta", "Sample Urdaneta Gauge", "agno", 120.57, 15.98),
    ("st-candaba", "Sample Candaba Gauge", "pampanga", 120.83, 15.09),
    ("st-calumpit", "Sample Calumpit Gauge", "pampanga", 120.77, 14.92),
    ("st-science-garden", "Sample Science Garden Gauge", "marikina", 121.04, 14.65),
    ("st-marikina", "Sample Marikina Gauge", "marikina", 121.10, 14.66),
    ("st-naga", "Sample Naga Gauge", "bicol", 123.19, 13.62),
    ("st-cdo", "Sample CDO Gauge", "cdo", 124.65, 8.48),
    ("st-butuan", "Sample Butuan Gauge", "agusan", 125.54, 8.95),
    ("st-cotabato", "Sample Cotabato Gauge", "mindanao", 124.25, 7.22),
]


RIVERS = [
    ("cagayan", "Cagayan River (sample centerline)", [[121.55, 16.40], [121.70, 17.00], [121.75, 17.60], [121.65, 18.20]]),
    ("agno", "Agno River (sample centerline)", [[120.70, 16.20], [120.50, 16.05], [120.30, 16.03]]),
    ("pampanga", "Pampanga River (sample centerline)", [[120.90, 15.70], [120.80, 15.20], [120.75, 14.90]]),
    ("marikina", "Marikina River (sample centerline)", [[121.12, 14.75], [121.10, 14.65], [121.07, 14.58]]),
    ("bicol", "Bicol River (sample centerline)", [[123.40, 13.30], [123.28, 13.48], [123.19, 13.62]]),
    ("cdo", "Cagayan de Oro River (sample centerline)", [[124.70, 8.25], [124.66, 8.40], [124.65, 8.50]]),
    ("agusan", "Agusan River (sample centerline)", [[125.90, 8.10], [125.70, 8.55], [125.54, 8.95]]),
    ("mindanao", "Mindanao River (sample centerline)", [[124.80, 7.05], [124.50, 7.12], [124.25, 7.22]]),
]


def flood_blob(lon: float, lat: float, dx: float, dy: float) -> dict:
    return polygon(
        [
            [lon - dx, lat - dy * 0.4],
            [lon - dx * 0.3, lat - dy],
            [lon + dx * 0.8, lat - dy * 0.6],
            [lon + dx, lat + dy * 0.2],
            [lon + dx * 0.2, lat + dy],
            [lon - dx * 0.7, lat + dy * 0.5],
        ]
    )


SCENARIOS = {
    "dry_watch": {
        "scenario_id": "dry_watch",
        "title": "Dry-season watch",
        "summary": "Low rainfall across sample basins. Used as a baseline monitoring run.",
        "observed_at": "2026-03-12T08:00:00+08:00",
        "flood_extent_file": "flood_extent_dry_watch.geojson",
        "rainfall": {
            "st-tuguegarao": {"mm_24h": 4.0, "mm_72h": 9.0, "antecedent_7d": 18.0},
            "st-ilagan": {"mm_24h": 3.5, "mm_72h": 8.0, "antecedent_7d": 16.0},
            "st-dagupan": {"mm_24h": 2.0, "mm_72h": 5.0, "antecedent_7d": 11.0},
            "st-urdaneta": {"mm_24h": 2.5, "mm_72h": 6.0, "antecedent_7d": 12.0},
            "st-candaba": {"mm_24h": 1.5, "mm_72h": 4.0, "antecedent_7d": 9.0},
            "st-calumpit": {"mm_24h": 1.0, "mm_72h": 3.0, "antecedent_7d": 8.0},
            "st-science-garden": {"mm_24h": 3.0, "mm_72h": 7.0, "antecedent_7d": 14.0},
            "st-marikina": {"mm_24h": 3.2, "mm_72h": 7.5, "antecedent_7d": 15.0},
            "st-naga": {"mm_24h": 5.0, "mm_72h": 12.0, "antecedent_7d": 22.0},
            "st-cdo": {"mm_24h": 6.0, "mm_72h": 14.0, "antecedent_7d": 28.0},
            "st-butuan": {"mm_24h": 7.0, "mm_72h": 16.0, "antecedent_7d": 30.0},
            "st-cotabato": {"mm_24h": 4.5, "mm_72h": 10.0, "antecedent_7d": 20.0},
        },
        "flood_extents": [],
    },
    "habagat_southwest_monsoon": {
        "scenario_id": "habagat_southwest_monsoon",
        "title": "Habagat southwest monsoon",
        "summary": "Persistent monsoon rainfall over western Luzon with expanding floodplain inundation in Pampanga, Agno, and Metro Manila sample barangays.",
        "observed_at": "2026-08-18T14:00:00+08:00",
        "flood_extent_file": "flood_extent_habagat.geojson",
        "rainfall": {
            "st-tuguegarao": {"mm_24h": 28.0, "mm_72h": 64.0, "antecedent_7d": 110.0},
            "st-ilagan": {"mm_24h": 24.0, "mm_72h": 58.0, "antecedent_7d": 98.0},
            "st-dagupan": {"mm_24h": 96.0, "mm_72h": 210.0, "antecedent_7d": 340.0},
            "st-urdaneta": {"mm_24h": 88.0, "mm_72h": 190.0, "antecedent_7d": 310.0},
            "st-candaba": {"mm_24h": 112.0, "mm_72h": 245.0, "antecedent_7d": 380.0},
            "st-calumpit": {"mm_24h": 104.0, "mm_72h": 230.0, "antecedent_7d": 360.0},
            "st-science-garden": {"mm_24h": 78.0, "mm_72h": 165.0, "antecedent_7d": 250.0},
            "st-marikina": {"mm_24h": 92.0, "mm_72h": 188.0, "antecedent_7d": 275.0},
            "st-naga": {"mm_24h": 36.0, "mm_72h": 80.0, "antecedent_7d": 140.0},
            "st-cdo": {"mm_24h": 18.0, "mm_72h": 40.0, "antecedent_7d": 70.0},
            "st-butuan": {"mm_24h": 22.0, "mm_72h": 48.0, "antecedent_7d": 85.0},
            "st-cotabato": {"mm_24h": 30.0, "mm_72h": 70.0, "antecedent_7d": 120.0},
        },
        "flood_extents": [
            ("pampanga", "Pampanga floodplain sample extent", 120.78, 15.02, 0.16, 0.14),
            ("agno", "Agno delta sample extent", 120.32, 16.03, 0.12, 0.08),
            ("marikina", "Marikina riverside sample extent", 121.10, 14.64, 0.06, 0.07),
        ],
    },
    "typhoon_northeast": {
        "scenario_id": "typhoon_northeast",
        "title": "Typhoon rainfall, northeast corridor",
        "summary": "Extreme 24-hour rainfall over Cagayan Valley, Bicol, and eastern Mindanao sample basins, with widespread flood-extent overlap.",
        "observed_at": "2026-11-04T05:00:00+08:00",
        "flood_extent_file": "flood_extent_typhoon.geojson",
        "rainfall": {
            "st-tuguegarao": {"mm_24h": 186.0, "mm_72h": 340.0, "antecedent_7d": 420.0},
            "st-ilagan": {"mm_24h": 172.0, "mm_72h": 318.0, "antecedent_7d": 395.0},
            "st-dagupan": {"mm_24h": 42.0, "mm_72h": 90.0, "antecedent_7d": 150.0},
            "st-urdaneta": {"mm_24h": 38.0, "mm_72h": 84.0, "antecedent_7d": 140.0},
            "st-candaba": {"mm_24h": 55.0, "mm_72h": 120.0, "antecedent_7d": 190.0},
            "st-calumpit": {"mm_24h": 50.0, "mm_72h": 110.0, "antecedent_7d": 175.0},
            "st-science-garden": {"mm_24h": 48.0, "mm_72h": 102.0, "antecedent_7d": 160.0},
            "st-marikina": {"mm_24h": 61.0, "mm_72h": 128.0, "antecedent_7d": 188.0},
            "st-naga": {"mm_24h": 154.0, "mm_72h": 290.0, "antecedent_7d": 360.0},
            "st-cdo": {"mm_24h": 70.0, "mm_72h": 145.0, "antecedent_7d": 210.0},
            "st-butuan": {"mm_24h": 168.0, "mm_72h": 305.0, "antecedent_7d": 380.0},
            "st-cotabato": {"mm_24h": 80.0, "mm_72h": 160.0, "antecedent_7d": 230.0},
        },
        "flood_extents": [
            ("cagayan", "Cagayan floodplain sample extent", 121.78, 17.50, 0.18, 0.22),
            ("bicol", "Bicol floodplain sample extent", 123.22, 13.55, 0.14, 0.12),
            ("agusan", "Agusan lower basin sample extent", 125.54, 8.94, 0.10, 0.10),
            ("marikina", "Marikina corridor sample extent", 121.10, 14.63, 0.05, 0.06),
        ],
    },
}


def write_json(path: Path, payload: dict | list) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    basin_features = [
        feature(
            polygon(item["coords"]),
            {
                "basin_id": item["basin_id"],
                "name": item["name"],
                "region": item["region"],
                "island_group": item["island_group"],
                "susceptibility": item["susceptibility"],
                "sample": True,
                "label": "SAMPLE / SYNTHETIC",
            },
        )
        for item in BASINS
    ]
    write_json(OUT / "basins.geojson", collection(basin_features, "sample_philippine_basins"))

    barangay_features = []
    for bid, name, city, province, basin_id, population, lon, lat in BARANGAYS:
        barangay_features.append(
            feature(
                barangay_polygon(lon, lat),
                {
                    "barangay_id": bid,
                    "name": name,
                    "city": city,
                    "province": province,
                    "basin_id": basin_id,
                    "population": population,
                    "lon": lon,
                    "lat": lat,
                    "sample": True,
                    "label": "SAMPLE / SYNTHETIC",
                },
            )
        )
    write_json(OUT / "barangays.geojson", collection(barangay_features, "sample_barangays"))

    station_features = [
        feature(
            {"type": "Point", "coordinates": [lon, lat]},
            {
                "station_id": sid,
                "name": name,
                "basin_id": basin_id,
                "sample": True,
                "label": "SAMPLE / SYNTHETIC",
            },
        )
        for sid, name, basin_id, lon, lat in STATIONS
    ]
    write_json(OUT / "rainfall_stations.geojson", collection(station_features, "sample_rainfall_stations"))

    river_features = [
        feature(
            {"type": "LineString", "coordinates": coords},
            {"basin_id": basin_id, "name": name, "sample": True, "label": "SAMPLE / SYNTHETIC"},
        )
        for basin_id, name, coords in RIVERS
    ]
    write_json(OUT / "rivers.geojson", collection(river_features, "sample_river_centerlines"))

    scenario_index = []
    for scenario in SCENARIOS.values():
        flood_features = [
            feature(
                flood_blob(lon, lat, dx, dy),
                {
                    "extent_id": f"{scenario['scenario_id']}-{basin_id}",
                    "basin_id": basin_id,
                    "name": name,
                    "scenario_id": scenario["scenario_id"],
                    "sample": True,
                    "label": "SAMPLE / SYNTHETIC",
                    "method_note": "Inspired by NASA ARSET optical/SAR flood mapping: inundation polygons derived here from synthetic scenario extents.",
                },
            )
            for basin_id, name, lon, lat, dx, dy in scenario["flood_extents"]
        ]
        write_json(
            OUT / scenario["flood_extent_file"],
            collection(flood_features, scenario["flood_extent_file"].replace(".geojson", "")),
        )
        rainfall_rows = []
        for sid, name, basin_id, lon, lat in STATIONS:
            obs = scenario["rainfall"][sid]
            rainfall_rows.append(
                {
                    "station_id": sid,
                    "station_name": name,
                    "basin_id": basin_id,
                    "lon": lon,
                    "lat": lat,
                    "observed_at": scenario["observed_at"],
                    "mm_24h": obs["mm_24h"],
                    "mm_72h": obs["mm_72h"],
                    "antecedent_7d": obs["antecedent_7d"],
                    "sample": True,
                    "label": "SAMPLE / SYNTHETIC",
                }
            )
        rainfall_name = f"rainfall_{scenario['scenario_id']}.json"
        write_json(OUT / rainfall_name, {"scenario_id": scenario["scenario_id"], "observations": rainfall_rows})
        scenario_index.append(
            {
                "scenario_id": scenario["scenario_id"],
                "title": scenario["title"],
                "summary": scenario["summary"],
                "observed_at": scenario["observed_at"],
                "rainfall_file": rainfall_name,
                "flood_extent_file": scenario["flood_extent_file"],
                "sample": True,
            }
        )

    write_json(
        OUT / "scenarios.json",
        {
            "disclaimer": "All rainfall, basin, barangay, and flood-extent values in this folder are synthetic samples for the Flood Alert Agent PH MVP. They are not official warnings.",
            "scenarios": scenario_index,
        },
    )
    print(f"Wrote sample data to {OUT}")


if __name__ == "__main__":
    main()
