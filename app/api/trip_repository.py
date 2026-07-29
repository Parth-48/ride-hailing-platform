from typing import Dict, Optional
from app.domain.trip import Trip 

class TripRepository:

    def __init__(self):
        self._trips: Dict[str, Trip] = {}

    def save(self, trip: Trip) -> None:
        self._trips[trip.context.trip_id] = trip

    def get(self, trip_id: str) -> Optional[Trip]:
        return self._trips.get(trip_id)

    def list_all(self) -> list[Trip]:
        return list(self._trips.values())

    def exists(self, trip_id: str) -> bool:
        return trip_id in self._trips


trip_repository = TripRepository()
