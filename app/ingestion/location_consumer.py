from app.ingestion.location_stream import LocationStreamClient
from app.spatial.geo_index import GeoIndexClient

class LocationConsumer:

    def __init__(self, stream_client: LocationStreamClient, geo_index: GeoIndexClient, consumer_name: str="consumer-1"):
        self._stream_client = stream_client
        self._geo_index = geo_index
        self._consumer_name = consumer_name

    def process_batch(self, batch_size: int=10) -> int:

        pings = self._stream_client.read_pending(self._consumer_name, count=batch_size)

        for ping in pings:
            self._handle_ping(ping)
            self._stream_client.ack(ping["_message_id"])

        return len(pings)

    def _handle_ping(self, ping: dict) -> None:

        self._geo_index.update_driver_location(
            driver_id = ping["driver_id"],
            latitude = ping["latitude"],
            longitude = ping["longitude"],
        )

    def run_forever(self, poll_interval_seconds: float=0.5) -> None:

        import time
        while True:
            processed = self.process_batch()
            if processed == 0:
                time.sleep(poll_interval_seconds)