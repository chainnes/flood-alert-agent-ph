from flood_alert.geo import geometries_intersect, overlap_ratio, point_in_polygon

SQUARE = {
    "type": "Polygon",
    "coordinates": [[[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]]],
}


def test_point_in_polygon_inside_and_outside():
    assert point_in_polygon(1, 1, SQUARE) is True
    assert point_in_polygon(3, 3, SQUARE) is False


def test_overlap_ratio_full_and_none():
    inner = {
        "type": "Polygon",
        "coordinates": [[[0.5, 0.5], [1.5, 0.5], [1.5, 1.5], [0.5, 1.5], [0.5, 0.5]]],
    }
    far = {
        "type": "Polygon",
        "coordinates": [[[5, 5], [6, 5], [6, 6], [5, 6], [5, 5]]],
    }
    assert geometries_intersect(inner, SQUARE) is True
    assert overlap_ratio(inner, SQUARE) == 1.0
    assert overlap_ratio(far, SQUARE) == 0.0
