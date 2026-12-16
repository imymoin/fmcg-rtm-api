from math import pi

import pytest

from app.domain.geo import (
    EARTH_RADIUS_METERS,
    Coordinate,
    GeofenceValidator,
    OutletDistanceSorter,
    haversine_meters,
)


def test_sorts_outlets_nearest_to_farthest():
    origin = Coordinate(28.7975, 76.1322)
    far, near, middle = (Coordinate(28.8200, 76.1322), Coordinate(28.7980, 76.1325),
                         Coordinate(28.8050, 76.1322))

    result = OutletDistanceSorter.nearest_first(origin, [far, near, middle])

    assert [outlet for outlet, _ in result] == [near, middle, far]
    assert [d for _, d in result] == sorted(d for _, d in result)


def test_haversine_matches_known_arc_length():
    one_degree = pi * EARTH_RADIUS_METERS / 180
    assert haversine_meters(Coordinate(0, 0), Coordinate(1, 0)) == pytest.approx(one_degree)
    assert haversine_meters(Coordinate(5, 5), Coordinate(5, 5)) == 0


def test_geofence_boundary_is_inclusive():
    fence = GeofenceValidator(500)
    assert fence.is_within(500.0)
    assert not fence.is_within(500.001)
