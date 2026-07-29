import pytest
from app.domain.geo import Coordinate, haversine_distance_km, estimate_eta_minutes

def test_valid_coordinate_is_accepted():
    c = Coordinate(latitude=19.0760, longitude=72.8777)
    assert c.latitude == 19.0760
    assert c.longitude == 72.8777

def test_coordinate_rejects_invalid_latitude_longitude():
    with pytest.raises(ValueError):
        Coordinate(latitude=95.0, longitude=72.0)
    with pytest.raises(ValueError):
        Coordinate(latitude=19.0, longitude=200.0)

def test_coordinate_is_immutable():
    c = Coordinate(latitude=19.0760, longitude=72.8777)
    with pytest.raises(Exception):
        c.latitude = 20.0

def test_distance_between_identical_points_is_zero():
    point = Coordinate(latitude=19.0760, longitude=72.8777)
    assert haversine_distance_km(point,point) == 0.0

def test_distance_mumbai_to_delhi():
    mumbai = Coordinate(latitude=19.0760, longitude=72.8777)
    delhi = Coordinate(latitude=28.7041, longitude=77.1025)
    distance = haversine_distance_km(mumbai, delhi)
    assert 1100 <= distance <= 1200

def test_distance_is_symmetric():
    a = Coordinate(latitude=19.0760, longitude=72.8777)
    b = Coordinate(latitude=28.7041, longitude=77.1025)
    assert haversine_distance_km(a, b) == haversine_distance_km(b, a)

def test_small_distance_is_calculated_correctly():
    point_a = Coordinate(latitude=19.0760, longitude=72.8777)
    point_b = Coordinate(latitude=19.0850, longitude=72.8777)
    distance = haversine_distance_km(point_a, point_b)
    assert 0.9 <= distance <= 1.1

def test_eta_basic_calc():
    eta = estimate_eta_minutes(distance_km=30, avg_speed_kmh=30)
    assert eta == 60.0

def test_eta_uses_default_speed():
    eta = estimate_eta_minutes(distance_km=15)
    assert eta == 30.0

def test_eta_rejects_zero_or_negative_speed():
    with pytest.raises(ValueError):
        estimate_eta_minutes(distance_km=10, avg_speed_kmh=0)
    with pytest.raises(ValueError):
        estimate_eta_minutes(distance_km=10, avg_speed_kmh=-5)