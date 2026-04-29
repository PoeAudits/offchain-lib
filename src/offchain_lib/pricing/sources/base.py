"""Base protocol and types for price sources."""

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

__all__ = ["PriceResult", "PriceSource"]


@dataclass
class PriceResult:
    """Result from a price source."""

    price: float | None
    source: str
    error: str | None = None


@runtime_checkable
class PriceSource(Protocol):
    """Protocol for price data sources."""

    name: str

    def get_prices(
        self, addresses: list[str], chain_id: int
    ) -> dict[str, float | None]:
        """Fetch prices for multiple addresses. Returns None for unavailable tokens."""
        ...

    def supports_batch(self) -> bool:
        """Whether this source supports batch requests."""
        ...
