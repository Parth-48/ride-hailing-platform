from __future__ import annotations
from abc import ABC 
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum 
from typing import Optional

class TripStatus(str, Enum):

    REQUESTED = "requested"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class IllegalTripTransition(Exception):
    pass

@dataclass
class TripContext:

    trip_id: str
    rider_id: str
    driver_id: Optional[str] = None
    requested_at: datetime = field(default_factory=datetime.utcnow)
    accepted_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str]  = None

class TripState(ABC):

    status: TripStatus

    def accept(self, trip: "Trip", driver_id: str) -> None:
        self._reject("accept")

    def start(self, trip: "Trip") -> None:
        self._reject("start")

    def complete(self, trip: "Trip") -> None:
        self._reject("complete")
    
    def cancel(self, trip: "Trip", reason: str) -> None:
        self._reject("cancel")
    
    def _reject(self, action: str) -> None:
        raise IllegalTripTransition(f"Cannot '{action}' a trip that is in state '{self.status.value}'")


class RequestedState(TripState):

    status = TripStatus.REQUESTED

    def accept(self, trip: "Trip", driver_id: str) -> None:
        trip.context.driver_id = driver_id
        trip.context.accepted_at = datetime.utcnow()
        trip._set_state(AcceptedState())

    def cancel(self, trip: "Trip", reason: str) -> None:
        trip.context.cancelled_at = datetime.utcnow()
        trip.context.cancellation_reason = reason
        trip._set_state(CancelledState())


class AcceptedState(TripState):

    status = TripStatus.ACCEPTED

    def start(self, trip: "Trip") -> None:
        trip.context.started_at = datetime.utcnow()
        trip._set_state(InProgressState())
    
    def cancel(self, trip: "Trip", reason: str) -> None:
        trip.context.cancelled_at = datetime.utcnow()
        trip.context.cancellation_reason = reason
        trip._set_state(CancelledState())


class InProgressState(TripState):

    status = TripStatus.IN_PROGRESS

    def complete(self, trip: "Trip") -> None:
        trip.context.completed_at = datetime.utcnow()
        trip._set_state(CompletedState())


class CompletedState(TripState):

    status = TripStatus.COMPLETED


class CancelledState(TripState):

    status = TripStatus.CANCELLED


class Trip:

    def __init__(self, trip_id: str, rider_id: str):
        self.context = TripContext(trip_id=trip_id, rider_id=rider_id)
        self._state: TripState = RequestedState()

    #Public actions
    def accept(self, driver_id: str) -> None:
        self._state.accept(self, driver_id)

    def start(self) -> None:
        self._state.start(self)

    def complete(self) -> None:
        self._state.complete(self)

    def cancel(self, reason: str) -> None:
        self._state.cancel(self, reason)

    
    def _set_state(self, new_state: TripState) -> None:
        self._state = new_state

    @property
    def status(self) -> TripStatus:
        return self._state.status

    def __repr__(self) -> str:
        return f"Trip(id={self.context.trip_id}, status={self.status.value})"

