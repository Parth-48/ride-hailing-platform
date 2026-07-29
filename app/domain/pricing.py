from abc import ABC, abstractmethod

class PricingStrategy(ABC):

    @abstractmethod
    def calculate_fare(self, distance_km: float, base_rate_per_km: float) -> float:
        ...
    #Ensures every subclass must have calculate_fare method


class NormalPricing(PricingStrategy):

    def calculate_fare(self, distance_km: float, base_rate_per_km: float) -> float:
        if distance_km < 0:
            raise ValueError("distance_km cannot be negative")
        return round(distance_km * base_rate_per_km, 2)

    
class SurgePricing(PricingStrategy):

    def __init__(self, multiplier: float):
        if multiplier <= 1.0:
            raise ValueError("Surge multiplier must be greater than 1.0")
        self.multiplier = multiplier

    def calculate_fare(self, distance_km: float, base_rate_per_km: float) -> float:
        if distance_km < 0:
            raise ValueError("distance_km cannot be negative")
        base_fare = distance_km * base_rate_per_km
        return round(base_fare * self.multiplier, 2)
    
class HolidayPricing(PricingStrategy):

    def __init__(self, flat_surcharge: float=5.0):
        if flat_surcharge < 0:
            raise ValueError("flat_surcharge cannot be negative")
        self.flat_surcharge = flat_surcharge

    def calculate_fare(self, distance_km: float, base_rate_per_km: float) -> float:
        if distance_km < 0:
            raise ValueError("distance_km cannot be negative")
        base_fare = distance_km * base_rate_per_km
        return round(base_fare + self.flat_surcharge, 2)


class FareCalculator:

    def __init__(self, strategy: PricingStrategy):
        self.strategy = strategy

    def get_fare(self, distance_km: float, base_rate_per_km: float) -> float:
        return self.strategy.calculate_fare(distance_km, base_rate_per_km)

    def set_strategy(self, strategy: PricingStrategy):
        self.strategy = strategy
