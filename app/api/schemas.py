from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class CreateTripRequest(BaseModel):
    rider_id: str = Field(..., min_length=1, description="ID of the rider requesting the trip")
    pickup_latitude: float = Field(..., ge=-90, le=90)
    pickup_longitude: float = Field(..., ge=-180, le=180)
    dropoff_latitude: float = Field(..., ge=-90, le=90)
    dropoff_longitude: float = Field(..., ge=-180, le=180)

class AcceptTripRequest(BaseModel):
    driver_id: str = Field(..., min_length=1)

class CancelTripRequest(BaseModel):
    reason: str = Field(..., min_length=1)

class LocationPingRequest(BaseModel):
    driver_id: str = Field(..., min_length=1)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)

class TripResponse(BaseModel):
    trip_id: str
    rider_id: str
    driver_id: Optional[str] = None
    status: str
    requested_at: datetime
    accepted_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    distance_km: Optional[float] = None
    fare: Optional[float] = None

class BookingRequest(BaseModel):
    rider_id: str = Field(..., min_length=1)
    driver_id: str = Field(..., min_length=1)
    fare: float = Field(..., gt=0)

class BookingResponse(BaseModel):
    trip_id: str
    rider_id: str
    driver_id: str
    fare: float

class Config:
    from_attributes = True