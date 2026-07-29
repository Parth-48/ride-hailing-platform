from abc import ABC, abstractmethod

class InsufficientBalanceError(Exception):
    pass

class DriverUnavailableError(Exception):
    pass

class BookingRepository(ABC):
    @abstractmethod
    def debit_wallet(self, user_id: str, amount: float) -> None:
        ...

    @abstractmethod
    def credit_wallet(self, user_id: str, amount: float) -> None:
        ...
    
    @abstractmethod
    def reserve_driver(self, driver_id: str) -> None:
        ...

    @abstractmethod
    def release_driver(self, driver_id) -> None:
        ...
    
    @abstractmethod
    def create_trip_record(self, rider_id: str, driver_id: str, fare: float) -> str:
        ...
    
class SqlBookingRepository(BookingRepository):

    def __init__(self, session):
        self._session = session
    
    def debit_wallet(self, user_id: str, amount: float) -> None:
        from app.db.models import Wallet
        wallet = (
            self._session.query(Wallet)
                .filter(Wallet.user_id == user_id)
                .with_for_update() #row level blocking
                .first()
        )
        if wallet is None or wallet.balance < amount:
            raise InsufficientBalanceError(f"Insufficient balance for user {user_id}")
        wallet.balance -= amount

    def credit_wallet(self, user_id: str, amount: float) -> None:
        from app.db.models import Wallet
        wallet = (
            self._session.query(Wallet)
                .filter(Wallet.user_id == user_id)
                .with_for_update()
                .first()
        )
        if wallet is not None:
            wallet.balance += amount
        
    def reserve_driver(self, driver_id: str) -> None:
        from app.db.models import Driver, DriverStatus
        driver = (
            self._session.query(Driver)
                .filter(Driver.id == driver_id)
                .with_for_update()
                .first()
        )
        if driver is None or driver.status != DriverStatus.AVAILABLE:
            raise DriverUnavailableError(f"Driver {driver_id} is not available")
        driver.status = DriverStatus.BOOKED

    def release_driver(self, driver_id) -> None:
        from app.db.models import Driver, DriverStatus
        driver = (
            self._session.query(Driver)
                .filter(Driver.id == driver_id)
                .with_for_update()
                .first()
        )
        if driver is not None:
            driver.status = DriverStatus.AVAILABLE

    def create_trip_record(self, rider_id: str, driver_id: str, fare: float) -> str:
        from app.db.models import TripRecord
        trip = TripRecord(rider_id=rider_id, driver_id=driver_id, fare=fare, status="accepted")
        self._session.add(trip)
        self._session.flush()
        return trip.id