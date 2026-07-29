import random
from locust import HttpUser, task, between

class RideHailingUser(HttpUser):

    wait_time = between(0.5, 2.0)

    def on_start(self):
        self.rider_id = f"load_test_rider_{random.randint(1,100000)}"

    @task(5)
    def ping_driver_locations(self):

        self.client.post(
            "/locations/ping",
            json={
                "driver_id": f"load_test_driver_{random.randint(1, 500)}",
                "latitude": 19.0 + random.uniform(-0.1, 0.1),
                "longitude": 72.8 + random.uniform(-0.1, 0.1),
            },
            name="/locations/ping"
        )

    @task(3)
    def search_nearby_drivers(self):
        
        self.client.get(
            "/drivers/nearby",
            params={
                "latitude": 19.0 + random.uniform(-0.1, 0.1),
                "longitude": 72.8 + random.uniform(-0.1, 0.1),
                "radius_km": 3.0,
            },
            name="/drivers/nearby",
        )

    @task(2)
    def create_trip(self):

        self.client.post(
            "/trips",
            json={
                "rider_id": self.rider_id,
                "pickup_latitude": 19.0 + random.uniform(-0.1, 0.1),
                "pickup_longitude": 72.8 + random.uniform(-0.1, 0.1),
                "dropoff_latitude": 19.1 + random.uniform(-0.1, 0.1),
                "dropoff_longitude": 72.9 + random.uniform(-0.1, 0.1),
            },
            name="/trips [create]",
        )

    @task(1)
    def check_surge_pricing(self):

        self.client.get(
            "/pricing/surge",
            params={
                "latitude": 19.0 + random.uniform(-0.1, 0.1),
                "longitude": 72.8 + random.uniform(-0.1, 0.1),
            },
            name="/pricing/surge",
        )

