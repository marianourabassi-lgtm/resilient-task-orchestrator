import pytest
from orchestrator import TaskRunner, TaskStatus, CircuitBreaker


def test_retries_transient_failure_and_succeeds():
    state = {"calls": 0}

    def flaky_job() -> str:
        state["calls"] += 1
        if state["calls"] < 3:
            raise TimeoutError("transient timeout")
        return "ok"

    runner = TaskRunner(max_retries=3, base_delay_sec=0.001)
    outcome = runner.execute("job-1", flaky_job)

    assert outcome.status == TaskStatus.SUCCEEDED
    assert outcome.attempts == 3
    assert outcome.value == "ok"


def test_circuit_opens_after_repeated_failures():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout_sec=60.0)
    runner = TaskRunner(max_retries=0, circuit_breaker=cb)

    def always_fails() -> None:
        raise RuntimeError("downstream down")

    o1 = runner.execute("job-2", always_fails)
    o2 = runner.execute("job-3", always_fails)
    o3 = runner.execute("job-4", always_fails)

    assert o1.status == TaskStatus.FAILED
    assert o2.status == TaskStatus.FAILED
    assert o3.status == TaskStatus.CIRCUIT_OPEN
