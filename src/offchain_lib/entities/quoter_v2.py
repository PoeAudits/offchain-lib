"""Uniswap QuoterV2 entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import BaseEntity, FieldResult, NotQueried, make_field_result

__all__ = ["QuoteResult", "QuoterV2"]


@dataclass
class QuoteResult:
    """Decoded result for QuoterV2 quoteExactInputSingle."""

    amount_out: int
    sqrt_price_x96_after: int
    initialized_ticks_crossed: int
    gas_estimate: int


@dataclass
class QuoterV2(BaseEntity):
    """Uniswap QuoterV2 entity with quote methods."""

    # Dynamic quote output (block-dependent, never cached)
    quote_result: FieldResult[QuoteResult] = field(default_factory=make_field_result)

    def quote_exact_input_single(
        self,
        token_in: str,
        token_out: str,
        amount_in: int,
        fee: int,
        sqrt_price_limit_x96: int = 0,
    ) -> QuoterV2:
        """Queue quoteExactInputSingle((tokenIn,tokenOut,amountIn,fee,sqrtPriceLimitX96))."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS, encode_call
        from ..utils import validate_address

        token_in = validate_address(token_in, "token_in")
        token_out = validate_address(token_out, "token_out")

        calldata = encode_call(
            SELECTORS["quoteExactInputSingle"],
            ["(address,address,uint256,uint24,uint160)"],
            [(token_in, token_out, amount_in, fee, sqrt_price_limit_x96)],
        )

        call = PendingCall(
            target=self.address,
            selector=calldata[:4],
            args=calldata[4:],
            cache_type=CacheType.NONE,
            cache_key=(
                f"{self.chain_id}:{self.address}:quoteExactInputSingle:"
                f"{token_in}:{token_out}:{amount_in}:{fee}"
            ),
        )
        self._queue(call)
        return self

    @property
    def quote_result_value(self) -> QuoteResult:
        """Get decoded quote result, raising if not queried or failed."""
        self._ensure_batch_executed()
        return self._get_value(self.quote_result, "quote_result")

    def _get_value(self, result: FieldResult[Any], field_name: str) -> Any:
        """Extract value from FieldResult, raising appropriate errors."""
        if isinstance(result.value, NotQueried):
            raise AttributeError(f"Field '{field_name}' was not queried")
        if not result.success:
            error_msg = result.error or "Unknown error"
            raise RuntimeError(f"Query for '{field_name}' failed: {error_msg}")
        return result.value
