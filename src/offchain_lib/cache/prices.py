"""Price-specific cache logic and source reliability tracking."""

import sqlite3
import time
from dataclasses import dataclass

__all__ = ["PriceCache", "PriceEntry", "SourceReliability"]


@dataclass
class PriceEntry:
    """A cached price entry."""

    chain_id: int
    token_address: str
    price_usd: float
    source: str
    block_number: int | None
    timestamp: int


@dataclass
class SourceReliability:
    """Source reliability metrics."""

    source: str
    success_count: int
    failure_count: int
    total_latency_ms: int
    last_success: int | None
    last_failure: int | None

    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        total = self.success_count + self.failure_count
        if total == 0:
            return 0.0
        return self.success_count / total

    @property
    def avg_latency_ms(self) -> float:
        """Calculate average latency in milliseconds."""
        if self.success_count == 0:
            return 0.0
        return self.total_latency_ms / self.success_count


class PriceCache:
    """Price cache with source reliability tracking."""

    def __init__(self, connection: sqlite3.Connection, ttl_seconds: int = 60) -> None:
        self._conn = connection
        self._ttl_seconds = ttl_seconds

    def get_price(self, chain_id: int, token_address: str) -> PriceEntry | None:
        """Get most recent non-expired price for token."""
        now = int(time.time())
        cursor = self._conn.execute(
            """SELECT chain_id, token_address, price_usd, source, block_number, timestamp
               FROM prices
               WHERE chain_id = ? AND token_address = ? AND expires_at > ?
               ORDER BY timestamp DESC
               LIMIT 1""",
            (chain_id, token_address.lower(), now),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return PriceEntry(
            chain_id=row["chain_id"],
            token_address=row["token_address"],
            price_usd=row["price_usd"],
            source=row["source"],
            block_number=row["block_number"],
            timestamp=row["timestamp"],
        )

    def get_prices_all_sources(
        self, chain_id: int, token_address: str
    ) -> list[PriceEntry]:
        """Get non-expired prices from all sources for a token."""
        now = int(time.time())
        cursor = self._conn.execute(
            """SELECT chain_id, token_address, price_usd, source, block_number, timestamp
               FROM prices
               WHERE chain_id = ? AND token_address = ? AND expires_at > ?
               ORDER BY timestamp DESC""",
            (chain_id, token_address.lower(), now),
        )
        return [
            PriceEntry(
                chain_id=row["chain_id"],
                token_address=row["token_address"],
                price_usd=row["price_usd"],
                source=row["source"],
                block_number=row["block_number"],
                timestamp=row["timestamp"],
            )
            for row in cursor.fetchall()
        ]

    def set_price(
        self,
        chain_id: int,
        token_address: str,
        price_usd: float,
        source: str,
        block_number: int | None = None,
        ttl_seconds: int | None = None,
    ) -> None:
        """Store a price entry."""
        now = int(time.time())
        ttl = ttl_seconds if ttl_seconds is not None else self._ttl_seconds
        expires_at = now + ttl
        self._conn.execute(
            """INSERT OR REPLACE INTO prices
               (chain_id, token_address, price_usd, source, block_number, timestamp, expires_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                chain_id,
                token_address.lower(),
                price_usd,
                source,
                block_number,
                now,
                expires_at,
            ),
        )
        self._conn.commit()

    def set_prices_many(
        self,
        prices: list[tuple[int, str, float, str, int | None]],
        ttl_seconds: int | None = None,
    ) -> None:
        """Store multiple price entries in a single transaction.

        Each tuple should be: (chain_id, token_address, price_usd, source, block_number)
        """
        if not prices:
            return

        now = int(time.time())
        ttl = ttl_seconds if ttl_seconds is not None else self._ttl_seconds
        expires_at = now + ttl

        self._conn.executemany(
            """INSERT OR REPLACE INTO prices
               (chain_id, token_address, price_usd, source, block_number, timestamp, expires_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    chain_id,
                    token_address.lower(),
                    price_usd,
                    source,
                    block_number,
                    now,
                    expires_at,
                )
                for chain_id, token_address, price_usd, source, block_number in prices
            ],
        )
        self._conn.commit()

    def record_success(self, source: str, latency_ms: int) -> None:
        """Record a successful price fetch."""
        now = int(time.time())
        self._conn.execute(
            """INSERT INTO source_reliability (source, success_count, total_latency_ms, last_success)
               VALUES (?, 1, ?, ?)
               ON CONFLICT(source) DO UPDATE SET
                   success_count = success_count + 1,
                   total_latency_ms = total_latency_ms + excluded.total_latency_ms,
                   last_success = excluded.last_success""",
            (source, latency_ms, now),
        )
        self._conn.commit()

    def record_failure(self, source: str) -> None:
        """Record a failed price fetch."""
        now = int(time.time())
        self._conn.execute(
            """INSERT INTO source_reliability (source, failure_count, last_failure)
               VALUES (?, 1, ?)
               ON CONFLICT(source) DO UPDATE SET
                   failure_count = failure_count + 1,
                   last_failure = excluded.last_failure""",
            (source, now),
        )
        self._conn.commit()

    def get_source_reliability(self, source: str) -> SourceReliability | None:
        """Get reliability metrics for a source."""
        cursor = self._conn.execute(
            """SELECT source, success_count, failure_count, total_latency_ms, last_success, last_failure
               FROM source_reliability WHERE source = ?""",
            (source,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return SourceReliability(
            source=row["source"],
            success_count=row["success_count"],
            failure_count=row["failure_count"],
            total_latency_ms=row["total_latency_ms"],
            last_success=row["last_success"],
            last_failure=row["last_failure"],
        )

    def cleanup_expired(self) -> int:
        """Remove expired price entries, return count deleted."""
        now = int(time.time())
        cursor = self._conn.execute("DELETE FROM prices WHERE expires_at <= ?", (now,))
        self._conn.commit()
        return cursor.rowcount
