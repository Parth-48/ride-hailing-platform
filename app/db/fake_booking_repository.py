import threading
from app.db.booking_repository import (BookingRepository, InsufficientBalanceError, DriverUnavailableError,)


class FakeBookingRepository(BookingRepository):
    def __init__(self):
        self._wallets: dict[str, float] = {}
        self._driver_status: dict[str, str] = {}
        self._trips: list[dict] = []
        self._trip_id_counter = 0

        self._driver_locks: dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()

    #helpers
    def set_wallet_balance(self, user_id: str, balance: float) -> None:
        self._wallets[user_id] = balance
    
    def set_driver_status(self, driver_id: str, status: str) -> None:
        self._driver_status[driver_id] = status
        self._get_lock(driver_id)

    def get_wallet_balance(self, user_id: str) -> float:
        return self._wallets.get(user_id, 0.0)

    def get_driver_status(self, driver_id: str) -> str:
        return self._driver_status.get(driver_id, "unknown")
    
    def _get_lock(self, driver_id: str) -> threading.Lock:
        with self._locks_guard:
            if driver_id not in self._driver_locks:
                self._driver_locks[driver_id] = threading.Lock()
            return self._driver_locks[driver_id]

    #Booking Repository interface
    def debit_wallet(self, user_id: str, amount: float) -> None:
        current = self._wallets.get(user_id, 0.0)
        if current < amount:
            raise InsufficientBalanceError(f"Insufficient balance for {user_id}")
        self._wallets[user_id] = current - amount

    def credit_wallet(self, user_id: str, amount: float) -> None:
        self._wallets[user_id] = self._wallets.get(user_id, 0.0) + amount

    def reserve_driver(self, driver_id: str) -> None:
        lock = self._get_lock(driver_id)

        with lock:
            if self._driver_status.get(driver_id) != "available":
                raise DriverUnavailableError(f"Driver {driver_id} is not available")
            self._driver_status[driver_id] = "booked"
        
    def release_driver(self, driver_id: str) -> None:
        lock = self._get_lock(driver_id)
        with lock:
            self._driver_status[driver_id] = "available"
        
    def create_trip_record(self, rider_id: str, driver_id: str, fare: float) -> str:
        self._trip_id_counter += 1
        trip_id = f"trip_{self._trip_id_counter}"
        self._trips.append({
            "trip_id": trip_id, "rider_id": rider_id, "driver_id": driver_id, "fare": fare,
        })
        return trip_id
