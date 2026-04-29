"""DeFi Llama price source implementation."""

import time

import httpx

from offchain_lib.logging import get_logger

__all__ = ["DefiLlamaSource"]

_CHAIN_NAMES: dict[int, str] = {
    1: "ethereum",
    10: "optimism",
    56: "bsc",
    137: "polygon",
    250: "fantom",
    8453: "base",
    42161: "arbitrum",
    43114: "avax",
}

_TIMEOUT_SECONDS = 10
_BATCH_SIZE_MAX = 100


class DefiLlamaSource:
    """DeFi Llama price source."""

    name: str = "defillama"

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key
        self._base_url = "https://coins.llama.fi"
        self._rate_limit_count = 0

    def get_prices(
        self, addresses: list[str], chain_id: int
    ) -> dict[str, float | None]:
        """Fetch prices from DeFi Llama."""
        chain_name = self._chain_name(chain_id)
        if chain_name is None:
            get_logger().warning("defillama: unsupported chain_id=%d", chain_id)
            return {addr.lower(): None for addr in addresses}

        result: dict[str, float | None] = {}
        addresses_lower = [addr.lower() for addr in addresses]

        for i in range(0, len(addresses_lower), _BATCH_SIZE_MAX):
            batch = addresses_lower[i : i + _BATCH_SIZE_MAX]
            batch_result = self._fetch_batch(batch, chain_name)
            result.update(batch_result)

        return result

    def supports_batch(self) -> bool:
        return True

    def get_rate_limit_count(self) -> int:
        return self._rate_limit_count

    def reset_rate_limit_count(self) -> None:
        self._rate_limit_count = 0

    def _chain_name(self, chain_id: int) -> str | None:
        """Convert chain ID to DeFi Llama chain name."""
        return _CHAIN_NAMES.get(chain_id)

    def _fetch_batch(
        self, addresses: list[str], chain_name: str
    ) -> dict[str, float | None]:
        """Fetch a batch of prices."""
        logger = get_logger()
        start_time = time.time()

        logger.info("%s: fetching prices for %d addresses", self.name, len(addresses))

        coins = ",".join(f"{chain_name}:{addr}" for addr in addresses)
        url = f"{self._base_url}/prices/current/{coins}"

        result: dict[str, float | None] = {addr: None for addr in addresses}

        try:
            response = httpx.get(url, timeout=_TIMEOUT_SECONDS)

            if response.status_code == 429:
                self._rate_limit_count += 1
                logger.warning(
                    "%s: rate limited (429) - %d rate limits in this session",
                    self.name,
                    self._rate_limit_count,
                )
                return result

            response.raise_for_status()
            data = response.json()

            coins_data = data.get("coins", {})
            for addr in addresses:
                key = f"{chain_name}:{addr}"
                if key in coins_data:
                    coin_data = coins_data[key]
                    price = coin_data.get("price")
                    if price is not None:
                        result[addr] = float(price)

        except httpx.TimeoutException:
            logger.warning("defillama: request timed out")
        except httpx.HTTPStatusError as e:
            logger.warning("defillama: HTTP error %d", e.response.status_code)
        except Exception as e:
            logger.warning("defillama: unexpected error: %s", e)

        duration = time.time() - start_time
        success_count = sum(1 for v in result.values() if v is not None)
        logger.info(
            "%s: fetched %d/%d prices in %.2fs",
            self.name,
            success_count,
            len(addresses),
            duration,
        )

        return result
