"""Price aggregation from multiple sources."""

import statistics
from dataclasses import dataclass, field

from offchain_lib.logging import get_logger
from offchain_lib.pricing.outliers import eliminate_outliers
from offchain_lib.pricing.sources.base import PriceSource

__all__ = ["AggregatedPrice", "PriceAggregator"]


@dataclass
class AggregatedPrice:
    """Result of price aggregation."""

    price: float | None
    sources: dict[str, float] = field(default_factory=dict)
    outliers: set[str] = field(default_factory=set)


class PriceAggregator:
    """Aggregates prices from multiple sources with outlier elimination."""

    def __init__(
        self,
        sources: list[PriceSource],
        outlier_threshold_pct: float = 20.0,
        min_sources: int = 1,
    ) -> None:
        self._sources = sources
        self._outlier_threshold_pct = outlier_threshold_pct
        self._min_sources = min_sources

    def get_price(
        self,
        address: str,
        chain_id: int,
        reliable_sources: list[str] | None = None,
    ) -> AggregatedPrice:
        """Get aggregated price from multiple sources."""
        logger = get_logger()
        address_lower = address.lower()

        sources_to_use = self._filter_sources(reliable_sources)
        if not sources_to_use:
            logger.warning("No price sources available for %s", address_lower)
            return AggregatedPrice(price=None)

        logger.debug(
            "Fetching price for %s from %d sources", address_lower, len(sources_to_use)
        )
        source_prices: dict[str, float] = {}
        for source in sources_to_use:
            result = source.get_prices([address_lower], chain_id)
            price = result.get(address_lower)
            if price is not None:
                source_prices[source.name] = price
                logger.debug("Price from %s: %.6f", source.name, price)

        aggregated = self._aggregate(source_prices)
        if aggregated.price is not None:
            logger.info(
                "Aggregated price for %s: %.6f (from %d sources)",
                address_lower,
                aggregated.price,
                len(aggregated.sources),
            )
        return aggregated

    def get_prices(
        self,
        addresses: list[str],
        chain_id: int,
        reliable_sources: list[str] | None = None,
    ) -> dict[str, AggregatedPrice]:
        """Get aggregated prices for multiple addresses."""
        logger = get_logger()
        addresses_lower = [addr.lower() for addr in addresses]

        sources_to_use = self._filter_sources(reliable_sources)
        if not sources_to_use:
            logger.warning("No price sources available for batch price fetch")
            return {addr: AggregatedPrice(price=None) for addr in addresses_lower}

        logger.debug(
            "Fetching prices for %d addresses from %d sources",
            len(addresses_lower),
            len(sources_to_use),
        )

        prices_by_address: dict[str, dict[str, float]] = {
            addr: {} for addr in addresses_lower
        }

        for source in sources_to_use:
            result = source.get_prices(addresses_lower, chain_id)
            for addr, price in result.items():
                if price is not None:
                    prices_by_address[addr][source.name] = price

        results = {
            addr: self._aggregate(source_prices)
            for addr, source_prices in prices_by_address.items()
        }

        priced_count = sum(1 for r in results.values() if r.price is not None)
        logger.info(
            "Batch price fetch: %d/%d addresses priced",
            priced_count,
            len(addresses_lower),
        )

        return results

    def _filter_sources(self, reliable_sources: list[str] | None) -> list[PriceSource]:
        """Filter sources to only reliable ones if specified."""
        if reliable_sources is None:
            return self._sources

        reliable_set = set(reliable_sources)
        return [s for s in self._sources if s.name in reliable_set]

    def _aggregate(self, source_prices: dict[str, float]) -> AggregatedPrice:
        """Aggregate prices from multiple sources."""
        logger = get_logger()

        if not source_prices:
            return AggregatedPrice(price=None)

        if len(source_prices) < self._min_sources:
            return AggregatedPrice(price=None, sources=source_prices)

        filtered = eliminate_outliers(source_prices, self._outlier_threshold_pct)
        outliers = set(source_prices.keys()) - set(filtered.keys())

        # Log outliers if any were excluded
        if outliers:
            outlier_info = [f"{src}=${source_prices[src]:.6f}" for src in outliers]
            logger.debug(
                "Excluded outliers: %s (threshold: %.1f%%)",
                ", ".join(outlier_info),
                self._outlier_threshold_pct,
            )

        if not filtered:
            return AggregatedPrice(price=None, sources=source_prices, outliers=outliers)

        # Check price spread and warn if high
        if len(filtered) > 1:
            prices = list(filtered.values())
            min_price = min(prices)
            max_price = max(prices)
            if min_price > 0:
                spread_pct = ((max_price - min_price) / min_price) * 100

                if spread_pct > 5.0:
                    logger.warning(
                        "High price spread detected: %.2f%% (min=%.6f, max=%.6f)",
                        spread_pct,
                        min_price,
                        max_price,
                    )

        avg_price = statistics.mean(filtered.values())

        return AggregatedPrice(
            price=avg_price,
            sources=filtered,
            outliers=outliers,
        )
