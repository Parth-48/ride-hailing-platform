import itertools
import time
from app.ingestion.location_stream import LocationStreamClient

class FakeLocationStreamClient(LocationStreamClient):
    def __init__(self):
        self._messages: list[dict] = []
        self._id_counter = itertools.count(1)
        self._acked_ids: set[str] = set()

    def add_ping(self, driver_id: str, latitude: float, longitude: float) -> str:
        message_id = str(next(self._id_counter))
        self._messages.append(
            {
                "_message_id": message_id,
                "driver_id": driver_id,
                "latitude": latitude,
                "longitude": longitude,
                "timestamp": time.time(),
            }
        )
        return message_id

    def read_pending(self, consumer_name: str, count: int=10) -> list[dict]:
        unacked = [m for m in self._messages if m["_message_id"] not in self._acked_ids]
        return unacked[:count]

    def ack(self, message_id: str) -> None:
        self._acked_ids.add(message_id)

    def pending_count(self) -> int:
        return len([m for m in self._messages if m["_message_id"] not in self._acked_ids])
