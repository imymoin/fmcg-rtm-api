"""Pure geographic logic: no framework or database imports."""
from collections.abc import Sequence
from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from typing import Protocol, TypeVar

EARTH_RADIUS_METERS = 6_371_008.8


class Located(Protocol):
    lat: float
    lng: float


@dataclass(frozen=True)
class Coordinate:
    lat: float
    lng: float


def haversine_meters(a: Located, b: Located) -> float:
    lat_a, lat_b = radians(a.lat), radians(b.lat)
    d_lat = lat_b - lat_a
    d_lng = radians(b.lng - a.lng)
    h = sin(d_lat / 2) ** 2 + cos(lat_a) * cos(lat_b) * sin(d_lng / 2) ** 2
    # min() guards against floating point drift pushing h just above 1
    return 2 * EARTH_RADIUS_METERS * asin(min(1.0, sqrt(h)))


T = TypeVar("T", bound=Located)


class OutletDistanceSorter:
    @staticmethod
    def nearest_first(origin: Located, outlets: Sequence[T]) -> list[tuple[T, float]]:
        measured = [(outlet, haversine_meters(origin, outlet)) for outlet in outlets]
        return sorted(measured, key=lambda pair: pair[1])


class GeofenceValidator:
    def __init__(self, radius_meters: float = 500.0) -> None:
        self.radius_meters = radius_meters

    def is_within(self, distance_meters: float) -> bool:
        return distance_meters <= self.radius_meters

    def distance(self, point: Located, target: Located) -> float:
        return haversine_meters(point, target)
