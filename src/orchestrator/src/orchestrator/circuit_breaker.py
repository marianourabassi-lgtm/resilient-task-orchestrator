from enum import Enum
import time
from typing import Callable, TypeVar

T = TypeVar("T")


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(RuntimeError):
    """Raised when calls are rejected while the circuit is open."""


class CircuitBreaker:
    """Protects downstream dependencies from cascading failures."""

    def __init__(self, failure_threshold: int = 3, recovery_timeout_sec: float = 5.0) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout_sec = recovery_timeout_sec
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self._opened_at: float = 0.0

    def _allow_request(self) -> bool:
        if self.state == CircuitState.CLOSED:
            return True
        if self.state == CircuitState.OPEN:
            if (time.monotonic() - self._opened_at) >= self.recovery_timeout_sec:
                self.state = CircuitState.HALF_OPEN
                return True
            return False
        return True

    def call(self, fn: Callable[[], T]) -> T:
        if not self._allow_request():
            raise CircuitOpenError("Circuit breaker is OPEN; failing fast.")

        try:
            result = fn()
        except Exception:
            self.failure_count += 1
            if self.state == CircuitState.HALF_OPEN or self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN
                self._opened_at = time.monotonic()
            raise

        self.failure_count = 0
        self.state = CircuitState.CLOSED
        return result
