"""Uniswap V3 Pool entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import BaseEntity, FieldResult, NotQueried, make_field_result

__all__ = [
    "Slot0Data",
    "V3Pool",
    "decode_slot0",
]


@dataclass
class Slot0Data:
    """Uniswap V3 slot0 data."""

    sqrt_price_x96: int
    tick: int
    observation_index: int
    observation_cardinality: int
    observation_cardinality_next: int
    fee_protocol: int
    unlocked: bool


def decode_slot0(data: bytes) -> Slot0Data:
    """Decode slot0 return data into Slot0Data."""
    from eth_abi.abi import decode

    decoded = decode(
        ["uint160", "int24", "uint16", "uint16", "uint16", "uint8", "bool"],
        data,
    )
    return Slot0Data(
        sqrt_price_x96=decoded[0],
        tick=decoded[1],
        observation_index=decoded[2],
        observation_cardinality=decoded[3],
        observation_cardinality_next=decoded[4],
        fee_protocol=decoded[5],
        unlocked=decoded[6],
    )


@dataclass
class V3Pool(BaseEntity):
    """Uniswap V3 pool entity with query methods."""

    # Static fields (set once at pool creation)
    token0: FieldResult[str] = field(default_factory=make_field_result)
    token1: FieldResult[str] = field(default_factory=make_field_result)
    fee: FieldResult[int] = field(default_factory=make_field_result)

    # Dynamic fields (change with swaps/liquidity events)
    liquidity: FieldResult[int] = field(default_factory=make_field_result)
    slot0: FieldResult[Slot0Data] = field(default_factory=make_field_result)
    protocol_fees: FieldResult[tuple[int, int]] = field(
        default_factory=make_field_result
    )

    # -------------------------------------------------------------------------
    # Query methods - return self for method chaining
    # -------------------------------------------------------------------------

    def get_token0(self) -> V3Pool:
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

    def get_token1(self) -> V3Pool:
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

    def get_fee(self) -> V3Pool:
        """Queue a fee() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["fee"],
            args=b"",
            cache_type=CacheType.STATIC,
            cache_key=f"{self.chain_id}:{self.address}:fee",
        )
        self._queue(call)
        return self

    def get_liquidity(self) -> V3Pool:
        """Queue a liquidity() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["liquidity"],
            args=b"",
            cache_type=CacheType.DYNAMIC,
            cache_key=f"{self.chain_id}:{self.address}:liquidity",
        )
        self._queue(call)
        return self

    def get_slot0(self) -> V3Pool:
        """Queue a slot0() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["slot0"],
            args=b"",
            cache_type=CacheType.DYNAMIC,
            cache_key=f"{self.chain_id}:{self.address}:slot0",
        )
        self._queue(call)
        return self

    def get_protocol_fees(self) -> V3Pool:
        """Queue a protocolFees() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["protocolFees"],
            args=b"",
            cache_type=CacheType.DYNAMIC,
            cache_key=f"{self.chain_id}:{self.address}:protocolFees",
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
    def fee_value(self) -> int:
        """Get fee value, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.fee, "fee")

    @property
    def liquidity_value(self) -> int:
        """Get liquidity value, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.liquidity, "liquidity")

    @property
    def slot0_value(self) -> Slot0Data:
        """Get slot0 value, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.slot0, "slot0")

    @property
    def protocol_fees_value(self) -> tuple[int, int]:
        """Get protocol_fees value, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.protocol_fees, "protocol_fees")

    # Convenience accessors for slot0 fields
    @property
    def sqrt_price_x96(self) -> int:
        """Get sqrtPriceX96 from slot0."""
        return self.slot0_value.sqrt_price_x96

    @property
    def tick(self) -> int:
        """Get current tick from slot0."""
        return self.slot0_value.tick

    def _get_value(self, result: FieldResult[Any], field_name: str) -> Any:
        """Extract value from FieldResult, raising appropriate errors."""
        if isinstance(result.value, NotQueried):
            raise AttributeError(f"Field '{field_name}' was not queried")
        if not result.success:
            error_msg = result.error or "Unknown error"
            raise RuntimeError(f"Query for '{field_name}' failed: {error_msg}")
        return result.value
