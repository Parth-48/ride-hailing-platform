import time 
import enum 
from dataclasses import dataclass, field 
from typing import Callable, TypeVar, Any 

T = TypeVar("T")

class CircuitState(str, enum.Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

class CircuitOpenError(Exception):
    pass 

@dataclass
class CircuitBreaker:
    failure_threshold: int = 5
    recovery_timeout_seconds: float = 30.0
    _state: CircuitState = field(default=CircuitState.CLOSED, init=False)
    _consecutive_failures: int = field(default=0, init=False)
    _opened_at: float = field(default=0.0, init=False)

    @property
    def state(self) -> CircuitState:
        if self._state == CircuitState.OPEN:
            if time.time() - self._opened_at >= self.recovery_timeout_seconds:
                self._state = CircuitState.HALF_OPEN
        return self._state
    
    def call(self, func: Callable[..., T], *args, **kwargs) -> T:

        current_state = self.state

        if current_state == CircuitState.OPEN:
            raise CircuitOpenError(
                f"Circuit is OPEN - rejecting call without attempting it"
                f"(will retry in {self._seconds_until_retry():.1f}s)"
            )
        
        try:
            result = func(*args, **kwargs)
        except Exception:
            self._record_failure()
            raise
        else:
            self._record_success()
            return result
        
    def _record_failure(self) -> None:
        self._consecutive_failures +=1

        if self._state == CircuitState.HALF_OPEN:
            self._trip_open()
        elif self._consecutive_failures >= self.failure_threshold:
            self._trip_open()

    def _record_success(self) -> None:
        self._consecutive_failures = 0
        self._state = CircuitState.CLOSED 

    def _trip_open(self) -> None:
        self._state = CircuitState.OPEN 
        self._opened_at = time.time()

    def _seconds_until_retry(self) -> float:
        elapsed = time.time() - self._opened_at
        return max(0.0, self.recovery_timeout_seconds - elapsed)




