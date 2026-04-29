"""Tests for pricing module."""

from offchain_lib.pricing import AggregatedPrice, eliminate_outliers


class TestOutlierElimination:
    def test_no_outliers_with_few_sources(self) -> None:
        prices = {"source1": 100.0, "source2": 101.0}
        result = eliminate_outliers(prices)
        assert result == prices

    def test_removes_outlier(self) -> None:
        prices = {"source1": 100.0, "source2": 101.0, "source3": 150.0}
        result = eliminate_outliers(prices, threshold_pct=20.0)
        assert "source3" not in result
        assert "source1" in result
        assert "source2" in result

    def test_keeps_close_values(self) -> None:
        prices = {"source1": 100.0, "source2": 105.0, "source3": 110.0}
        result = eliminate_outliers(prices, threshold_pct=20.0)
        assert len(result) == 3


class TestAggregatedPrice:
    def test_with_price(self) -> None:
        ap = AggregatedPrice(
            price=100.5,
            sources={"source1": 100.0, "source2": 101.0},
            outliers={"source3"},
        )
        assert ap.price == 100.5
        assert len(ap.sources) == 2
        assert "source3" in ap.outliers

    def test_without_price(self) -> None:
        ap = AggregatedPrice(price=None, sources={}, outliers=set())
        assert ap.price is None
