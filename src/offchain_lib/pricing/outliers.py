"""Outlier detection for price data."""

import statistics

__all__ = ["eliminate_outliers"]


def eliminate_outliers(
    prices: dict[str, float],
    threshold_pct: float = 20.0,
) -> dict[str, float]:
    """Remove prices that deviate too far from median."""
    if len(prices) < 3:
        return prices

    values = list(prices.values())
    median = statistics.median(values)
    threshold = median * (threshold_pct / 100)

    return {
        source: price
        for source, price in prices.items()
        if abs(price - median) <= threshold
    }
