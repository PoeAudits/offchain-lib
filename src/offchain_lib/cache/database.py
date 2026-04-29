"""Database connection management with XDG path handling."""

import os
import sqlite3
from pathlib import Path
from typing import Self

from offchain_lib.cache.schema import SCHEMA, apply_migrations
from offchain_lib.logging import get_logger

__all__ = ["CacheDatabase"]


def _get_xdg_cache_path() -> Path:
    """Get XDG cache directory path."""
    xdg_cache = os.environ.get("XDG_CACHE_HOME")
    if xdg_cache:
        return Path(xdg_cache) / "offchain-lib"
    return Path.home() / ".cache" / "offchain-lib"


class CacheDatabase:
    """SQLite database connection manager."""

    def __init__(self, db_path: Path | None = None) -> None:
        if db_path is None:
            db_path = _get_xdg_cache_path() / "cache.db"
        self._db_path = db_path
        self._connection: sqlite3.Connection | None = None

    @property
    def path(self) -> Path:
        return self._db_path

    def connect(self) -> sqlite3.Connection:
        """Connect to database, creating it if needed."""
        logger = get_logger()

        if self._connection is not None:
            return self._connection

        is_new_db = not self._db_path.exists()

        self._db_path.parent.mkdir(parents=True, exist_ok=True)

        if is_new_db:
            logger.info("Creating new cache database: %s", self._db_path)
        else:
            logger.debug("Connecting to cache database: %s", self._db_path)

        self._connection = sqlite3.connect(self._db_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._connection.executescript(SCHEMA)
        apply_migrations(self._connection)

        # Log statistics for existing database
        if not is_new_db:
            stats = self.get_stats()
            size_mb = stats.get("db_size_bytes", 0) / (1024 * 1024)
            logger.info(
                "Cache database loaded: %.1f MB (%d tokens, %d pairs, %d pools)",
                size_mb,
                stats.get("tokens_count", 0),
                stats.get("v2_pairs_count", 0),
                stats.get("v3_pools_count", 0),
            )

            # Warn if database is large
            if size_mb > 500:
                logger.warning(
                    "Cache database is large (%.1f MB). Consider cleanup or optimization.",
                    size_mb,
                )
        else:
            logger.debug("Cache database connected and initialized")

        return self._connection

    def get_stats(self) -> dict[str, int]:
        """Get cache database statistics."""
        if self._connection is None:
            return {}

        cursor = self._connection.cursor()

        # Get table counts
        stats: dict[str, int] = {}
        tables = ["tokens", "v2_pairs", "v3_pools", "dynamic_cache", "price_cache"]
        for table in tables:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                stats[f"{table}_count"] = cursor.fetchone()[0]
            except Exception:
                stats[f"{table}_count"] = 0

        # Get database file size
        if self._db_path.exists():
            stats["db_size_bytes"] = self._db_path.stat().st_size
        else:
            stats["db_size_bytes"] = 0

        return stats

    def close(self) -> None:
        """Close the database connection."""
        logger = get_logger()

        if self._connection is not None:
            self._connection.close()
            self._connection = None
            logger.debug("Cache database connection closed")

    def __enter__(self) -> Self:
        self.connect()
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.close()
