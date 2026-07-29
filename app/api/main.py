from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.api.schemas import (CreateTripRequest, AcceptTripRequest, CancelTripRequest, TripResponse, LocationPingRequest, BookingRequest, BookingResponse,)
from app.api.trip_repository import trip_repository
from app.api.connection_manager import connection_manager
from app.domain.trip import Trip, IllegalTripTransition
from app.domain.geo import Coordinate, haversine_distance_km
from app.domain.pricing import FareCalculator, NormalPricing
import redis
from app.ingestion.location_stream import RedisLocationStreamClient
from app.spatial.geo_index import RedisGeoIndexClient
from app.db.database import get_db_session
from app.db.booking_repository import SqlBookingRepository, InsufficientBalanceError, DriverUnavailableError
from app.db.booking_saga import BookingSaga, BookingFailedError
from app.pricing_engine.surge_calculator import SurgeCalculator
from app.resiliency.circuit_breaker import CircuitBreaker, CircuitOpenError

surge_calculator = SurgeCalculator()

db_circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout_seconds=30.0)

redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)
location_stream = RedisLocationStreamClient(redis_client)
geo_index = RedisGeoIndexClient(redis_client)

app = FastAPI(
    title="Ride-Hailing Platform API",
    description="Phase 2: Core trip management over HTTP",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def _build_trip_response(trip: Trip) -> TripResponse:

    return TripResponse(
        trip_id = trip.context.trip_id,
        rider_id = trip.context.rider_id, 
        driver_id = trip.context.driver_id,
        status = trip.status.value,
        requested_at = trip.context.requested_at, 
        accepted_at = trip.context.accepted_at, 
        started_at = trip.context.started_at, 
        completed_at = trip.context.completed_at, 
    )


@app.post("/trips", response_model=TripResponse, status_code=201)
def create_trip(request: CreateTripRequest):

    import uuid
    trip_id = str(uuid.uuid4())

    trip = Trip(trip_id=trip_id, rider_id=request.rider_id)

    trip.context.pickup = Coordinate(request.pickup_latitude, request.pickup_longitude)
    trip.context.dropoff = Coordinate(request.dropoff_latitude, request.dropoff_longitude)

    trip_repository.save(trip)

    surge_calculator.record_ride_request(request.pickup_latitude, request.pickup_longitude)

    return _build_trip_response(trip)


@app.get("/trips/{trip_id}", response_model=TripResponse)
def get_trip(trip_id: str):

    trip = trip_repository.get(trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail=f"Trip {trip_id} not found")
    return _build_trip_response(trip)


@app.post("/trips/{trip_id}/accept", response_model=TripResponse)
def accept_trip(trip_id: str, request: AcceptTripRequest):

    trip = trip_repository.get(trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail=f"Trip {trip_id} not found")
    
    try:
        trip.accept(driver_id=request.driver_id)
    except IllegalTripTransition as e:
        raise HTTPException(status_code=409, detail=str(e))

    trip_repository.save(trip)
    return _build_trip_response(trip)


@app.post("/trips/{trip_id}/start", response_model=TripResponse)
def start_trip(trip_id: str):
    
    trip = trip_repository.get(trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail=f"Trip {trip_id} not found")
    
    try:
        trip.start()
    except IllegalTripTransition as e:
        raise HTTPException(status_code=409, detail=str(e))

    trip_repository.save(trip)
    return _build_trip_response(trip)


@app.post("/trips/{trip_id}/complete", response_model=TripResponse)
def complete_trip(trip_id: str):

    trip = trip_repository.get(trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail=f"Trip {trip_id} not found")

    try:
        trip.complete()
    except IllegalTripTransition as e:
        raise HTTPException(status_code=409, detail=str(e))

    trip_repository.save(trip)

    response = _build_trip_response(trip)
    if hasattr(trip.context, "pickup") and hasattr(trip.context, "dropoff"):
        distance = haversine_distance_km(trip.context.pickup, trip.context.dropoff)
        fare = FareCalculator(NormalPricing()).get_fare(distance_km=distance, base_rate_per_km=2.0)
        response.distance_km = distance
        response.fare = fare

    return response


@app.post("/trips/{trip_id}/cancel", response_model=TripResponse)
def cancel_trip(trip_id: str, request: CancelTripRequest):

    trip = trip_repository.get(trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail=f"Trip {trip_id} not found")

    try:
        trip.cancel(reason=request.reason)
    except IllegalTripTransition as e:
        raise HTTPException(status_code=409, detail=str(e))

    trip_repository.save(trip)
    return _build_trip_response(trip)


@app.get("/trips", response_model=list[TripResponse])
def list_trips():

    return [_build_trip_response(t) for t in trip_repository.list_all()]


# INGESTION ENDPOINT

@app.post("/locations/ping", status_code=202)
def receive_location_ping(request: LocationPingRequest):

    message_id = location_stream.add_ping(
        driver_id = request.driver_id,
        latitude = request.latitude,
        longitude = request.longitude,
    )
    return {"accepted": True, "message_id": message_id}


@app.get("/drivers/nearby")
def find_nearby_drivers(latitude: float, longitude: float, radius_km: float=3.0, limit: int=10):

    return geo_index.find_nearby_drivers(
        latitude=latitude, longitude=longitude, radius_km=radius_km, limit=limit
    )

# TRANSACTIONAL BOOKING ENDPOINT

@app.post("/bookings", response_model=BookingResponse, status_code=201)
def create_booking(request: BookingRequest):

    def _run_booking():
        try:
            with get_db_session() as session:
                repository = SqlBookingRepository(session)
                saga = BookingSaga(repository)
                result = saga.book_ride(
                    rider_id=request.rider_id,
                    driver_id=request.driver_id,
                    fare=request.fare,
                )
                return ("success", result)
        except BookingFailedError as e:
            return ("buisness_failure", e.reason)

    try:
        outcome, payload = db_circuit_breaker.call(_run_booking)
    except CircuitOpenError:
        raise HTTPException(status_code=503, detail="Booking service temporarily unavailable - please retry shortly",)
    
    if outcome == "buisness_failure":
        raise HTTPException(status_code=409, detail=payload)
    
    result = payload
    return BookingResponse(
        trip_id=result.trip_id,
        rider_id=result.rider_id,
        driver_id=result.driver_id,
        fare=result.fare,
    )


# SURGE PRICING ENDPOINT

@app.get("/pricing/surge")
def get_surge_pricing(latitude: float, longitude: float):

    nearby_drivers = geo_index.find_nearby_drivers(latitude=latitude, longitude=longitude, radius_km=3.0, limit=1000)

    info = surge_calculator.calculate_pricing(latitude=latitude, longitude=longitude, available_driver_count=len(nearby_drivers))

    return {
        "grid": info.grid,
        "demand_count": info.demand_count,
        "supply_count": info.supply_count,
        "ratio": info.ratio,
        "surge_multiplier": info.multiplier,
    }


# WEBSOCKET ENDPOINTS - live, bidirectional connections

@app.websocket("/ws/trips/{trip_id}/watch")
async def watch_trip(websocket: WebSocket, trip_id: str):

    if not trip_repository.exists(trip_id):
        await websocket.close(code=1008, reason="Trip not found")
        return

    await connection_manager.connect(trip_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        connection_manager.disconnect(trip_id, websocket)


@app.websocket("/ws/trips/{trip_id}/driver-location")
async def send_driver_location(websocket: WebSocket, trip_id: str):

    if not trip_repository.exists(trip_id):
        await websocket.close(code=1008, reason="Trip not found")
        return

    await websocket.accept()
    try:
        while True:
            location_data = await websocket.receive_json()

            if "latitude" not in location_data or "longitude" not in location_data:
                await websocket.send_json({"error": "latitude and longitude required"})
                continue

            await connection_manager.broadcast_to_trip(
                trip_id,
                {
                    "type": "location_update",
                    "trip_id": trip_id,
                    "latitude": location_data["latitude"],
                    "longitude": location_data["longitude"],
                },
                )
    except WebSocketDisconnect:
        pass