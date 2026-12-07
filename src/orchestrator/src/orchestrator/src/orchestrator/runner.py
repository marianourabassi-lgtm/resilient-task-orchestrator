from dataclasses import dataclass
from enum import Enum
import time
from typing import Callable, Optional, TypeVar

from .circuit_breaker import CircuitBreaker, CircuitOpenError

T = TypeVar("T")


class TaskStatus(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CIRCUIT_OPEN = "circuit_open"


@dataclass
class TaskOutcome:
    task_id: str
    status: TaskStatus
    attempts: int
    value: Optional[object] = None
    error: Optional[str] = None


class TaskRunner:
    """Executes tasks with bounded exponential backoff and circuit-breaker guardrails."""

    def __init__(
        self,
        max_retries: int = 3,
        base_delay_sec: float = 0.01,
        circuit_breaker: Optional[CircuitBreaker] = None,
    ) -> None:
        self.max_retries = max_retries
        self.base_delay_sec = base_delay_sec
        self.circuit_breaker = circuit_breaker or CircuitBreaker()

    def execute(self, task_id: str, fn: Callable[[], T]) -> TaskOutcome:
        attempts = 0
        last_error: Optional[str] = None

        while attempts <= self.max_retries:
            attempts += 1
            try:
                val = self.circuit_breaker.call(fn)
                return TaskOutcome(
                    task_id=task_id,
                    status=TaskStatus.SUCCEEDED,
                    attempts=attempts,
                    value=val,
                )
            except CircuitOpenError as exc:
                return TaskOutcome(
                    task_id=task_id,
                    status=TaskStatus.CIRCUIT_OPEN,
                    attempts=attempts,
                    error=str(exc),
                )
            except Exception as exc:
                last_error = str(exc)
                if attempts <= self.max_retries:
                    delay = self.base_delay_sec * (2 ** (attempts - 1))
                    time.sleep(min(delay, 0.25))

        return TaskOutcome(
            task_id=task_id,
            status=TaskStatus.FAILED,
            attempts=attempts,
            error=last_error,
        )
