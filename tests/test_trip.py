import pytest
from app.domain.trip import Trip, TripStatus, IllegalTripTransition

# Correct Lifecycle Paths

def test_new_trip_starts_as_requested():
    trip = Trip(trip_id="t1", rider_id="rider1")
    assert trip.status == TripStatus.REQUESTED

def test_requested_trip_can_be_accepted():
    trip = Trip(trip_id="t1", rider_id="rider1")
    trip.accept(driver_id="driver1")
    assert trip.status == TripStatus.ACCEPTED
    assert trip.context.driver_id == "driver1"
    assert trip.context.accepted_at is not None

def test_accepted_trip_can_start():
    trip = Trip(trip_id="t1", rider_id="rider1")
    trip.accept(driver_id="driver1")
    trip.start()
    assert trip.status == TripStatus.IN_PROGRESS
    assert trip.context.started_at is not None

def test_in_progress_trip_can_complete():
    trip = Trip(trip_id="t1", rider_id="rider1")
    trip.accept(driver_id="driver1")
    trip.start()
    trip.complete()
    assert trip.status == TripStatus.COMPLETED
    assert trip.context.completed_at is not None


# Cancellation Paths

def test_requested_trip_can_be_cancelled():
    trip = Trip(trip_id="t1", rider_id="rider1")
    trip.cancel(reason="rider changed mind")
    assert trip.status == TripStatus.CANCELLED
    assert trip.context.cancellation_reason == "rider changed mind"

def test_accepted_trip_can_be_cancelled():
    trip = Trip(trip_id="t1", rider_id="rider1")
    trip.accept(driver_id="driver1")
    trip.cancel(reason="driver ran late")
    assert trip.status == TripStatus.CANCELLED


# Illegal transactions

def test_cannot_start_a_trip_that_was_never_accepted():
    trip = Trip(trip_id="t1", rider_id="rider1")
    with pytest.raises(IllegalTripTransition):
        trip.start()

def test_cannot_complete_a_trip_that_never_started():
    trip = Trip(trip_id="t1", rider_id="rider1")
    with pytest.raises(IllegalTripTransition):
        trip.complete()

def test_cannot_cancel_a_trip_that_is_in_progress():
    trip = Trip(trip_id="t1", rider_id="rider1")
    trip.accept(driver_id="driver1")
    trip.start()
    with pytest.raises(IllegalTripTransition):
        trip.cancel(reason="too late")

def test_cannot_accept_an_already_accepted_trip():
    trip = Trip(trip_id="t1", rider_id="rider1")
    trip.accept(driver_id="driver1")
    with pytest.raises(IllegalTripTransition):
        trip.accept(driver_id="driver2")

def test_terminal_states_reject_everything():
    completed_trip = Trip(trip_id="t1", rider_id="rider1")
    completed_trip.accept(driver_id="driver1")
    completed_trip.start()
    completed_trip.complete()

    with pytest.raises(IllegalTripTransition):
        completed_trip.accept(driver_id="driver2")
    with pytest.raises(IllegalTripTransition):
        completed_trip.cancel(reason="too late")
    
    cancelled_trip = Trip(trip_id="t2", rider_id="rider1")
    cancelled_trip.cancel(reason="changed mind")

    with pytest.raises(IllegalTripTransition):
        cancelled_trip.start()