# resilient-task-orchestrator

A fault-tolerant task execution library implementing bounded exponential backoff retries and a three-state Circuit Breaker (`CLOSED`, `OPEN`, `HALF_OPEN`) to prevent cascading failures in distributed backend workflows.

## Architecture

- **`src/orchestrator/circuit_breaker.py`**: Manages failure thresholds, fast-fail rejection when `OPEN`, and probe recovery in `HALF_OPEN`.
- **`src/orchestrator/runner.py`**: Coordinates retry attempts, backoff delays, and structured `TaskOutcome` reporting.
- **`tests/test_orchestrator.py`**: Verifies transient failure recovery and circuit-breaker state transitions.

## Quick Example

```python
from orchestrator import TaskRunner

runner = TaskRunner(max_retries=3, base_delay_sec=0.01)
outcome = runner.execute("sync-ledger", lambda: "completed")
print(outcome.status, outcome.attempts)
