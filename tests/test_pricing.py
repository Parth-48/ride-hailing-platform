import pytest
from app.domain.pricing import (FareCalculator, NormalPricing, SurgePricing, HolidayPricing, PricingStrategy)

#Normal Pricing

def test_normal_pricing_basic_calculation():
    calc = FareCalculator(NormalPricing())
    fare = calc.get_fare(distance_km=10, base_rate_per_km=10.0)
    assert fare == 100.00

def test_normal_pricing_zero_distance_is_zero_fare():
    calc = FareCalculator(NormalPricing())
    fare = calc.get_fare(distance_km=0, base_rate_per_km=10.0)
    assert fare == 0.00

def test_normal_pricing_rejects_negative_distance():
    calc = FareCalculator(NormalPricing())
    with pytest.raises(ValueError):
        calc.get_fare(distance_km=-5, base_rate_per_km=10.0)

# Surge Pricing

def test_surge_pricing_applies_multiplier():
    calc = FareCalculator(SurgePricing(multiplier=2.0))
    fare = calc.get_fare(distance_km=10, base_rate_per_km=10.0)
    assert fare == 200.0

def test_surge_pricing_rejects_multiplier_of_one_or_less():
    with pytest.raises(ValueError):
        SurgePricing(multiplier=1.0)
    with pytest.raises(ValueError):
        SurgePricing(multiplier=0.5)

def test_surge_pricing_with_fractional_multiplier():
    calc = FareCalculator(SurgePricing(multiplier=1.5))
    fare = calc.get_fare(distance_km=10, base_rate_per_km=10.0)
    assert fare == 150.0

#Holiday Pricing

def test_holiday_pricing_adds_flat_surcharge():
    calc = FareCalculator(HolidayPricing(flat_surcharge=8.0))
    fare = calc.get_fare(distance_km=10, base_rate_per_km=10.0)
    assert fare == 108.0

def test_holiday_pricing_uses_default_surcharge_if_not_given():
    calc = FareCalculator(HolidayPricing())
    fare = calc.get_fare(distance_km=10, base_rate_per_km=10.0)
    assert fare == 105.0

def test_holiday_pricing_rejects_negative_surcharge():
    with pytest.raises(ValueError):
        HolidayPricing(flat_surcharge=-1.0)

# Runtime Startegy swapping

def test_calulator_can_swap_strategy_at_runtime():
    calc = FareCalculator(NormalPricing())
    normal_fare = calc.get_fare(distance_km=10, base_rate_per_km=10.0)

    calc.strategy = SurgePricing(multiplier=2.0)
    surge_fare = calc.get_fare(distance_km=10, base_rate_per_km=10.0)
    
    assert surge_fare == normal_fare * 2.0

def test_set_strategy_helper_method():
    calc = FareCalculator(NormalPricing())
    calc.set_strategy(HolidayPricing(flat_surcharge=10.0))
    fare = calc.get_fare(distance_km=5, base_rate_per_km=10.0)
    assert fare == 60

# Interface enforcement

def test_cannot_instantiate_pricing_strategy_directly():
    with pytest.raises(TypeError):
        PricingStrategy()