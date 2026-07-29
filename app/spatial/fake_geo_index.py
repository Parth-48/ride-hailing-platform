from app.spatial.geo_index import GeoIndexClient
from app.domain.geo import Coordinate, haversine_distance_km

class FakeGeoIndexClient(GeoIndexClient):
    def __init__(self):
        self._locations: dict[str, Coordinate] = {}

    def update_driver_location(self, driver_id: str, latitude: float, longitude: float) -> None:
        self._locations[driver_id] = Coordinate(latitude, longitude)


    def remove_driver(self, driver_id: str) -> None:
        self._locations.pop(driver_id, None)


    def find_nearby_drivers(self, latitude: float, longitude: float, radius_km: float, limit: int=10) -> list[dict]:
        center = Coordinate(latitude, longitude)
        results = []

        for driver_id, driver_locations in self._locations.items():
            distance = haversine_distance_km(center, driver_locations)
            if distance <= radius_km:
                results.append({"driver_id": driver_id, "distance_km": distance})
            
        results.sort(key=lambda r: r["distance_km"])
        return results[:limit]

    def driver_count(self) -> int:
        return len(self._locations)