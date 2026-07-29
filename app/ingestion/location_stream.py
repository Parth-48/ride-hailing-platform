from abc import ABC, abstractmethod
from typing import Optional, Dict
import time 

STREAM_NAME = "driver_locations"
CONSUMER_GROUP = "location_processors"

class LocationStreamClient(ABC):

    @abstractmethod
    def add_ping(self, driver_id: str, latitude: float, longitude: float) -> str:
        ...

    @abstractmethod
    def read_pending(self, consumer_name: str, count: int = 10) -> list[Dict]:
        ...
    
    @abstractmethod
    def ack(self, message_id: str) -> None:
        ...


class RedisLocationStreamClient(LocationStreamClient):

    def __init__(self, redis_client, consumer_group: str = CONSUMER_GROUP):
        self._redis = redis_client
        self._consumer_group = consumer_group
        self._ensure_group_exists()

    def _ensure_group_exists(self) -> None:

        try:
            self._redis.xgroup_create(
                STREAM_NAME, self._consumer_group, id="0", mkstream=True
            )
        except Exception as e:
            if "BUSYGROUP" not in str(e):
                raise

    def add_ping(self, driver_id: str, latitude: float, longitude: float) -> str:
        message_id = self._redis.xadd(
            STREAM_NAME,
            {
                "driver_id": driver_id,
                "latitude": str(latitude),
                "longitude": str(longitude),
                "timestamp": str(time.time()),
            },
        )
        return message_id

    def read_pending(self, consumer_name: str, count: int=10) -> list[dict]:
        response = self._redis.xreadgroup(
            self._consumer_group, consumer_name, {STREAM_NAME:">"}, count=count
        )

        results=[]
        if response:
            for _stream_name, messages in response:
                for message_id, fields in messages:
                    parsed = dict(fields)
                    parsed["_message_id"] = message_id
                    parsed["latitude"] = float(parsed["latitude"])
                    parsed["longitude"] = float(parsed["longitude"])
                    parsed["timestamp"] = float(parsed["timestamp"])
                    results.append(parsed)
        return results

    def ack(self, message_id: str) -> None:
        self._redis.xack(STREAM_NAME, self._consumer_group, message_id)

        