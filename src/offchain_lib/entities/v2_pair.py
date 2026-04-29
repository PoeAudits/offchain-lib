"""Uniswap V2 Pair entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import BaseEntity, FieldResult, NotQueried, make_field_result

__all__ = [
    "V2Pair",
]


@dataclass
class V2Pair(BaseEntity):
    """Uniswap V2 pair entity with query methods."""

    # Static fields (set once at pair creation)
    token0: FieldResult[str] = field(default_factory=make_field_result)
    token1: FieldResult[str] = field(default_factory=make_field_result)

    # Dynamic fields (change with swaps/liquidity events)
    reserves: FieldResult[tuple[int, int, int]] = field(
        default_factory=make_field_result
    )
    total_supply: FieldResult[int] = field(default_factory=make_field_result)

    # Derived field (calculated from reserves and prices)
    value_usd: FieldResult[float] = field(default_factory=make_field_result)

    # -------------------------------------------------------------------------
    # Query methods - return self for method chaining
    # -------------------------------------------------------------------------

    def get_token0(self) -> V2Pair:
        """Queue a token0() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["token0"],
            args=b"",
            cache_type=CacheType.STATIC,
            cache_key=f"{self.chain_id}:{self.address}:token0",
        )
        self._queue(call)
        return self

    def get_token1(self) -> V2Pair:
        """Queue a token1() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["token1"],
            args=b"",
            cache_type=CacheType.STATIC,
            cache_key=f"{self.chain_id}:{self.address}:token1",
        )
        self._queue(call)
        return self

    def get_reserves(self) -> V2Pair:
        """Queue a getReserves() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["getReserves"],
            args=b"",
            cache_type=CacheType.DYNAMIC,
            cache_key=f"{self.chain_id}:{self.address}:getReserves",
        )
        self._queue(call)
        return self

    def get_total_supply(self) -> V2Pair:
        """Queue a totalSupply() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["totalSupply"],
            args=b"",
            cache_type=CacheType.DYNAMIC,
            cache_key=f"{self.chain_id}:{self.address}:totalSupply",
        )
        self._queue(call)
        return self

    # -------------------------------------------------------------------------
    # Convenience property accessors - raise if not queried or failed
    # -------------------------------------------------------------------------

    @property
    def token0_value(self) -> str:
        """Get token0 address, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.token0, "token0")

    @property
    def token1_value(self) -> str:
        """Get token1 address, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.token1, "token1")

    @property
    def reserves_value(self) -> tuple[int, int, int]:
        """Get reserves tuple, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.reserves, "reserves")

    @property
    def reserve0(self) -> int:
        """Get reserve0 from reserves tuple."""
        return self.reserves_value[0]

    @property
    def reserve1(self) -> int:
        """Get reserve1 from reserves tuple."""
        return self.reserves_value[1]

    @property
    def block_timestamp_last(self) -> int:
        """Get blockTimestampLast from reserves tuple."""
        return self.reserves_value[2]

    @property
    def total_supply_value(self) -> int:
        """Get total_supply value, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.total_supply, "total_supply")

    @property
    def value_usd_value(self) -> float:
        """Get value_usd value, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.value_usd, "value_usd")

    def _get_value(self, result: FieldResult[Any], field_name: str) -> Any:
        """Extract value from FieldResult, raising appropriate errors."""
        if isinstance(result.value, NotQueried):
            raise AttributeError(f"Field '{field_name}' was not queried")
        if not result.success:
            error_msg = result.error or "Unknown error"
            raise RuntimeError(f"Query for '{field_name}' failed: {error_msg}")
        return result.value
