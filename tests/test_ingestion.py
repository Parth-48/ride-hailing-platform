import pytest
from app.ingestion.fake_location_stream import FakeLocationStreamClient
from app.ingestion.location_consumer import LocationConsumer

def test_producer_can_add_pings_without_a_consumer_running():

    stream = FakeLocationStreamClient()

    for i in range(1000):
        stream.add_ping(driver_id=f"driver_{i%10}", latitude=19.0, longitude=72.0)

    assert stream.pending_count() == 1000

def test_consumer_processes_pings_in_batches():
    stream = FakeLocationStreamClient()
    consumer = LocationConsumer(stream_client=stream)

    for i in range(25):
        stream.add_ping(driver_id=f"driver_1", latitude=19.0, longitude=72.0)

    processed_first_batch = consumer.process_batch(batch_size=10)
    assert processed_first_batch == 10
    assert stream.pending_count() == 15

    processed_second_batch = consumer.process_batch(batch_size=10)
    assert processed_second_batch == 10
    assert stream.pending_count() == 5

    processed_third_batch = consumer.process_batch(batch_size=10)
    assert processed_third_batch == 5
    assert stream.pending_count() == 0


def test_consumer_stores_latest_location_per_driver():
    stream = FakeLocationStreamClient()
    consumer = LocationConsumer(stream_client=stream)

    stream.add_ping(driver_id="driver_1", latitude=19.01, longitude=72.01)
    stream.add_ping(driver_id="driver_1", latitude=19.02, longitude=72.02)

    consumer.process_batch()

    assert consumer.latest_driver_locations["driver_1"]["latitude"] == 19.02


def test_consumer_handles_multiple_different_drivers():
    stream = FakeLocationStreamClient()
    consumer = LocationConsumer(stream_client=stream)

    stream.add_ping(driver_id=f"driver_1", latitude=19.0, longitude=72.0)
    stream.add_ping(driver_id=f"driver_2", latitude=20.0, longitude=73.0)
    stream.add_ping(driver_id=f"driver_3", latitude=21.0, longitude=74.0)

    consumer.process_batch()
    assert len(consumer.latest_driver_locations) == 3
    assert consumer.latest_driver_locations["driver_2"]["latitude"] == 20.0


def test_unprocessed_pings_are_not_lost_if_batch_is_smaller_than_total():
    stream = FakeLocationStreamClient()
    consumer = LocationConsumer(stream_client=stream)

    for _ in range(100):
        stream.add_ping(driver_id="driver_x", latitude=19.0, longitude=72.0)

    total_processed = 0
    while True:
        processed = consumer.process_batch(batch_size=7)
        total_processed += processed
        if processed == 0:
            break
     
    assert total_processed == 100
    assert stream.pending_count() == 0
