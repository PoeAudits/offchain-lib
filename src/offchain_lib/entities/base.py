"""Base entity classes for the entity system."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Generic, TypeVar

if TYPE_CHECKING:
    from ..core.types import PendingCall

__all__ = [
    "BaseEntity",
    "FieldResult",
    "NotQueried",
    "NOT_QUERIED",
    "make_field_result",
]


class NotQueried:
    """Sentinel value for fields that were not queried."""

    _instance: NotQueried | None = None

    def __new__(cls) -> NotQueried:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return "NotQueried"

    def __bool__(self) -> bool:
        return False


NOT_QUERIED = NotQueried()

T = TypeVar("T")


@dataclass
class FieldResult(Generic[T]):
    """Result wrapper for a single field query."""

    value: T | NotQueried = NOT_QUERIED  # type: ignore[assignment]
    success: bool = False
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.success and not isinstance(self.value, NotQueried)


def make_field_result() -> FieldResult[Any]:
    """Factory function for creating default FieldResult instances."""
    return FieldResult()


@dataclass
class BaseEntity:
    """Base class for all entity types."""

    address: str
    chain_id: int = 1
    _batch: Any = field(default=None, repr=False)  # Will be BatchContext
    _auto_batch: Any = field(
        default=None, repr=False
    )  # Auto-batch context for direct queries
    _batch_executed: bool = field(
        default=False, repr=False
    )  # Track if batch was executed

    def __post_init__(self) -> None:
        from ..utils import validate_address

        self.address = validate_address(self.address, "address")

    def _queue(self, call: PendingCall) -> None:
        if self._batch is None:
            raise RuntimeError("Entity not bound to a batch context")

        # If batch was already executed (context exited), create new batch with warning
        if self._batch_executed:
            from ..logging import get_logger

            logger = get_logger()
            logger.warning(
                "Entity bound to completed batch. Auto-rebinding to new batch context. "
                "Consider creating a new entity or using explicit batch context for better performance."
            )
            # Create new batch context
            self._rebind_new_batch()

        self._batch._queue_call(call, self)

    def _rebind_new_batch(self) -> None:
        """Create a new batch context and rebind this entity to it."""
        # Import here to avoid circular dependency
        from ..core.batch import BatchContext

        # Get the lib instance from the existing batch
        if hasattr(self._batch, "_lib"):
            lib = self._batch._lib
            new_batch = BatchContext(lib)
            self._batch = new_batch
            self._batch_executed = False
            new_batch._entities.append(self)
            # Store as auto-batch for auto-execution
            self._auto_batch = new_batch
        else:
            raise RuntimeError("Cannot rebind entity: no library instance found")

    def _mark_batch_executed(self) -> None:
        """Mark the batch as executed (called by BatchContext on exit)."""
        self._batch_executed = True

    def _ensure_batch_executed(self) -> None:
        """Ensure auto-batch is executed before accessing values."""
        if self._auto_batch is not None and not self._batch_executed:
            # Execute the auto-batch
            self._auto_batch._execute()
            self._batch_executed = True
            # Mark all entities in the auto-batch as executed
            for entity in self._auto_batch._entities:
                if hasattr(entity, "_mark_batch_executed"):
                    entity._mark_batch_executed()
