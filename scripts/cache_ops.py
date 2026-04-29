#!/usr/bin/env python3
"""Cache database operations script.

Usage:
    uv run python scripts/cache_ops.py list
    uv run python scripts/cache_ops.py clear <table>
    uv run python scripts/cache_ops.py clear-all [--yes]
    uv run python scripts/cache_ops.py stats
"""

import argparse
import sys

from offchain_lib.cache.database import CacheDatabase

KNOWN_TABLES = [
    "tokens",
    "v2_pairs",
    "v3_pools",
    "v2_positions",
    "discovered_tokens",
    "routing_graph",
    "dynamic_cache",
    "prices",
    "source_reliability",
]


def get_table_counts(db: CacheDatabase) -> dict[str, int]:
    """Get row counts for all known tables."""
    conn = db.connect()
    counts = {}
    for table in KNOWN_TABLES:
        cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
        counts[table] = cursor.fetchone()[0]
    return counts


def cmd_list(db: CacheDatabase) -> None:
    """List all tables with row counts."""
    counts = get_table_counts(db)
    print("Cache tables:")
    print()
    for table, count in counts.items():
        print(f"  {table:20s} {count:>8d} rows")
    print()
    total = sum(counts.values())
    print(f"  {'Total':20s} {total:>8d} rows")


def cmd_clear(db: CacheDatabase, table: str) -> None:
    """Clear a specific table."""
    if table not in KNOWN_TABLES:
        print(f"Error: Unknown table '{table}'")
        print(f"Known tables: {', '.join(KNOWN_TABLES)}")
        sys.exit(1)

    conn = db.connect()
    cursor = conn.execute(f"DELETE FROM {table}")  # noqa: S608
    conn.commit()
    deleted = cursor.rowcount
    print(f"Cleared {deleted} rows from '{table}'")


def cmd_clear_all(db: CacheDatabase, skip_confirm: bool = False) -> None:
    """Clear all tables."""
    if not skip_confirm:
        print("This will clear ALL data from the cache database.")
        response = input("Are you sure? [y/N] ")
        if response.lower() != "y":
            print("Aborted.")
            sys.exit(0)

    conn = db.connect()
    total_deleted = 0
    print("Clearing all tables:")
    for table in KNOWN_TABLES:
        cursor = conn.execute(f"DELETE FROM {table}")  # noqa: S608
        deleted = cursor.rowcount
        total_deleted += deleted
        print(f"  {table:20s} {deleted:>8d} rows deleted")
    conn.commit()
    print()
    print(f"Total: {total_deleted} rows deleted")


def cmd_stats(db: CacheDatabase) -> None:
    """Show database statistics."""
    counts = get_table_counts(db)
    path = db.path

    print("Cache database statistics:")
    print()
    print(f"  Path: {path}")

    if path.exists():
        size_bytes = path.stat().st_size
        if size_bytes < 1024:
            size_str = f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            size_str = f"{size_bytes / 1024:.1f} KB"
        else:
            size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
        print(f"  Size: {size_str}")
    else:
        print("  Size: (database not created yet)")

    print()
    print("  Table row counts:")
    for table, count in counts.items():
        print(f"    {table:20s} {count:>8d}")
    print()
    print(f"    {'Total':20s} {sum(counts.values()):>8d}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cache database operations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s list                 List tables with row counts
  %(prog)s clear tokens         Clear the tokens table
  %(prog)s clear-all            Clear all tables (interactive)
  %(prog)s clear-all --yes      Clear all tables (no confirmation)
  %(prog)s stats                Show database statistics
""",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # list
    subparsers.add_parser("list", help="List all tables with row counts")

    # clear
    clear_parser = subparsers.add_parser("clear", help="Clear a specific table")
    clear_parser.add_argument(
        "table",
        choices=KNOWN_TABLES,
        help="Table to clear",
    )

    # clear-all
    clear_all_parser = subparsers.add_parser("clear-all", help="Clear all tables")
    clear_all_parser.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Skip confirmation prompt",
    )

    # stats
    subparsers.add_parser("stats", help="Show database statistics")

    args = parser.parse_args()

    db = CacheDatabase()

    if args.command == "list":
        cmd_list(db)
    elif args.command == "clear":
        cmd_clear(db, args.table)
    elif args.command == "clear-all":
        cmd_clear_all(db, skip_confirm=args.yes)
    elif args.command == "stats":
        cmd_stats(db)


if __name__ == "__main__":
    main()
