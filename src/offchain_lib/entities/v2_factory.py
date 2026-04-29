"""V2Factory entity for Uniswap V2 Factory queries."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import BaseEntity, FieldResult, NotQueried, make_field_result

__all__ = ["V2Factory"]


@dataclass
class V2Factory(BaseEntity):
    """Uniswap V2 Factory entity for querying pair addresses."""

    pair: FieldResult[str] = field(default_factory=make_field_result)

    def get_pair(self, token0: str, token1: str) -> V2Factory:
        """Queue getPair(token0, token1) call."""
        from eth_abi.abi import encode

        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS
        from ..utils import validate_address

        token0 = validate_address(token0, "token0")
        token1 = validate_address(token1, "token1")

        args = encode(["address", "address"], [token0, token1])
        call = PendingCall(
            target=self.address,
            selector=SELECTORS["getPair"],
            args=args,
            cache_type=CacheType.STATIC,  # Pair addresses don't change
            cache_key=f"{self.chain_id}:{self.address}:getPair:{token0}:{token1}",
        )
        self._queue(call)
        return self

    @property
    def pair_value(self) -> str:
        """Get pair address value, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.pair, "pair")

    def _get_value(self, result: FieldResult[Any], field_name: str) -> Any:
        """Extract value from FieldResult, raising appropriate errors."""
        if isinstance(result.value, NotQueried):
            raise AttributeError(f"Field '{field_name}' was not queried")
        if not result.success:
            error_msg = result.error or "Unknown error"
            raise RuntimeError(f"Query for '{field_name}' failed: {error_msg}")
        return result.value
