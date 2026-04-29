"""Database diff module for comparing and displaying changes."""

import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable, Generic, TypeVar

from offchain_lib.logging import get_logger

if TYPE_CHECKING:
    from offchain_lib.cache.static import (
        DiscoveredTokenData,
        RouteData,
        V2PositionData,
        V3PoolData,
    )

_logger = get_logger()

__all__ = [
    "DiffResult",
    "FieldChange",
    "ItemChange",
    "DiffDisplay",
    "Colors",
    "ITEM_FORMATTERS",
    "compare_v2_positions",
    "compare_v3_pools",
    "compare_discovered_tokens",
    "compare_routes",
]


T = TypeVar("T")


@dataclass
class FieldChange:
    """Represents a change to a single field."""

    field_name: str
    old_value: Any
    new_value: Any


@dataclass
class ItemChange(Generic[T]):
    """Represents a changed item with its field-level changes."""

    key: str
    old_item: T
    new_item: T
    changes: list[FieldChange] = field(default_factory=list)


@dataclass
class DiffResult(Generic[T]):
    """Result of comparing new data against existing database data."""

    new: dict[str, T] = field(default_factory=dict)
    removed: dict[str, T] = field(default_factory=dict)
    changed: dict[str, ItemChange[T]] = field(default_factory=dict)
    unchanged: dict[str, T] = field(default_factory=dict)
    data_type: str = "items"

    @property
    def has_changes(self) -> bool:
        """Check if there are any changes."""
        return bool(self.new or self.removed or self.changed)

    @property
    def total_new(self) -> int:
        """Total number of new items."""
        return len(self.new)

    @property
    def total_removed(self) -> int:
        """Total number of removed items."""
        return len(self.removed)

    @property
    def total_changed(self) -> int:
        """Total number of changed items."""
        return len(self.changed)

    @property
    def total_unchanged(self) -> int:
        """Total number of unchanged items."""
        return len(self.unchanged)


class Colors:
    """ANSI color codes for terminal output."""

    RESET = "\033[0m"
    GREEN = "\033[32m"
    RED = "\033[31m"
    YELLOW = "\033[33m"
    CYAN = "\033[36m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_YELLOW = "\033[93m"

    @classmethod
    def green(cls, text: str) -> str:
        """Wrap text in green color."""
        return f"{cls.GREEN}{text}{cls.RESET}"

    @classmethod
    def red(cls, text: str) -> str:
        """Wrap text in red color."""
        return f"{cls.RED}{text}{cls.RESET}"

    @classmethod
    def yellow(cls, text: str) -> str:
        """Wrap text in yellow color."""
        return f"{cls.YELLOW}{text}{cls.RESET}"

    @classmethod
    def cyan(cls, text: str) -> str:
        """Wrap text in cyan color."""
        return f"{cls.CYAN}{text}{cls.RESET}"

    @classmethod
    def bold(cls, text: str) -> str:
        """Wrap text in bold."""
        return f"{cls.BOLD}{text}{cls.RESET}"

    @classmethod
    def dim(cls, text: str) -> str:
        """Wrap text in dim color."""
        return f"{cls.DIM}{text}{cls.RESET}"


def format_v2_position(key: str, item: "V2PositionData") -> str:
    """Format V2 position data for display."""
    parts = [f"pair={item.pair_address}"]
    if item.token0_symbol and item.token1_symbol:
        parts.append(f"{item.token0_symbol}/{item.token1_symbol}")
    else:
        parts.append(f"{item.token0}/{item.token1}")
    if item.token0_decimals is not None and item.token1_decimals is not None:
        parts.append(f"decimals=({item.token0_decimals},{item.token1_decimals})")
    return " ".join(parts)


def format_v3_pool(key: str, item: "V3PoolData") -> str:
    """Format V3 pool data for display."""
    parts = [f"pool={item.address}"]
    if item.token0_symbol and item.token1_symbol:
        parts.append(f"{item.token0_symbol}/{item.token1_symbol}")
    else:
        parts.append(f"{item.token0}/{item.token1}")
    parts.append(f"fee={item.fee}")
    parts.append(f"tick_spacing={item.tick_spacing}")
    parts.append(f"factory={item.factory}")
    return " ".join(parts)


def format_discovered_token(key: str, item: "DiscoveredTokenData") -> str:
    """Format discovered token data for display."""
    parts = [f"address={item.address}"]
    if item.symbol:
        parts.append(f"symbol={item.symbol}")
    if item.decimals is not None:
        parts.append(f"decimals={item.decimals}")
    if item.name:
        parts.append(f"name={item.name}")
    if item.discovered_from:
        parts.append(f"from={item.discovered_from}")
    return " ".join(parts)


def format_route(key: str, item: "RouteData") -> str:
    """Format route data for display."""
    route_type = "V3" if item.is_v3 else "V2"
    path_str = " -> ".join(item.path)
    parts = [f"{route_type}: {item.token_address} -> {item.target_address}"]
    parts.append(f"path=[{path_str}]")
    if item.fee_tiers:
        parts.append(f"fees={item.fee_tiers}")
    return " ".join(parts)


def _default_formatter(key: str, item: Any) -> str:
    """Default formatter for items."""
    return f"{key}: {item}"


ItemFormatter = Callable[[str, Any], str]


ITEM_FORMATTERS: dict[str, ItemFormatter] = {
    "v2_positions": format_v2_position,
    "v3_pools": format_v3_pool,
    "discovered_tokens": format_discovered_token,
    "routes": format_route,
}


# Field comparison metadata - defines which fields to compare and if they are addresses
# Format: list of (field_name, is_address_field)
# Using tuples instead of creating them per-call for better performance

_V2_POSITION_FIELDS: tuple[tuple[str, bool], ...] = (
    ("token0", True),
    ("token1", True),
    ("token0_symbol", False),
    ("token1_symbol", False),
    ("token0_decimals", False),
    ("token1_decimals", False),
)

_V3_POOL_FIELDS: tuple[tuple[str, bool], ...] = (
    ("token0", True),
    ("token1", True),
    ("fee", False),
    ("tick_spacing", False),
    ("factory", True),
    ("token0_symbol", False),
    ("token1_symbol", False),
)

_DISCOVERED_TOKEN_FIELDS: tuple[tuple[str, bool], ...] = (
    ("symbol", False),
    ("decimals", False),
    ("name", False),
    ("discovered_from", False),
)

_ROUTE_FIELDS: tuple[tuple[str, bool], ...] = (
    ("target_address", True),
    ("path", False),
    ("fee_tiers", False),
    ("is_v3", False),
)


def _compare_fields(
    old: Any,
    new: Any,
    field_specs: tuple[tuple[str, bool], ...],
) -> list[FieldChange]:
    """Generic field comparison using pre-defined field specs.

    Uses getattr with field specs to avoid creating intermediate tuples per call.
    Address fields are compared case-insensitively.
    """
    changes: list[FieldChange] = []
    for field_name, is_address in field_specs:
        old_val = getattr(old, field_name)
        new_val = getattr(new, field_name)

        # Fast path: identical values (covers None == None, same ints, same strings)
        if old_val == new_val:
            continue

        # Address normalization: both must be non-None strings
        if is_address and old_val is not None and new_val is not None:
            if old_val.lower() == new_val.lower():
                continue

        changes.append(FieldChange(field_name, old_val, new_val))

    return changes


# Main comparison functions


def _compare_dicts(
    existing: dict[str, T],
    new: dict[str, T],
    field_specs: tuple[tuple[str, bool], ...],
    data_type: str,
) -> DiffResult[T]:
    """Generic dict comparison with logging and optimizations."""
    time_start = time.perf_counter()
    existing_count = len(existing)
    new_count = len(new)

    _logger.debug(
        "diff [%s] starting: existing=%d, new=%d",
        data_type,
        existing_count,
        new_count,
    )

    result: DiffResult[T] = DiffResult(data_type=data_type)

    # Use dict views directly - more efficient than creating sets for small diffs
    existing_keys = existing.keys()
    new_keys_set = set(new.keys())

    time_setup = time.perf_counter()

    # Process all existing keys in one pass
    common_count = 0
    for key in existing_keys:
        if key in new_keys_set:
            # Key exists in both - check for changes
            common_count += 1
            old_item = existing[key]
            new_item = new[key]
            changes = _compare_fields(old_item, new_item, field_specs)
            if changes:
                result.changed[key] = ItemChange(
                    key=key,
                    old_item=old_item,
                    new_item=new_item,
                    changes=changes,
                )
            else:
                result.unchanged[key] = new_item
        else:
            # Key only in existing - removed
            result.removed[key] = existing[key]

    time_existing = time.perf_counter()

    # Find new items (in new but not in existing)
    existing_keys_set = set(existing_keys)
    for key in new_keys_set:
        if key not in existing_keys_set:
            result.new[key] = new[key]

    time_end = time.perf_counter()

    duration_total_ms = (time_end - time_start) * 1000
    duration_setup_ms = (time_setup - time_start) * 1000
    duration_existing_ms = (time_existing - time_setup) * 1000
    duration_new_ms = (time_end - time_existing) * 1000

    _logger.debug(
        "diff [%s] complete: total=%.2fms (setup=%.2fms, compare=%d items in %.2fms, new_scan=%.2fms) "
        "| results: new=%d, removed=%d, changed=%d, unchanged=%d",
        data_type,
        duration_total_ms,
        duration_setup_ms,
        common_count,
        duration_existing_ms,
        duration_new_ms,
        len(result.new),
        len(result.removed),
        len(result.changed),
        len(result.unchanged),
    )

    # Warn if diff is taking too long
    if duration_total_ms > 100:
        _logger.warning(
            "diff [%s] slow: %.2fms for %d existing + %d new items",
            data_type,
            duration_total_ms,
            existing_count,
            new_count,
        )

    return result


def compare_v2_positions(
    existing: dict[str, "V2PositionData"], new: dict[str, "V2PositionData"]
) -> DiffResult["V2PositionData"]:
    """Compare V2 position items."""
    return _compare_dicts(existing, new, _V2_POSITION_FIELDS, "v2_positions")


def compare_v3_pools(
    existing: dict[str, "V3PoolData"], new: dict[str, "V3PoolData"]
) -> DiffResult["V3PoolData"]:
    """Compare V3 pool items."""
    return _compare_dicts(existing, new, _V3_POOL_FIELDS, "v3_pools")


def compare_discovered_tokens(
    existing: dict[str, "DiscoveredTokenData"], new: dict[str, "DiscoveredTokenData"]
) -> DiffResult["DiscoveredTokenData"]:
    """Compare discovered token items."""
    return _compare_dicts(existing, new, _DISCOVERED_TOKEN_FIELDS, "discovered_tokens")


def compare_routes(
    existing: dict[str, "RouteData"], new: dict[str, "RouteData"]
) -> DiffResult["RouteData"]:
    """Compare route items."""
    return _compare_dicts(existing, new, _ROUTE_FIELDS, "routes")


class DiffDisplay:
    """Display formatted diff results."""

    MAX_ITEMS_TO_SHOW = 20

    def __init__(self, use_colors: bool = True) -> None:
        self.use_colors = use_colors

    def _color(self, text: str, color_func: Callable[[str], str]) -> str:
        """Apply color if enabled."""
        if self.use_colors:
            return color_func(text)
        return text

    def format_summary(self, diff: DiffResult) -> str:
        """Format summary line."""
        parts = []
        if diff.total_new > 0:
            parts.append(f"{diff.total_new} new")
        if diff.total_removed > 0:
            parts.append(f"{diff.total_removed} removed")
        if diff.total_changed > 0:
            parts.append(f"{diff.total_changed} changed")
        parts.append(f"{diff.total_unchanged} unchanged")
        return ", ".join(parts)

    def format_header(self, title: str) -> str:
        """Format section header."""
        line = "=" * 80
        return f"\n{self._color(line, Colors.bold)}\n{self._color(title, Colors.bold)}\n{self._color(line, Colors.bold)}"

    def format_subheader(self, title: str) -> str:
        """Format subsection header."""
        line = "-" * 80
        return f"\n{self._color(title, Colors.cyan)}\n{self._color(line, Colors.dim)}"

    def format_new_items(
        self, diff: DiffResult, formatter: ItemFormatter | None = None
    ) -> str:
        """Format new items section."""
        if not diff.new:
            return ""

        if formatter is None:
            formatter = ITEM_FORMATTERS.get(diff.data_type, _default_formatter)

        lines = [self.format_subheader(f"New {diff.data_type} ({diff.total_new})")]

        items_to_show = list(diff.new.items())[: self.MAX_ITEMS_TO_SHOW]
        for key, item in items_to_show:
            formatted = formatter(key, item)
            lines.append(self._color(f"+ {formatted}", Colors.green))

        if diff.total_new > self.MAX_ITEMS_TO_SHOW:
            remaining = diff.total_new - self.MAX_ITEMS_TO_SHOW
            lines.append(self._color(f"... and {remaining} more new items", Colors.dim))

        return "\n".join(lines)

    def format_removed_items(
        self, diff: DiffResult, formatter: ItemFormatter | None = None
    ) -> str:
        """Format removed items section."""
        if not diff.removed:
            return ""

        if formatter is None:
            formatter = ITEM_FORMATTERS.get(diff.data_type, _default_formatter)

        lines = [
            self.format_subheader(f"Removed {diff.data_type} ({diff.total_removed})")
        ]

        items_to_show = list(diff.removed.items())[: self.MAX_ITEMS_TO_SHOW]
        for key, item in items_to_show:
            formatted = formatter(key, item)
            lines.append(self._color(f"- {formatted}", Colors.red))

        if diff.total_removed > self.MAX_ITEMS_TO_SHOW:
            remaining = diff.total_removed - self.MAX_ITEMS_TO_SHOW
            lines.append(
                self._color(f"... and {remaining} more removed items", Colors.dim)
            )

        return "\n".join(lines)

    def format_changed_items(
        self, diff: DiffResult, formatter: ItemFormatter | None = None
    ) -> str:
        """Format changed items section."""
        if not diff.changed:
            return ""

        if formatter is None:
            formatter = ITEM_FORMATTERS.get(diff.data_type, _default_formatter)

        lines = [
            self.format_subheader(f"Changed {diff.data_type} ({diff.total_changed})")
        ]

        items_to_show = list(diff.changed.items())[: self.MAX_ITEMS_TO_SHOW]
        for key, item_change in items_to_show:
            formatted = formatter(key, item_change.new_item)
            lines.append(self._color(f"~ {formatted}", Colors.yellow))

            for field_change in item_change.changes:
                old_val = field_change.old_value
                new_val = field_change.new_value
                lines.append(
                    self._color(
                        f"    {field_change.field_name}: {old_val} -> {new_val}",
                        Colors.dim,
                    )
                )

        if diff.total_changed > self.MAX_ITEMS_TO_SHOW:
            remaining = diff.total_changed - self.MAX_ITEMS_TO_SHOW
            lines.append(
                self._color(f"... and {remaining} more changed items", Colors.dim)
            )

        return "\n".join(lines)

    def format_full_report(
        self, diff: DiffResult, formatter: ItemFormatter | None = None
    ) -> str:
        """Format complete diff report."""
        lines = [
            self.format_header(f"Diff Report: {diff.data_type}"),
            self.format_summary(diff),
        ]

        new_section = self.format_new_items(diff, formatter)
        if new_section:
            lines.append(new_section)

        removed_section = self.format_removed_items(diff, formatter)
        if removed_section:
            lines.append(removed_section)

        changed_section = self.format_changed_items(diff, formatter)
        if changed_section:
            lines.append(changed_section)

        return "\n".join(lines)
