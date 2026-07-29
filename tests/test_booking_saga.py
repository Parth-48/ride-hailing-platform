import threading
import pytest
from app.db.booking_saga import BookingSaga, BookingFailedError
from app.db.fake_booking_repository import FakeBookingRepository

def _make_saga_with_setup(rider_balance: float, driver_status: str = "available"):
    repo = FakeBookingRepository()
    repo.set_wallet_balance("rider_1", rider_balance)
    repo.set_driver_status("driver_1", driver_status)
    saga = BookingSaga(repo)
    return repo, saga

#happy path

def test_successful_booking_debits_wallet_and_reserves_driver():
    repo, saga = _make_saga_with_setup(rider_balance=500.0)

    result = saga.book_ride(rider_id="rider_1", driver_id="driver_1", fare=150.0)

    assert result.trip_id is not None
    assert repo.get_wallet_balance("rider_1") == 350.0
    assert repo.get_driver_status("driver_1") == "booked"

#failure path

def test_booking_fails_wtih_insufficient_balance():
    repo, saga = _make_saga_with_setup(rider_balance=50.0)

    with pytest.raises(BookingFailedError) as exc_info:
        saga.book_ride(rider_id="rider_1", driver_id="driver_1", fare=150.0)
    
    assert "Insufficient" in exc_info.value.reason
    assert repo.get_wallet_balance("rider_1") == 50.0
    assert repo.get_driver_status("driver_1") == "available"

def test_booking_fails_when_driver_unavailable_and_refund_wallet():
    repo, saga = _make_saga_with_setup(rider_balance=500.0, driver_status="booked")

    with pytest.raises(BookingFailedError) as exc_info:
        saga.book_ride(rider_id="rider_1", driver_id="driver_1", fare=150.0)

    assert "not available" in exc_info.value.reason.lower() or "unavailable" in exc_info.value.reason.lower() or "no longer" in exc_info.value.reason.lower()
    assert repo.get_wallet_balance("rider_1") == 500.0

#concurrency 

def test_concurrent_booking_attempts_only_one_succeeds():
    repo = FakeBookingRepository()
    repo.set_wallet_balance("rider_1", 500.0)
    repo.set_wallet_balance("rider_2", 500.0)
    repo.set_driver_status("driver_1", "available")

    saga = BookingSaga(repo)

    results = {"successes": 0, "failures": 0}
    results_lock = threading.Lock()

    def attempt_booking(rider_id: str):
        try:
            saga.book_ride(rider_id=rider_id, driver_id="driver_1", fare=150.0)
            with results_lock:
                results["successes"] += 1
        except BookingFailedError:
            with results_lock:
                results["failures"] += 1
    
    thread_a = threading.Thread(target=attempt_booking, args=("rider_1",))
    thread_b = threading.Thread(target=attempt_booking, args=("rider_2",))

    thread_a.start()
    thread_b.start()
    thread_a.join()
    thread_b.join()

    assert results["successes"] == 1
    assert results["failures"] == 1

    total_balance = repo.get_wallet_balance("rider_1") + repo.get_wallet_balance("rider_2")
    assert total_balance == 850.0

def test_many_concurrent_attempts_on_same_driver_still_only_one_wins():
    repo = FakeBookingRepository()
    for i in range(20):
        repo.set_wallet_balance(f"rider_{i}", 500.0)
    repo.set_driver_status("driver_1", "available")

    saga = BookingSaga(repo)
    results = {"successes": 0, "failures": 0}
    results_lock = threading.Lock()

    def attempt_booking(rider_id: str):
        try:
            saga.book_ride(rider_id=rider_id, driver_id="driver_1", fare=150.0)
            with results_lock:
                results["successes"] += 1
        except BookingFailedError:
            with results_lock:
                results["failures"] += 1
    
    threads = [threading.Thread(target=attempt_booking, args=(f"rider_{i}",)) for i in range(20)]

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results["successes"] == 1
    assert results["failures"] == 19
