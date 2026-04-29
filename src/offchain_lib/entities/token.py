"""Token entity for ERC20 tokens."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import BaseEntity, FieldResult, NotQueried, make_field_result

__all__ = [
    "Token",
]


@dataclass
class Token(BaseEntity):
    """ERC20 token entity with query methods."""

    # Static fields (immutable on-chain)
    symbol: FieldResult[str] = field(default_factory=make_field_result)
    decimals: FieldResult[int] = field(default_factory=make_field_result)
    name: FieldResult[str] = field(default_factory=make_field_result)

    # Dynamic fields (change over time)
    balance: FieldResult[int] = field(default_factory=make_field_result)
    total_supply: FieldResult[int] = field(default_factory=make_field_result)

    # Price field
    price_usd: FieldResult[float] = field(default_factory=make_field_result)

    # -------------------------------------------------------------------------
    # Query methods - return self for method chaining
    # -------------------------------------------------------------------------

    def get_symbol(self) -> Token:
        """Queue a symbol() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["symbol"],
            args=b"",
            cache_type=CacheType.STATIC,
            cache_key=f"{self.chain_id}:{self.address}:symbol",
        )
        self._queue(call)
        return self

    def get_decimals(self) -> Token:
        """Queue a decimals() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["decimals"],
            args=b"",
            cache_type=CacheType.STATIC,
            cache_key=f"{self.chain_id}:{self.address}:decimals",
        )
        self._queue(call)
        return self

    def get_name(self) -> Token:
        """Queue a name() call."""
        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS

        call = PendingCall(
            target=self.address,
            selector=SELECTORS["name"],
            args=b"",
            cache_type=CacheType.STATIC,
            cache_key=f"{self.chain_id}:{self.address}:name",
        )
        self._queue(call)
        return self

    def get_balance_of(self, holder: str) -> Token:
        """Queue a balanceOf(address) call."""
        from eth_abi.abi import encode

        from ..core.types import CacheType, PendingCall
        from ..multicall.encoder import SELECTORS
        from ..utils import validate_address

        holder = validate_address(holder, "holder")
        args = encode(["address"], [holder])
        call = PendingCall(
            target=self.address,
            selector=SELECTORS["balanceOf"],
            args=args,
            cache_type=CacheType.DYNAMIC,
            cache_key=f"{self.chain_id}:{self.address}:balanceOf:{holder}",
        )
        self._queue(call)
        return self

    def get_total_supply(self) -> Token:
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

    def get_price(self, sources: list[str] | None = None) -> Token:
        """Queue a price lookup from external sources."""
        from ..core.types import PriceCall

        price_call = PriceCall(
            token_address=self.address,
            chain_id=self.chain_id,
        )
        if self._batch is None:
            raise RuntimeError("Entity not bound to a batch context")
        self._batch._queue_price_call(price_call, self, sources=sources)
        return self

    # -------------------------------------------------------------------------
    # Convenience property accessors - raise if not queried or failed
    # -------------------------------------------------------------------------

    @property
    def symbol_value(self) -> str:
        """Get symbol value, raising if not queried or failed."""
        # Auto-execute batch if using direct query API
        self._ensure_batch_executed()
        return self._get_value(self.symbol, "symbol")

    @property
    def decimals_value(self) -> int:
        """Get decimals value, raising if not queried or failed."""
        # Auto-execute batch if using direct query API
        self._ensure_batch_executed()
        return self._get_value(self.decimals, "decimals")

    @property
    def name_value(self) -> str:
        """Get name value, raising if not queried or failed."""
        # Auto-execute batch if using direct query API
        self._ensure_batch_executed()
        return self._get_value(self.name, "name")

    @property
    def balance_value(self) -> int:
        """Get balance value, raising if not queried or failed."""
        # Auto-execute batch if using direct query API
        self._ensure_batch_executed()
        return self._get_value(self.balance, "balance")

    @property
    def total_supply_value(self) -> int:
        """Get total_supply value, raising if not queried or failed."""
        # Auto-execute batch if using direct query API
        self._ensure_batch_executed()
        return self._get_value(self.total_supply, "total_supply")

    @property
    def price_usd_value(self) -> float:
        """Get price_usd value, raising if not queried or failed."""
        # Auto-execute batch if using direct query API
        self._ensure_batch_executed()
        return self._get_value(self.price_usd, "price_usd")

    def _get_value(self, result: FieldResult[Any], field_name: str) -> Any:
        """Extract value from FieldResult, raising appropriate errors."""
        if isinstance(result.value, NotQueried):
            raise AttributeError(f"Field '{field_name}' was not queried")
        if not result.success:
            error_msg = result.error or "Unknown error"
            raise RuntimeError(f"Query for '{field_name}' failed: {error_msg}")
        return result.value
