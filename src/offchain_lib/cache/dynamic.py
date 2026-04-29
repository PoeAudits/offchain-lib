"""Dynamic cache operations with TTL support."""

import sqlite3
import time

from offchain_lib.logging import get_logger

__all__ = ["DynamicCache"]


class DynamicCache:
    """Dynamic cache for data that expires after a TTL."""

    def __init__(self, connection: sqlite3.Connection, ttl_seconds: int = 300) -> None:
        self._conn = connection
        self._ttl_seconds = ttl_seconds

    def get(self, cache_key: str) -> bytes | None:
        """Get cached data if not expired."""
        now = int(time.time())
        cursor = self._conn.execute(
            "SELECT data FROM dynamic_cache WHERE cache_key = ? AND expires_at > ?",
            (cache_key, now),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return row["data"]

    def set(self, cache_key: str, data: bytes, ttl_seconds: int | None = None) -> None:
        """Store data with TTL."""
        ttl = ttl_seconds if ttl_seconds is not None else self._ttl_seconds
        expires_at = int(time.time()) + ttl
        self._conn.execute(
            "INSERT OR REPLACE INTO dynamic_cache (cache_key, data, expires_at) VALUES (?, ?, ?)",
            (cache_key, data, expires_at),
        )
        self._conn.commit()

    def set_many(
        self, items: list[tuple[str, bytes]], ttl_seconds: int | None = None
    ) -> None:
        """Store multiple items with TTL in a single transaction."""
        if not items:
            return

        ttl = ttl_seconds if ttl_seconds is not None else self._ttl_seconds
        expires_at = int(time.time()) + ttl

        self._conn.executemany(
            "INSERT OR REPLACE INTO dynamic_cache (cache_key, data, expires_at) VALUES (?, ?, ?)",
            [(key, data, expires_at) for key, data in items],
        )
        self._conn.commit()

    def delete(self, cache_key: str) -> None:
        """Delete a cache entry."""
        self._conn.execute(
            "DELETE FROM dynamic_cache WHERE cache_key = ?", (cache_key,)
        )
        self._conn.commit()

    def cleanup_expired(self) -> int:
        """Remove expired entries, return count deleted."""
        logger = get_logger()
        now = int(time.time())

        # Count entries before cleanup
        cursor = self._conn.execute("SELECT COUNT(*) FROM dynamic_cache")
        count_before = cursor.fetchone()[0]

        cursor = self._conn.execute(
            "DELETE FROM dynamic_cache WHERE expires_at <= ?", (now,)
        )
        self._conn.commit()

        deleted = cursor.rowcount
        if deleted > 0:
            logger.info(
                "Dynamic cache cleanup: removed %d expired entries (%d remaining)",
                deleted,
                count_before - deleted,
            )

        return deleted
