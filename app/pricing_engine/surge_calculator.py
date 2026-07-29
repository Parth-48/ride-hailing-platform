import time 
from collections import defaultdict, deque
from dataclasses import dataclass
from app.domain.pricing import NormalPricing, SurgePricing, PricingStrategy

GRID_PRECISION = 2      # 0.01 degrees is roughly 1km

WINDOW_SECONDS = 300    # 5 minutes

SURGE_TIERS = [
    (6.0, 2.0),
    (3.0, 1.5),
    (1.5, 1.2),
]

def grid_key(latitude: float, longitude: float) -> str:
    return f"{round(latitude, GRID_PRECISION)},{round(longitude, GRID_PRECISION)}"

@dataclass
class GridPricingInfo:
    grid: str
    demand_count: int
    supply_count: int
    ratio: float
    multiplier: float

class SurgeCalculator:

    def __init__(self, window_seconds: int = WINDOW_SECONDS):
        self._window_seconds = window_seconds
        self._demand_events: dict[str, deque] = defaultdict(deque)

    def record_ride_request(self, latitude: float, longitude: float) -> None:
        grid = grid_key(latitude, longitude)
        self._demand_events[grid].append(time.time())
    
    def _prune_old_events(self, grid: str) -> None:
        cutoff = time.time() - self._window_seconds
        events = self._demand_events[grid]
        while events and events[0] < cutoff:
            events.popleft()
        
    def get_demand_count(self, latitude: float, longitude: float) -> int:
        grid = grid_key(latitude, longitude)
        self._prune_old_events(grid)
        return len(self._demand_events[grid])

    def calculate_pricing(self, latitude: float, longitude: float, available_driver_count: int) -> GridPricingInfo:

        grid = grid_key(latitude, longitude)
        demand = self.get_demand_count(latitude, longitude)

        if available_driver_count == 0:
            ratio = float("inf") if demand>0 else 0.0
        else:
            ratio = demand / available_driver_count
        
        multiplier = 1.0
        for threshold, tier_multiplier in SURGE_TIERS:
            if ratio >= threshold:
                multiplier = tier_multiplier
                break

        return GridPricingInfo(
                grid=grid, demand_count=demand, supply_count=available_driver_count,
                ratio=ratio if ratio!=float("inf") else -1.0,
                multiplier=multiplier,
                )

    def get_pricing_strategy(self, latitude: float, longitude: float, available_driver_count: int) -> PricingStrategy:

        info = self.calculate_pricing(latitude, longitude, available_driver_count)

        if info.multiplier == 1.0:
            return NormalPricing()
        return SurgePricing(multiplier=info.multiplier)
