import math
from dataclasses import dataclass

EARTH_RADIUS_KM = 6371.0

@dataclass(frozen=True)
class Coordinate:
    latitude: float
    longitude: float

    def __post_init__(self):
        if not (-90.0 <= self.latitude <= 90.0):
            raise ValueError(f"Invalid latitude: {self.latitude}")
        if not (-180.0 <= self.longitude <= 180.0):
            raise ValueError(f"Invalid longitude: {self.longitude}")

def haversine_distance_km(point_a: Coordinate, point_b: Coordinate) -> float:
    lat1_rad = math.radians(point_a.latitude)
    lat2_rad = math.radians(point_b.latitude)
    delta_lat = math.radians(point_b.latitude - point_a.latitude)
    delta_lon = math.radians(point_b.longitude - point_a.longitude)

    a = ( math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2)

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    return round(EARTH_RADIUS_KM * c, 3)

def estimate_eta_minutes(distance_km: float, avg_speed_kmh: float = 30.0) -> float:
    if avg_speed_kmh <= 0:
        raise ValueError("avg_speed_kmh must be greater than 0")
    
    hours = distance_km / avg_speed_kmh
    return round(hours * 60 , 1)