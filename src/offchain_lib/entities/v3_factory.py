"""V3Factory entity for Uniswap V3 Factory queries."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import BaseEntity, FieldResult, NotQueried, make_field_result

__all__ = ["V3Factory"]


@dataclass
class V3Factory(BaseEntity):
    """Uniswap V3 Factory entity for querying pool addresses."""

    pool: FieldResult[str] = field(default_factory=make_field_result)

    def get_pool(self, token0: str, token1: str, fee: int) -> V3Factory:
        """Queue getPool(token0, token1, fee) call."""
        from eth_abi.abi import encode

        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS
        from ..utils import validate_address

        token0 = validate_address(token0, "token0")
        token1 = validate_address(token1, "token1")

        args = encode(["address", "address", "uint24"], [token0, token1, fee])
        call = PendingCall(
            target=self.address,
            selector=SELECTORS["getPool"],
            args=args,
            cache_type=CacheType.STATIC,  # Pool addresses don't change
            cache_key=f"{self.chain_id}:{self.address}:getPool:{token0}:{token1}:{fee}",
        )
        self._queue(call)
        return self

    @property
    def pool_value(self) -> str:
        """Get pool address value, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.pool, "pool")

    def _get_value(self, result: FieldResult[Any], field_name: str) -> Any:
        """Extract value from FieldResult, raising appropriate errors."""
        if isinstance(result.value, NotQueried):
            raise AttributeError(f"Field '{field_name}' was not queried")
        if not result.success:
            error_msg = result.error or "Unknown error"
            raise RuntimeError(f"Query for '{field_name}' failed: {error_msg}")
        return result.value
