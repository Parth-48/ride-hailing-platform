import time
import random
import pytest
from app.spatial.fake_geo_index import FakeGeoIndexClient

def test_finds_driver_within_radius():
    index = FakeGeoIndexClient()
    index.update_driver_location("driver_1", latitude=19.0760, longitude=72.8777)

    results = index.find_nearby_drivers(latitude=19.0760, longitude=72.8777, radius_km=5)
    assert len(results) == 1
    assert results[0]["driver_id"] == "driver_1"
    assert results[0]["distance_km"] == 0.0

def test_excludes_driver_outside_radius():
    index = FakeGeoIndexClient()
    index.update_driver_location("driver_far", latitude=28.704, longitude=77.1025)

    results = index.find_nearby_drivers(latitude=19.0760, longitude=72.8777, radius_km=10)

    assert len(results) == 0

def test_results_sorted_by_distance_closest_first():
    index = FakeGeoIndexClient()
    center_lat, center_lon = 19.0760, 72.8777

    index.update_driver_location("far", latitude=19.20, longitude=72.90)
    index.update_driver_location("near", latitude=19.08, longitude=72.88)
    index.update_driver_location("medium", latitude=19.12, longitude=72.89)

    results = index.find_nearby_drivers(center_lat, center_lon, radius_km=50)

    driver_order = [r["driver_id"] for r in results]
    assert driver_order == ["near", "medium", "far"]

def test_respects_limit():
    index = FakeGeoIndexClient()
    for i in range(20):
        index.update_driver_location(f"driver_{i}", latitude=19.0760 + i * 0.001, longitude=72.8777)
 
    results = index.find_nearby_drivers(19.0760, 72.8777, radius_km=50, limit=5)
    assert len(results) == 5

def test_removed_driver_no_longer_appears():
    index = FakeGeoIndexClient()
    index.update_driver_location("driver_1", latitude=19.0760, longitude=72.8777)
    index.remove_driver("driver_1")
 
    results = index.find_nearby_drivers(19.0760, 72.8777, radius_km=5)
    assert len(results) == 0

def test_updating_location_moves_the_driver():
    index = FakeGeoIndexClient()
    index.update_driver_location("driver_1", latitude=19.0760, longitude=72.8777)  
    index.update_driver_location("driver_1", latitude=28.7041, longitude=77.1025)  
 
    results = index.find_nearby_drivers(19.0760, 72.8777, radius_km=5)
    assert len(results) == 0


# BENCHMARK : O(N) naive linear scan

def test_benchmark_naive_scan_scales_linearly_with_driver_count():

    random.seed(42)

    def build_index(n_drivers: int) -> FakeGeoIndexClient:
        index = FakeGeoIndexClient()
        for i in range(n_drivers):
            lat = 19.0 + random.uniform(-0.5, 0.5)
            lon = 72.8 + random.uniform(-0.5, 0.5)
            index.update_driver_location(f"driver_{i}", lat, lon)
        return index
    
    print("\n --- Naive O(N) linear scan benchmark ---")
    for n in [1_000, 10_000, 50_000]:
        index = build_index(n)
        start = time.perf_counter()
        for _ in range(20):
            index.find_nearby_drivers(19.0, 72.8, radius_km=3)
        elapsed = time.perf_counter() - start
        print(f"{n:>7} drivers | 20 searches | {elapsed*1000:.1f} ms total "
              f"| {elapsed*1000/20:.2f} ms/search")
