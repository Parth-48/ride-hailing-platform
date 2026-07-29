from abc import ABC, abstractmethod
from typing import Optional

GEO_KEY = "driver_locations_geo"

class GeoIndexClient(ABC):
    @abstractmethod
    def update_driver_location(self, driver_id: str, latitude: float, longitude: float) -> None:
        ...
    
    @abstractmethod
    def remove_driver(self, driver_id: str) -> None:
        ...

    @abstractmethod
    def find_nearby_drivers(self, latitude: float, longitude: float, radius_km: float, limit: int=10) -> list[dict]:
        ...


class RedisGeoIndexClient(GeoIndexClient):

    def __init__(self, redis_client):
        self._redis = redis_client

    def update_driver_location(self, driver_id: str, latitude: float, longitude: float) -> None:
        self._redis.geoadd(GEO_KEY, (longitude, latitude, driver_id))

    def remove_driver(self, driver_id: str) -> None:
        self._redis.zrem(GEO_KEY, driver_id)

    def find_nearby_drivers(self, latitude: float, longitude: float, radius_km: float, limit: int=10) -> list[dict]:

        results = self._redis.geosearch(GEO_KEY, longitude=longitude, latitude=latitude, radius=radius_km, unit="km", withdist=True, sort="ASC", count=limit,)

        return [
            {"driver_id": member, "distance_km": round(float(distance),3)} 
            for member, distance in results
        ]