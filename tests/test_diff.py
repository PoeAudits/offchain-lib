"""Tests for diff module."""

from offchain_lib.cache.diff import (
    Colors,
    DiffDisplay,
    DiffResult,
    FieldChange,
    ItemChange,
    compare_discovered_tokens,
    compare_routes,
    compare_v2_positions,
    compare_v3_pools,
)
from offchain_lib.cache.static import (
    DiscoveredTokenData,
    RouteData,
    V2PositionData,
    V3PoolData,
)


class TestDiffResult:
    """Test DiffResult dataclass properties."""

    def test_empty_diff_has_no_changes(self) -> None:
        """Empty diff should have has_changes=False, all totals=0."""
        diff: DiffResult[str] = DiffResult()

        assert diff.has_changes is False
        assert diff.total_new == 0
        assert diff.total_removed == 0
        assert diff.total_changed == 0
        assert diff.total_unchanged == 0

    def test_new_items_count(self) -> None:
        """Adding items to .new should make has_changes=True and total_new correct."""
        diff: DiffResult[str] = DiffResult()
        diff.new["item1"] = "value1"
        diff.new["item2"] = "value2"

        assert diff.has_changes is True
        assert diff.total_new == 2
        assert diff.total_removed == 0
        assert diff.total_changed == 0
        assert diff.total_unchanged == 0

    def test_removed_items_count(self) -> None:
        """Adding items to .removed should make has_changes=True."""
        diff: DiffResult[str] = DiffResult()
        diff.removed["item1"] = "value1"
        diff.removed["item2"] = "value2"
        diff.removed["item3"] = "value3"

        assert diff.has_changes is True
        assert diff.total_new == 0
        assert diff.total_removed == 3
        assert diff.total_changed == 0
        assert diff.total_unchanged == 0

    def test_changed_items_count(self) -> None:
        """Adding items to .changed should make has_changes=True."""
        diff: DiffResult[str] = DiffResult()
        diff.changed["item1"] = ItemChange(
            key="item1", old_item="old", new_item="new", changes=[]
        )

        assert diff.has_changes is True
        assert diff.total_new == 0
        assert diff.total_removed == 0
        assert diff.total_changed == 1
        assert diff.total_unchanged == 0

    def test_unchanged_items_dont_trigger_changes(self) -> None:
        """Only .unchanged items should keep has_changes=False."""
        diff: DiffResult[str] = DiffResult()
        diff.unchanged["item1"] = "value1"
        diff.unchanged["item2"] = "value2"

        assert diff.has_changes is False
        assert diff.total_new == 0
        assert diff.total_removed == 0
        assert diff.total_changed == 0
        assert diff.total_unchanged == 2


class TestFieldChange:
    """Test FieldChange dataclass."""

    def test_field_change_creation(self) -> None:
        """Test creating FieldChange with field_name, old_value, new_value."""
        change = FieldChange(field_name="symbol", old_value="OLD", new_value="NEW")

        assert change.field_name == "symbol"
        assert change.old_value == "OLD"
        assert change.new_value == "NEW"


class TestItemChange:
    """Test ItemChange dataclass."""

    def test_item_change_creation(self) -> None:
        """Test creating ItemChange with key, old_item, new_item, changes."""
        field_changes = [
            FieldChange(field_name="symbol", old_value="OLD", new_value="NEW")
        ]
        item_change = ItemChange(
            key="0x1234",
            old_item="old_data",
            new_item="new_data",
            changes=field_changes,
        )

        assert item_change.key == "0x1234"
        assert item_change.old_item == "old_data"
        assert item_change.new_item == "new_data"
        assert len(item_change.changes) == 1
        assert item_change.changes[0].field_name == "symbol"


class TestColors:
    """Test Colors class."""

    def test_green_wraps_text(self) -> None:
        """Check that green() wraps text with ANSI codes."""
        result = Colors.green("test")
        assert result.startswith("\033[32m")
        assert result.endswith("\033[0m")
        assert "test" in result

    def test_red_wraps_text(self) -> None:
        """Check that red() wraps text with ANSI codes."""
        result = Colors.red("test")
        assert result.startswith("\033[31m")
        assert result.endswith("\033[0m")
        assert "test" in result

    def test_yellow_wraps_text(self) -> None:
        """Check that yellow() wraps text with ANSI codes."""
        result = Colors.yellow("test")
        assert result.startswith("\033[33m")
        assert result.endswith("\033[0m")
        assert "test" in result

    def test_bold_wraps_text(self) -> None:
        """Check that bold() wraps text with ANSI codes."""
        result = Colors.bold("test")
        assert result.startswith("\033[1m")
        assert result.endswith("\033[0m")
        assert "test" in result

    def test_dim_wraps_text(self) -> None:
        """Check that dim() wraps text with ANSI codes."""
        result = Colors.dim("test")
        assert result.startswith("\033[2m")
        assert result.endswith("\033[0m")
        assert "test" in result


class TestDiffDisplay:
    """Test DiffDisplay class."""

    def test_format_summary_empty(self) -> None:
        """Empty diff should return '0 unchanged'."""
        display = DiffDisplay(use_colors=False)
        diff: DiffResult[str] = DiffResult()

        summary = display.format_summary(diff)
        assert summary == "0 unchanged"

    def test_format_summary_with_changes(self) -> None:
        """All categories should appear in summary."""
        display = DiffDisplay(use_colors=False)
        diff: DiffResult[str] = DiffResult()
        diff.new["item1"] = "value1"
        diff.removed["item2"] = "value2"
        diff.changed["item3"] = ItemChange(
            key="item3", old_item="old", new_item="new", changes=[]
        )
        diff.unchanged["item4"] = "value4"

        summary = display.format_summary(diff)
        assert "1 new" in summary
        assert "1 removed" in summary
        assert "1 changed" in summary
        assert "1 unchanged" in summary

    def test_colors_disabled(self) -> None:
        """When use_colors=False, no ANSI codes should appear."""
        display = DiffDisplay(use_colors=False)
        diff: DiffResult[str] = DiffResult()
        diff.new["item1"] = "value1"

        output = display.format_new_items(diff)
        # Should not contain ANSI escape codes
        assert "\033[" not in output

    def test_format_header(self) -> None:
        """Should contain title and separators."""
        display = DiffDisplay(use_colors=False)

        header = display.format_header("Test Title")
        assert "Test Title" in header
        assert "=" in header

    def test_format_new_items_empty(self) -> None:
        """Empty new items returns empty string."""
        display = DiffDisplay(use_colors=False)
        diff: DiffResult[str] = DiffResult()

        result = display.format_new_items(diff)
        assert result == ""

    def test_format_new_items_with_items(self) -> None:
        """New items should show '+' prefix."""
        display = DiffDisplay(use_colors=False)
        diff: DiffResult[str] = DiffResult(data_type="items")
        diff.new["item1"] = "value1"
        diff.new["item2"] = "value2"

        result = display.format_new_items(diff)
        assert "+ item1: value1" in result
        assert "+ item2: value2" in result
        assert "New items (2)" in result

    def test_format_removed_items_with_items(self) -> None:
        """Removed items should show '-' prefix."""
        display = DiffDisplay(use_colors=False)
        diff: DiffResult[str] = DiffResult(data_type="items")
        diff.removed["item1"] = "value1"

        result = display.format_removed_items(diff)
        assert "- item1: value1" in result
        assert "Removed items (1)" in result

    def test_format_changed_items_with_items(self) -> None:
        """Changed items should show '~' prefix and field changes."""
        display = DiffDisplay(use_colors=False)
        diff: DiffResult[str] = DiffResult(data_type="items")
        field_changes = [
            FieldChange(field_name="symbol", old_value="OLD", new_value="NEW")
        ]
        diff.changed["item1"] = ItemChange(
            key="item1",
            old_item="old_value",
            new_item="new_value",
            changes=field_changes,
        )

        result = display.format_changed_items(diff)
        assert "~ item1: new_value" in result
        assert "symbol: OLD -> NEW" in result
        assert "Changed items (1)" in result

    def test_max_items_limit(self) -> None:
        """More than MAX_ITEMS_TO_SHOW should show '... and X more'."""
        display = DiffDisplay(use_colors=False)
        diff: DiffResult[str] = DiffResult(data_type="items")

        # Add more items than MAX_ITEMS_TO_SHOW (20)
        for i in range(25):
            diff.new[f"item{i}"] = f"value{i}"

        result = display.format_new_items(diff)
        assert "... and 5 more new items" in result


class TestCompareV2Positions:
    """Test compare_v2_positions function."""

    def test_new_position_detected(self) -> None:
        """New position should appear in result.new."""
        existing: dict[str, V2PositionData] = {}
        new = {
            "0x1234": V2PositionData(
                pair_address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                token0_symbol="AAA",
                token1_symbol="BBB",
                token0_decimals=18,
                token1_decimals=6,
            )
        }

        result = compare_v2_positions(existing, new)

        assert result.total_new == 1
        assert "0x1234" in result.new
        assert result.new["0x1234"].token0_symbol == "AAA"
        assert result.has_changes is True

    def test_removed_position_detected(self) -> None:
        """Removed position should appear in result.removed."""
        existing = {
            "0x1234": V2PositionData(
                pair_address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                token0_symbol="AAA",
                token1_symbol="BBB",
                token0_decimals=18,
                token1_decimals=6,
            )
        }
        new: dict[str, V2PositionData] = {}

        result = compare_v2_positions(existing, new)

        assert result.total_removed == 1
        assert "0x1234" in result.removed
        assert result.has_changes is True

    def test_unchanged_position_detected(self) -> None:
        """Identical position should appear in result.unchanged."""
        position = V2PositionData(
            pair_address="0x1234",
            token0="0xaaa",
            token1="0xbbb",
            token0_symbol="AAA",
            token1_symbol="BBB",
            token0_decimals=18,
            token1_decimals=6,
        )
        existing = {"0x1234": position}
        new = {
            "0x1234": V2PositionData(
                pair_address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                token0_symbol="AAA",
                token1_symbol="BBB",
                token0_decimals=18,
                token1_decimals=6,
            )
        }

        result = compare_v2_positions(existing, new)

        assert result.total_unchanged == 1
        assert "0x1234" in result.unchanged
        assert result.has_changes is False

    def test_changed_position_detected(self) -> None:
        """Position with changed field should appear in result.changed with FieldChanges."""
        existing = {
            "0x1234": V2PositionData(
                pair_address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                token0_symbol="AAA",
                token1_symbol="BBB",
                token0_decimals=18,
                token1_decimals=6,
            )
        }
        new = {
            "0x1234": V2PositionData(
                pair_address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                token0_symbol="CHANGED",  # Changed symbol
                token1_symbol="BBB",
                token0_decimals=18,
                token1_decimals=6,
            )
        }

        result = compare_v2_positions(existing, new)

        assert result.total_changed == 1
        assert "0x1234" in result.changed
        assert len(result.changed["0x1234"].changes) == 1
        assert result.changed["0x1234"].changes[0].field_name == "token0_symbol"
        assert result.changed["0x1234"].changes[0].old_value == "AAA"
        assert result.changed["0x1234"].changes[0].new_value == "CHANGED"
        assert result.has_changes is True

    def test_case_insensitive_address_comparison(self) -> None:
        """Addresses differing only in case should be considered unchanged."""
        existing = {
            "0x1234": V2PositionData(
                pair_address="0x1234",
                token0="0xAAA",  # Uppercase
                token1="0xBBB",
                token0_symbol="AAA",
                token1_symbol="BBB",
                token0_decimals=18,
                token1_decimals=6,
            )
        }
        new = {
            "0x1234": V2PositionData(
                pair_address="0x1234",
                token0="0xaaa",  # Lowercase
                token1="0xbbb",
                token0_symbol="AAA",
                token1_symbol="BBB",
                token0_decimals=18,
                token1_decimals=6,
            )
        }

        result = compare_v2_positions(existing, new)

        assert result.total_unchanged == 1
        assert result.total_changed == 0
        assert result.has_changes is False


class TestCompareV3Pools:
    """Test compare_v3_pools function."""

    def test_new_pool_detected(self) -> None:
        """New pool appears in result.new."""
        existing: dict[str, V3PoolData] = {}
        new = {
            "0x1234": V3PoolData(
                chain_id=1,
                address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                fee=3000,
                tick_spacing=60,
                factory="0xfff",
                token0_symbol="AAA",
                token1_symbol="BBB",
            )
        }

        result = compare_v3_pools(existing, new)

        assert result.total_new == 1
        assert "0x1234" in result.new
        assert result.new["0x1234"].fee == 3000
        assert result.has_changes is True

    def test_unchanged_pool_detected(self) -> None:
        """Identical pool in result.unchanged."""
        pool = V3PoolData(
            chain_id=1,
            address="0x1234",
            token0="0xaaa",
            token1="0xbbb",
            fee=3000,
            tick_spacing=60,
            factory="0xfff",
            token0_symbol="AAA",
            token1_symbol="BBB",
        )
        existing = {"0x1234": pool}
        new = {
            "0x1234": V3PoolData(
                chain_id=1,
                address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                fee=3000,
                tick_spacing=60,
                factory="0xfff",
                token0_symbol="AAA",
                token1_symbol="BBB",
            )
        }

        result = compare_v3_pools(existing, new)

        assert result.total_unchanged == 1
        assert "0x1234" in result.unchanged
        assert result.has_changes is False

    def test_changed_fee_detected(self) -> None:
        """Changed fee detected in result.changed."""
        existing = {
            "0x1234": V3PoolData(
                chain_id=1,
                address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                fee=3000,
                tick_spacing=60,
                factory="0xfff",
                token0_symbol="AAA",
                token1_symbol="BBB",
            )
        }
        new = {
            "0x1234": V3PoolData(
                chain_id=1,
                address="0x1234",
                token0="0xaaa",
                token1="0xbbb",
                fee=500,  # Changed fee
                tick_spacing=60,
                factory="0xfff",
                token0_symbol="AAA",
                token1_symbol="BBB",
            )
        }

        result = compare_v3_pools(existing, new)

        assert result.total_changed == 1
        assert "0x1234" in result.changed
        assert len(result.changed["0x1234"].changes) == 1
        assert result.changed["0x1234"].changes[0].field_name == "fee"
        assert result.changed["0x1234"].changes[0].old_value == 3000
        assert result.changed["0x1234"].changes[0].new_value == 500
        assert result.has_changes is True


class TestCompareDiscoveredTokens:
    """Test compare_discovered_tokens function."""

    def test_new_token_detected(self) -> None:
        """New token in result.new."""
        existing: dict[str, DiscoveredTokenData] = {}
        new = {
            "0x1234": DiscoveredTokenData(
                address="0x1234",
                symbol="TEST",
                decimals=18,
                name="Test Token",
                discovered_from="v3_pool",
            )
        }

        result = compare_discovered_tokens(existing, new)

        assert result.total_new == 1
        assert "0x1234" in result.new
        assert result.new["0x1234"].symbol == "TEST"
        assert result.has_changes is True

    def test_changed_symbol_detected(self) -> None:
        """Changed symbol in result.changed."""
        existing = {
            "0x1234": DiscoveredTokenData(
                address="0x1234",
                symbol="OLD",
                decimals=18,
                name="Test Token",
                discovered_from="v3_pool",
            )
        }
        new = {
            "0x1234": DiscoveredTokenData(
                address="0x1234",
                symbol="NEW",  # Changed symbol
                decimals=18,
                name="Test Token",
                discovered_from="v3_pool",
            )
        }

        result = compare_discovered_tokens(existing, new)

        assert result.total_changed == 1
        assert "0x1234" in result.changed
        assert len(result.changed["0x1234"].changes) == 1
        assert result.changed["0x1234"].changes[0].field_name == "symbol"
        assert result.changed["0x1234"].changes[0].old_value == "OLD"
        assert result.changed["0x1234"].changes[0].new_value == "NEW"
        assert result.has_changes is True

    def test_unchanged_token_detected(self) -> None:
        """Identical token in result.unchanged."""
        token = DiscoveredTokenData(
            address="0x1234",
            symbol="TEST",
            decimals=18,
            name="Test Token",
            discovered_from="v3_pool",
        )
        existing = {"0x1234": token}
        new = {
            "0x1234": DiscoveredTokenData(
                address="0x1234",
                symbol="TEST",
                decimals=18,
                name="Test Token",
                discovered_from="v3_pool",
            )
        }

        result = compare_discovered_tokens(existing, new)

        assert result.total_unchanged == 1
        assert "0x1234" in result.unchanged
        assert result.has_changes is False


class TestCompareRoutes:
    """Test compare_routes function."""

    def test_new_route_detected(self) -> None:
        """New route in result.new."""
        existing: dict[str, RouteData] = {}
        new = {
            "route1": RouteData(
                token_address="0x1234",
                target_address="0x5678",
                path=["0x1234", "0xaaaa", "0x5678"],
                fee_tiers=[3000, 500],
                is_v3=True,
            )
        }

        result = compare_routes(existing, new)

        assert result.total_new == 1
        assert "route1" in result.new
        assert result.new["route1"].is_v3 is True
        assert result.has_changes is True

    def test_changed_path_detected(self) -> None:
        """Changed path in result.changed."""
        existing = {
            "route1": RouteData(
                token_address="0x1234",
                target_address="0x5678",
                path=["0x1234", "0xaaaa", "0x5678"],
                fee_tiers=[3000, 500],
                is_v3=True,
            )
        }
        new = {
            "route1": RouteData(
                token_address="0x1234",
                target_address="0x5678",
                path=["0x1234", "0xbbbb", "0x5678"],  # Changed path
                fee_tiers=[3000, 500],
                is_v3=True,
            )
        }

        result = compare_routes(existing, new)

        assert result.total_changed == 1
        assert "route1" in result.changed
        assert len(result.changed["route1"].changes) == 1
        assert result.changed["route1"].changes[0].field_name == "path"
        assert result.has_changes is True

    def test_unchanged_route_detected(self) -> None:
        """Identical route in result.unchanged."""
        route = RouteData(
            token_address="0x1234",
            target_address="0x5678",
            path=["0x1234", "0xaaaa", "0x5678"],
            fee_tiers=[3000, 500],
            is_v3=True,
        )
        existing = {"route1": route}
        new = {
            "route1": RouteData(
                token_address="0x1234",
                target_address="0x5678",
                path=["0x1234", "0xaaaa", "0x5678"],
                fee_tiers=[3000, 500],
                is_v3=True,
            )
        }

        result = compare_routes(existing, new)

        assert result.total_unchanged == 1
        assert "route1" in result.unchanged
        assert result.has_changes is False
