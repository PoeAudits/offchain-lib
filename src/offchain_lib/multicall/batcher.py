"""Call batching logic for multicall operations."""

from dataclasses import dataclass
from typing import Iterator

from offchain_lib.core.types import PendingCall

__all__ = ["CallBatcher", "CallBatch"]


@dataclass
class CallBatch:
    """A batch of calls ready for multicall execution."""

    calls: list[PendingCall]
    indices: list[int]  # Original indices for result mapping


class CallBatcher:
    """Groups and batches calls for efficient multicall execution."""

    def __init__(self, batch_size: int = 100) -> None:
        self._batch_size = batch_size

    def batch_calls(self, calls: list[PendingCall]) -> Iterator[CallBatch]:
        """Split calls into batches of configured size."""
        for i in range(0, len(calls), self._batch_size):
            batch_calls = calls[i : i + self._batch_size]
            indices = list(range(i, i + len(batch_calls)))
            yield CallBatch(calls=batch_calls, indices=indices)

    def batch_by_target(
        self, calls: list[PendingCall]
    ) -> dict[str, list[tuple[int, PendingCall]]]:
        """Group calls by target address for potential optimization."""
        by_target: dict[str, list[tuple[int, PendingCall]]] = {}
        for i, call in enumerate(calls):
            target = call.target.lower()
            if target not in by_target:
                by_target[target] = []
            by_target[target].append((i, call))
        return by_target
