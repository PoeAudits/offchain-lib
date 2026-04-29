"""Retry logic with exponential backoff for failed calls."""

import time
from dataclasses import dataclass
from typing import Callable, TypeVar

from offchain_lib.logging import get_logger

__all__ = ["RetryStrategy", "with_retry"]

T = TypeVar("T")


@dataclass
class RetryStrategy:
    """Configuration for retry behavior."""

    max_retries: int = 3
    delay_base: float = 1.0
    delay_max: float = 30.0
    exponential: bool = True
    jitter: bool = True

    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number (0-indexed)."""
        if self.exponential:
            delay = self.delay_base * (2**attempt)
        else:
            delay = self.delay_base

        delay = min(delay, self.delay_max)

        if self.jitter:
            # Add up to 25% jitter
            import random

            delay = delay * (1 + random.random() * 0.25)

        return delay


class RetryError(Exception):
    """Raised when all retries are exhausted."""

    def __init__(
        self, message: str, attempts: int, last_error: Exception | None = None
    ) -> None:
        super().__init__(message)
        self.attempts = attempts
        self.last_error = last_error


def with_retry(
    fn: Callable[[], T],
    strategy: RetryStrategy | None = None,
    on_retry: Callable[[int, Exception], None] | None = None,
) -> T:
    """Execute a function with retry logic."""
    logger = get_logger()
    strategy = strategy or RetryStrategy()
    last_error: Exception | None = None
    retried = False

    for attempt in range(strategy.max_retries + 1):
        try:
            result = fn()
            # Log success only if we had to retry
            if retried:
                logger.info(
                    "Operation succeeded on attempt %d/%d",
                    attempt + 1,
                    strategy.max_retries + 1,
                )
            return result
        except Exception as e:
            last_error = e
            if attempt >= strategy.max_retries:
                break

            retried = True
            if on_retry:
                on_retry(attempt, e)

            delay = strategy.get_delay(attempt)
            error_type = type(e).__name__
            error_msg = str(e)
            logger.warning(
                "Attempt %d/%d failed: %s: %s - retrying in %.2fs",
                attempt + 1,
                strategy.max_retries + 1,
                error_type,
                error_msg,
                delay,
            )
            time.sleep(delay)

    logger.error("Failed after %d attempts: %s", strategy.max_retries + 1, last_error)
    raise RetryError(
        f"Failed after {strategy.max_retries + 1} attempts",
        attempts=strategy.max_retries + 1,
        last_error=last_error,
    )
