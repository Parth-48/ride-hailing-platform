import time 
import pytest
from app.pricing_engine.surge_calculator import SurgeCalculator, grid_key
from app.domain.pricing import NormalPricing, SurgePricing

def test_grid_key_buckets_nearby_coordinates_together():
    key1 = grid_key(19.0761, 72.8778)
    key2 = grid_key(19.0759, 72.8776)
    assert key1==key2

def test_grid_key_separates_distant_coordinates():
    key1 = grid_key(19.0760, 72.8777)
    key2 = grid_key(28.70451, 77.1025)
    assert key1!=key2

def test_recording_requests_increases_demand_count():
    calc = SurgeCalculator()
    lat, lon = 19.0760, 72.8777

    assert calc.get_demand_count(lat, lon) == 0
    calc.record_ride_request(lat, lon)
    calc.record_ride_request(lat, lon)
    assert calc.get_demand_count(lat, lon) == 2

def test_demand_in_different_grids_tracked_separately():
    calc = SurgeCalculator()
    calc.record_ride_request(19.0760, 72.8777)
    calc.record_ride_request(19.0760, 72.8777)
    calc.record_ride_request(28.7041, 77.1025)

    assert calc.get_demand_count(19.0760, 72.8777) == 2
    assert calc.get_demand_count(28.7041, 77.1025) == 1

def test_low_demand_high_supply_gives_normal_pricing():
    calc = SurgeCalculator()
    lat, lon = 19.0760, 72.8777
    calc.record_ride_request(lat, lon)

    info = calc.calculate_pricing(lat, lon, available_driver_count=10)
    assert info.multiplier == 1.0

def test_moderate_surge_tier():
    calc = SurgeCalculator()
    lat, lon = 19.0760, 72.8777
    for _ in range(6):
        calc.record_ride_request(lat, lon)
    
    info = calc.calculate_pricing(lat, lon, available_driver_count=3)
    assert info.multiplier == 1.2

def test_high_surge_tier():
    calc = SurgeCalculator()
    lat, lon = 19.0760, 72.8777
    for _ in range(12):
        calc.record_ride_request(lat, lon)
    
    info = calc.calculate_pricing(lat, lon, available_driver_count=2)
    assert info.multiplier == 2.0

def test_zero_supply_with_demand_gives_max_surge():
    calc = SurgeCalculator()
    lat, lon = 19.0760, 72.8777
    calc.record_ride_request(lat, lon)
    
    info = calc.calculate_pricing(lat, lon, available_driver_count=0)
    assert info.multiplier == 2.0

def test_zero_supply_zero_demand_gives_normal_pricing():
    calc = SurgeCalculator()
    info = calc.calculate_pricing(19.0760, 72.8777, available_driver_count=0)
    assert info.multiplier == 1.0

def test_get_pricing_strategy_returns_normal_pricing_object():
    calc = SurgeCalculator()
    strategy = calc.get_pricing_strategy(19.0760, 72.8777, available_driver_count=10)
    assert isinstance(strategy, NormalPricing)

def test_get_pricing_strategy_surge_pricing_object():
    calc = SurgeCalculator()
    lat, lon = 19.0760, 72.8777
    for _ in range(12):
        calc.record_ride_request(lat,lon)

    strategy = calc.get_pricing_strategy(lat, lon, available_driver_count=2)
    assert isinstance(strategy, SurgePricing)
    assert strategy.multiplier == 2.0

    from app.domain.pricing import FareCalculator
    fare = FareCalculator(strategy).get_fare(distance_km=10, base_rate_per_km=10.0)
    assert fare == 200.0

def test_old_events_are_pruned_from_the_window():
    calc = SurgeCalculator(window_seconds=0.3)
    lat, lon = 19.0760, 72.8777

    calc.record_ride_request(lat, lon)
    calc.record_ride_request(lat, lon)
    assert calc.get_demand_count(lat, lon) == 2

    time.sleep(0.4)

    calc.record_ride_request(lat, lon)
    assert calc.get_demand_count(lat, lon) == 1

def test_mixed_age_events_only_prune_the_old_ones():
    calc = SurgeCalculator(window_seconds=0.3)
    lat, lon = 19.0760, 72.8777
 
    calc.record_ride_request(lat, lon) 
    time.sleep(0.4)
    calc.record_ride_request(lat, lon)  
    calc.record_ride_request(lat, lon) 

    assert calc.get_demand_count(lat, lon) == 2

