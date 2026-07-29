from dataclasses import dataclass 
from app.db.booking_repository import (BookingRepository, InsufficientBalanceError, DriverUnavailableError)

class BookingFailedError(Exception):

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


@dataclass
class BookingResult:
    trip_id: str
    rider_id: str
    driver_id: str
    fare: float

class BookingSaga:

    def __init__(self, repository: BookingRepository):
        self._repo = repository
    
    def book_ride(self, rider_id: str, driver_id: str, fare: float) -> BookingResult:

        #debit wallet
        try:
            self._repo.debit_wallet(rider_id, fare)
        except InsufficientBalanceError:
            raise BookingFailedError("Insufficient wallet balance")

        #reserve driver
        try:
            self._repo.reserve_driver(driver_id)
        except DriverUnavailableError:
            self._repo.credit_wallet(rider_id, fare)
            raise BookingFailedError("Driver is no longer available")

        #create trip record
        try:
            trip_id = self._repo.create_trip_record(rider_id, driver_id, fare)
        except Exception as e:
            self._repo.release_driver(driver_id)
            self._repo.credit_wallet(rider_id, fare)
            raise BookingFailedError(f"Failed to create trip record: {e}")

        return BookingResult(trip_id=trip_id, rider_id=rider_id, driver_id=driver_id, fare=fare)

        