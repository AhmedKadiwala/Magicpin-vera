import time

class DeadlineManager:
    def __init__(self, timeout_seconds: float):
        self.start_time = time.monotonic()
        self.timeout_seconds = timeout_seconds

    @property
    def elapsed_seconds(self) -> float:
        return time.monotonic() - self.start_time

    @property
    def remaining_seconds(self) -> float:
        return max(0.0, self.timeout_seconds - self.elapsed_seconds)

    def has_budget_for(self, estimated_seconds: float) -> bool:
        return self.remaining_seconds >= estimated_seconds
