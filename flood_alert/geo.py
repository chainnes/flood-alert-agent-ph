"""Lightweight GeoJSON helpers for the MVP pipeline.

These functions are sufficient for sample polygons and points. They are not a
replacement for a full GIS engine such as PostGIS or GDAL.
"""

from __future__ import annotations

from typing import Any, Iterable


def as_feature_collection(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("type") == "FeatureCollection":
        return payload
    if payload.get("type") == "Feature":
        return {"type": "FeatureCollection", "features": [payload]}
    raise ValueError("Expected a GeoJSON FeatureCollection or Feature")


def iter_coords(geometry: dict[str, Any]) -> Iterable[list[float]]:
    gtype = geometry.get("type")
    coords = geometry.get("coordinates")
    if gtype == "Point":
        yield coords
    elif gtype in {"MultiPoint", "LineString"}:
        yield from coords
    elif gtype in {"MultiLineString", "Polygon"}:
        for ring in coords:
            yield from ring
    elif gtype == "MultiPolygon":
        for polygon in coords:
            for ring in polygon:
                yield from ring
    else:
        raise ValueError(f"Unsupported geometry type: {gtype}")


def centroid(geometry: dict[str, Any]) -> tuple[float, float]:
    points = list(iter_coords(geometry))
    if not points:
        raise ValueError("Geometry has no coordinates")
    lon = sum(p[0] for p in points) / len(points)
    lat = sum(p[1] for p in points) / len(points)
    return lon, lat


def point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    inside = False
    j = len(ring) - 1
    for i, (xi, yi) in enumerate((pt[0], pt[1]) for pt in ring):
        xj, yj = ring[j][0], ring[j][1]
        intersects = ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-16) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def point_in_polygon(lon: float, lat: float, geometry: dict[str, Any]) -> bool:
    gtype = geometry.get("type")
    if gtype == "Polygon":
        rings = geometry["coordinates"]
        if not rings or not point_in_ring(lon, lat, rings[0]):
            return False
        return not any(point_in_ring(lon, lat, hole) for hole in rings[1:])
    if gtype == "MultiPolygon":
        return any(
            point_in_polygon(lon, lat, {"type": "Polygon", "coordinates": poly})
            for poly in geometry["coordinates"]
        )
    if gtype == "Point":
        return geometry["coordinates"][0] == lon and geometry["coordinates"][1] == lat
    raise ValueError(f"point_in_polygon does not support {gtype}")


def _rings(geometry: dict[str, Any]) -> list[list[list[float]]]:
    gtype = geometry.get("type")
    if gtype == "Polygon":
        return geometry["coordinates"]
    if gtype == "MultiPolygon":
        rings: list[list[list[float]]] = []
        for poly in geometry["coordinates"]:
            rings.extend(poly)
        return rings
    return []


def _segments(ring: list[list[float]]) -> Iterable[tuple[list[float], list[float]]]:
    for i in range(len(ring) - 1):
        yield ring[i], ring[i + 1]


def _orient(a: list[float], b: list[float], c: list[float]) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a: list[float], b: list[float], c: list[float]) -> bool:
    return (
        min(a[0], b[0]) <= c[0] <= max(a[0], b[0])
        and min(a[1], b[1]) <= c[1] <= max(a[1], b[1])
    )


def segments_intersect(a1: list[float], a2: list[float], b1: list[float], b2: list[float]) -> bool:
    o1 = _orient(a1, a2, b1)
    o2 = _orient(a1, a2, b2)
    o3 = _orient(b1, b2, a1)
    o4 = _orient(b1, b2, a2)
    if o1 == 0 and _on_segment(a1, a2, b1):
        return True
    if o2 == 0 and _on_segment(a1, a2, b2):
        return True
    if o3 == 0 and _on_segment(b1, b2, a1):
        return True
    if o4 == 0 and _on_segment(b1, b2, a2):
        return True
    return (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0)


def geometries_intersect(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Return True when polygons overlap or a point falls inside a polygon."""
    if a.get("type") == "Point":
        lon, lat = a["coordinates"][:2]
        return point_in_polygon(lon, lat, b) if b.get("type") in {"Polygon", "MultiPolygon"} else False
    if b.get("type") == "Point":
        return geometries_intersect(b, a)

    a_rings = _rings(a)
    b_rings = _rings(b)
    if not a_rings or not b_rings:
        return False

    for ring in a_rings:
        for lon, lat, *_ in ring:
            if point_in_polygon(lon, lat, b):
                return True
    for ring in b_rings:
        for lon, lat, *_ in ring:
            if point_in_polygon(lon, lat, a):
                return True
    for a_ring in a_rings:
        for b_ring in b_rings:
            for a1, a2 in _segments(a_ring):
                for b1, b2 in _segments(b_ring):
                    if segments_intersect(a1, a2, b1, b2):
                        return True
    return False


def overlap_ratio(area: dict[str, Any], flood: dict[str, Any]) -> float:
    """Estimate inundation share for a barangay polygon against a flood polygon.

    Uses a 5x5 sample of the barangay bounding box. This is a transparent MVP
    stand-in for a full raster/vector zonal statistic.
    """
    if not geometries_intersect(area, flood):
        return 0.0
    points = list(iter_coords(area))
    lons = [p[0] for p in points]
    lats = [p[1] for p in points]
    min_lon, max_lon = min(lons), max(lons)
    min_lat, max_lat = min(lats), max(lats)
    hits = 0
    samples = 0
    for i in range(5):
        for j in range(5):
            lon = min_lon + (max_lon - min_lon) * (i + 0.5) / 5
            lat = min_lat + (max_lat - min_lat) * (j + 0.5) / 5
            if point_in_polygon(lon, lat, area):
                samples += 1
                if point_in_polygon(lon, lat, flood):
                    hits += 1
    if samples == 0:
        clon, clat = centroid(area)
        return 1.0 if point_in_polygon(clon, clat, flood) else 0.35
    return hits / samples
