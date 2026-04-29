"""CoinGecko price source implementation."""

import time

import httpx

from offchain_lib.logging import get_logger

__all__ = ["CoinGeckoSource"]

_PLATFORM_IDS: dict[int, str] = {
    1: "ethereum",
    10: "optimistic-ethereum",
    56: "binance-smart-chain",
    137: "polygon-pos",
    250: "fantom",
    8453: "base",
    42161: "arbitrum-one",
    43114: "avalanche",
}

_TIMEOUT_SECONDS = 10
_BATCH_SIZE_MAX = 100


class CoinGeckoSource:
    """CoinGecko price source."""

    name: str = "coingecko"

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key
        if api_key:
            self._base_url = "https://pro-api.coingecko.com/api/v3"
        else:
            self._base_url = "https://api.coingecko.com/api/v3"
        self._rate_limit_count = 0

    def get_prices(
        self, addresses: list[str], chain_id: int
    ) -> dict[str, float | None]:
        """Fetch prices from CoinGecko."""
        platform = self._platform_id(chain_id)
        if platform is None:
            get_logger().warning("coingecko: unsupported chain_id=%d", chain_id)
            return {addr.lower(): None for addr in addresses}

        result: dict[str, float | None] = {}
        addresses_lower = [addr.lower() for addr in addresses]

        for i in range(0, len(addresses_lower), _BATCH_SIZE_MAX):
            batch = addresses_lower[i : i + _BATCH_SIZE_MAX]
            batch_result = self._fetch_batch(batch, platform)
            result.update(batch_result)

        return result

    def supports_batch(self) -> bool:
        return True

    def get_rate_limit_count(self) -> int:
        return self._rate_limit_count

    def reset_rate_limit_count(self) -> None:
        self._rate_limit_count = 0

    def _platform_id(self, chain_id: int) -> str | None:
        """Convert chain ID to CoinGecko platform ID."""
        return _PLATFORM_IDS.get(chain_id)

    def _fetch_batch(
        self, addresses: list[str], platform: str
    ) -> dict[str, float | None]:
        """Fetch a batch of prices."""
        logger = get_logger()
        start_time = time.time()

        logger.info("%s: fetching prices for %d addresses", self.name, len(addresses))

        contract_addresses = ",".join(addresses)
        url = f"{self._base_url}/simple/token_price/{platform}"
        params = {
            "contract_addresses": contract_addresses,
            "vs_currencies": "usd",
        }

        headers: dict[str, str] = {}
        if self._api_key:
            headers["x-cg-pro-api-key"] = self._api_key

        result: dict[str, float | None] = {addr: None for addr in addresses}

        try:
            response = httpx.get(
                url, params=params, headers=headers, timeout=_TIMEOUT_SECONDS
            )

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

            for addr in addresses:
                if addr in data:
                    price = data[addr].get("usd")
                    if price is not None:
                        result[addr] = float(price)

        except httpx.TimeoutException:
            logger.warning("coingecko: request timed out")
        except httpx.HTTPStatusError as e:
            logger.warning("coingecko: HTTP error %d", e.response.status_code)
        except Exception as e:
            logger.warning("coingecko: unexpected error: %s", e)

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
