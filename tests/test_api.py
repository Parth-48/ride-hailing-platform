import pytest
from fastapi.testclient import TestClient 
from app.api.main import app

client = TestClient(app)

def _create_sample_trip() -> str:

    response = client.post(
        "/trips",
        json={
            "rider_id": "rider_1",
            "pickup_latitude": 19.0760,
            "pickup_longitude": 72.8777,
            "dropoff_latitude": 19.2183,
            "dropoff_longitude": 72.9781,
        },
    )
    assert response.status_code == 201
    return response.json()["trip_id"]

def test_create_trip_returns_201_and_requested_status():
    response = client.post(
        "/trips",
        json={
            "rider_id": "rider_1",
            "pickup_latitude": 19.0760,
            "pickup_longitude": 72.8777,
            "dropoff_latitude": 19.2183,
            "dropoff_longitude": 72.9781,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "requested"
    assert body["rider_id"] == "rider_1"
    assert body["driver_id"] is None
    assert "trip_id" in body

def test_create_trip_rejects_invalid_latitude():
    response = client.post(
        "/trips",
        json={
            "rider_id": "rider_1",
            "pickup_latitude": 999,  # invalid
            "pickup_longitude": 72.8777,
            "dropoff_latitude": 19.2183,
            "dropoff_longitude": 72.9781,
        },
    )
    assert response.status_code == 422 

def test_create_trip_rejects_missing_rider_id():
    response = client.post(
        "/trips",
        json={
            "pickup_latitude": 19.0760,
            "pickup_longitude": 72.8777,
            "dropoff_latitude": 19.2183,
            "dropoff_longitude": 72.9781,
        },
    )
    assert response.status_code == 422

def test_get_trip_returns_correct_trip():
    trip_id = _create_sample_trip()
    response = client.get(f"/trips/{trip_id}")
    assert response.status_code == 200
    assert response.json()["trip_id"] == trip_id

def test_get_nonexistent_trip_returns_404():
    response = client.get("/trips/does-not-exist")
    assert response.status_code == 404

def test_full_trip_lifecycle_end_to_end():
    trip_id = _create_sample_trip()

    r = client.post(f"/trips/{trip_id}/accept", json={"driver_id": "driver_9"})
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"
    assert r.json()["driver_id"] == "driver_9"

    r = client.post(f"/trips/{trip_id}/start")
    assert r.status_code == 200
    assert r.json()["status"] == "in_progress"

    r = client.post(f"/trips/{trip_id}/complete")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "completed"
    assert body["distance_km"] > 0
    assert body["fare"] > 0

def test_cannot_accept_already_completed_trip():

    trip_id = _create_sample_trip()
    client.post(f"/trips/{trip_id}/accept", json={"driver_id": "driver_9"})
    client.post(f"/trips/{trip_id}/start")
    client.post(f"/trips/{trip_id}/complete")

    r = client.post(f"/trips/{trip_id}/accept", json={"driver_id": "driver_10"})
    assert r.status_code == 409

def test_cannot_start_a_trip_that_was_never_accepted():
    trip_id = _create_sample_trip()
    r = client.post(f"/trips/{trip_id}/start")
    assert r.status_code == 409

def test_cancel_requested_trip():
    trip_id = _create_sample_trip()
    r = client.post(f"/trips/{trip_id}/cancel", json={"reason": "rider changed mind"})
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled" 

def test_cannot_cancel_in_progress_trip():
    trip_id = _create_sample_trip()
    client.post(f"/trips/{trip_id}/accept", json={"driver_id": "driver_9"})
    client.post(f"/trips/{trip_id}/start")
 
    r = client.post(f"/trips/{trip_id}/cancel", json={"reason": "too late"})
    assert r.status_code == 409

def test_list_trips_includes_created_trip():
    trip_id = _create_sample_trip()
    r = client.get("/trips")
    assert r.status_code == 200
    trip_ids = [t["trip_id"] for t in r.json()]
    assert trip_id in trip_ids