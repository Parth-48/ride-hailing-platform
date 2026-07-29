import time
import pytest 
from app.resiliency.circuit_breaker import CircuitBreaker, CircuitState, CircuitOpenError

def _always_fails():
    raise ConnectionError("simulated dependency failure")

def _always_succeeds():
    return "ok"

def test_starts_closed_and_calls_pass_through():
    breaker = CircuitBreaker(failure_threshold=3)
    assert breaker.state == CircuitState.CLOSED
    result = breaker.call(_always_succeeds)
    assert result == "ok"
    assert breaker.state == CircuitState.CLOSED

def test_trips_open_after_threshold_consecutive_failures():
    breaker = CircuitBreaker(failure_threshold=3, recovery_timeout_seconds=60)

    for i in range(3):
        with pytest.raises(ConnectionError):
            breaker.call(_always_fails)
    
    assert breaker.state == CircuitState.OPEN

def test_open_circuit_rejects_calls_immediately_without_attempting_them():
    breaker = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=60)

    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)
    assert breaker.state == CircuitState.OPEN

    def should_never_run():
        raise RuntimeError("this should never execute")
    
    with pytest.raises(CircuitOpenError):
        breaker.call(should_never_run)

def test_moves_to_half_open_after_recovery_timeout_elapses():
    breaker = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=0.3)
    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)
    assert breaker.state == CircuitState.OPEN
    time.sleep(0.4)
    assert breaker.state == CircuitState.HALF_OPEN

def test_half_open_closes_again_after_successful_test_call():
    breaker = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=0.3)
    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)
    time.sleep(0.4)
    assert breaker.state == CircuitState.HALF_OPEN

    #dependency recovered
    result = breaker.call(_always_succeeds)
    assert result == "ok"
    assert breaker.state == CircuitState.CLOSED

def test_half_open_reopens_if_test_call_still_fails():
    breaker = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=0.3)
    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)
    time.sleep(0.4)
    assert breaker.state == CircuitState.HALF_OPEN

    #dependency still broken
    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)
    assert breaker.state == CircuitState.OPEN

def test_failures_below_threshold_stay_closed():
    breaker = CircuitBreaker(failure_threshold=5)

    for i in range(4):
        with pytest.raises(ConnectionError):
            breaker.call(_always_fails)
    
    assert breaker.state == CircuitState.CLOSED

def test_a_success_resets_the_failure_count():
    breaker = CircuitBreaker(failure_threshold=3)
    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)
    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)

    breaker.call(_always_succeeds)

    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)
    with pytest.raises(ConnectionError):
        breaker.call(_always_fails)

    assert breaker.state == CircuitState.CLOSED

def test_buisness_failure_caught_internally_does_not_trip_breaker():

    breaker = CircuitBreaker(failure_threshold=2)

    def reaches_db_but_returns_buisness_failure():
        try:
            raise ValueError("insufficient funds")
        except ValueError as e:
            return ("buisness_failure", str(e))
        
    for _ in range(5):
        outcome, reason = breaker.call(reaches_db_but_returns_buisness_failure)
        assert outcome == "buisness_failure"

    assert breaker.state == CircuitState.CLOSED