"""Uniswap V3 on-chain price source (placeholder)."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from web3 import Web3

__all__ = ["UniswapV3Source"]


class UniswapV3Source:
    """Uniswap V3 on-chain price source (placeholder implementation)."""

    name: str = "uniswap_v3"

    def __init__(self, w3: "Web3 | None" = None) -> None:
        self._w3 = w3

    def get_prices(
        self, addresses: list[str], chain_id: int
    ) -> dict[str, float | None]:
        """Fetch prices from Uniswap V3 pools (placeholder - returns None)."""
        return {addr.lower(): None for addr in addresses}

    def supports_batch(self) -> bool:
        return False
