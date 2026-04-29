"""Static cache operations for tokens, v2_pairs, and v3_pools."""

import json
import sqlite3
import time
from dataclasses import dataclass

from offchain_lib.cache.diff import (
    DiffResult,
    compare_discovered_tokens,
    compare_routes,
    compare_v2_positions,
    compare_v3_pools,
)
from offchain_lib.logging import get_logger

__all__ = [
    "StaticCache",
    "TokenData",
    "V2PairData",
    "V3PoolData",
    "V2PositionData",
    "DiscoveredTokenData",
    "RouteData",
]


@dataclass
class TokenData:
    """Token metadata."""

    chain_id: int
    address: str
    symbol: str
    name: str
    decimals: int


@dataclass
class V2PairData:
    """Uniswap V2 pair metadata."""

    chain_id: int
    address: str
    token0: str
    token1: str
    factory: str


@dataclass
class V3PoolData:
    """Uniswap V3 pool metadata."""

    chain_id: int
    address: str
    token0: str
    token1: str
    fee: int
    tick_spacing: int
    factory: str
    token0_symbol: str | None = None
    token1_symbol: str | None = None


@dataclass
class V2PositionData:
    """V2 LP position data."""

    pair_address: str
    token0: str
    token1: str
    token0_symbol: str | None = None
    token1_symbol: str | None = None
    token0_decimals: int | None = None
    token1_decimals: int | None = None


@dataclass
class DiscoveredTokenData:
    """Token discovered from pools."""

    address: str
    symbol: str | None = None
    decimals: int | None = None
    name: str | None = None
    discovered_from: str | None = None  # 'v3_pool', 'v2_position', etc.


@dataclass
class RouteData:
    """Swap route data."""

    token_address: str
    target_address: str
    path: list[str]  # List of token addresses in the route
    fee_tiers: list[int]  # Fee tiers for each hop (for V3) or empty for V2
    is_v3: bool


class StaticCache:
    """Static cache operations for immutable on-chain data."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection

    def commit(self) -> None:
        """Commit pending changes to the database."""
        self._conn.commit()

    def get_token(self, chain_id: int, address: str) -> TokenData | None:
        """Get token metadata from cache."""
        cursor = self._conn.execute(
            "SELECT chain_id, address, symbol, name, decimals FROM tokens WHERE chain_id = ? AND address = ?",
            (chain_id, address.lower()),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return TokenData(
            chain_id=row["chain_id"],
            address=row["address"],
            symbol=row["symbol"],
            name=row["name"],
            decimals=row["decimals"],
        )

    def set_token(self, token: TokenData, *, _no_commit: bool = False) -> None:
        """Store token metadata in cache."""
        self._conn.execute(
            "INSERT OR REPLACE INTO tokens (chain_id, address, symbol, name, decimals) VALUES (?, ?, ?, ?, ?)",
            (
                token.chain_id,
                token.address.lower(),
                token.symbol,
                token.name,
                token.decimals,
            ),
        )
        if not _no_commit:
            self._conn.commit()

    def get_v2_pair(self, chain_id: int, address: str) -> V2PairData | None:
        """Get V2 pair metadata from cache."""
        cursor = self._conn.execute(
            "SELECT chain_id, address, token0, token1, factory FROM v2_pairs WHERE chain_id = ? AND address = ?",
            (chain_id, address.lower()),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return V2PairData(
            chain_id=row["chain_id"],
            address=row["address"],
            token0=row["token0"],
            token1=row["token1"],
            factory=row["factory"],
        )

    def set_v2_pair(self, pair: V2PairData, *, _no_commit: bool = False) -> None:
        """Store V2 pair metadata in cache."""
        self._conn.execute(
            "INSERT OR REPLACE INTO v2_pairs (chain_id, address, token0, token1, factory) VALUES (?, ?, ?, ?, ?)",
            (
                pair.chain_id,
                pair.address.lower(),
                pair.token0.lower(),
                pair.token1.lower(),
                pair.factory.lower(),
            ),
        )
        if not _no_commit:
            self._conn.commit()

    def get_v3_pool(self, chain_id: int, address: str) -> V3PoolData | None:
        """Get V3 pool metadata from cache."""
        cursor = self._conn.execute(
            "SELECT chain_id, address, token0, token1, fee, tick_spacing, factory, token0_symbol, token1_symbol FROM v3_pools WHERE chain_id = ? AND address = ?",
            (chain_id, address.lower()),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return V3PoolData(
            chain_id=row["chain_id"],
            address=row["address"],
            token0=row["token0"],
            token1=row["token1"],
            fee=row["fee"],
            tick_spacing=row["tick_spacing"],
            factory=row["factory"],
            token0_symbol=row["token0_symbol"],
            token1_symbol=row["token1_symbol"],
        )

    def set_v3_pool(self, pool: V3PoolData, *, _no_commit: bool = False) -> None:
        """Store V3 pool metadata in cache."""
        self._conn.execute(
            "INSERT OR REPLACE INTO v3_pools (chain_id, address, token0, token1, fee, tick_spacing, factory, token0_symbol, token1_symbol) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                pool.chain_id,
                pool.address.lower(),
                pool.token0.lower(),
                pool.token1.lower(),
                pool.fee,
                pool.tick_spacing,
                pool.factory.lower(),
                pool.token0_symbol,
                pool.token1_symbol,
            ),
        )
        if not _no_commit:
            self._conn.commit()

    def get_all_v3_pools(self, chain_id: int) -> dict[str, V3PoolData]:
        """Get all V3 pools for a chain."""
        cursor = self._conn.execute(
            "SELECT chain_id, address, token0, token1, fee, tick_spacing, factory, token0_symbol, token1_symbol FROM v3_pools WHERE chain_id = ?",
            (chain_id,),
        )
        pools: dict[str, V3PoolData] = {}
        for row in cursor:
            pools[row["address"]] = V3PoolData(
                chain_id=row["chain_id"],
                address=row["address"],
                token0=row["token0"],
                token1=row["token1"],
                fee=row["fee"],
                tick_spacing=row["tick_spacing"],
                factory=row["factory"],
                token0_symbol=row["token0_symbol"],
                token1_symbol=row["token1_symbol"],
            )
        return pools

    def bulk_set_v3_pools(self, pools: list[V3PoolData]) -> None:
        """Store multiple V3 pools in cache."""
        if not pools:
            return

        logger = get_logger()
        logger.debug("Bulk inserting %d V3 pools", len(pools))
        start_time = time.time()

        self._conn.executemany(
            "INSERT OR REPLACE INTO v3_pools (chain_id, address, token0, token1, fee, tick_spacing, factory, token0_symbol, token1_symbol) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    pool.chain_id,
                    pool.address.lower(),
                    pool.token0.lower(),
                    pool.token1.lower(),
                    pool.fee,
                    pool.tick_spacing,
                    pool.factory.lower(),
                    pool.token0_symbol,
                    pool.token1_symbol,
                )
                for pool in pools
            ],
        )
        self._conn.commit()

        duration = time.time() - start_time
        logger.info("Bulk inserted %d V3 pools in %.2fs", len(pools), duration)

    def get_v2_position(
        self, chain_id: int, pair: str, holder: str
    ) -> V2PositionData | None:
        """Get cached V2 position data."""
        row = self._conn.execute(
            "SELECT * FROM v2_positions WHERE chain_id = ? AND pair_address = ? AND holder_address = ?",
            (chain_id, pair.lower(), holder.lower()),
        ).fetchone()
        if not row:
            return None
        return V2PositionData(
            pair_address=row["pair_address"],
            token0=row["token0"],
            token1=row["token1"],
            token0_symbol=row["token0_symbol"],
            token1_symbol=row["token1_symbol"],
            token0_decimals=row["token0_decimals"],
            token1_decimals=row["token1_decimals"],
        )

    def set_v2_position(
        self, chain_id: int, pair: str, holder: str, data: V2PositionData
    ) -> None:
        """Set V2 position data."""
        self._conn.execute(
            """INSERT OR REPLACE INTO v2_positions 
           (chain_id, pair_address, holder_address, token0, token1, 
            token0_symbol, token1_symbol, token0_decimals, token1_decimals)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                chain_id,
                pair.lower(),
                holder.lower(),
                data.token0.lower(),
                data.token1.lower(),
                data.token0_symbol,
                data.token1_symbol,
                data.token0_decimals,
                data.token1_decimals,
            ),
        )
        self._conn.commit()

    def get_v2_positions_for_holder(
        self, chain_id: int, holder: str
    ) -> dict[str, V2PositionData]:
        """Get all V2 positions for a holder."""
        rows = self._conn.execute(
            "SELECT * FROM v2_positions WHERE chain_id = ? AND holder_address = ?",
            (chain_id, holder.lower()),
        ).fetchall()
        return {
            row["pair_address"]: V2PositionData(
                pair_address=row["pair_address"],
                token0=row["token0"],
                token1=row["token1"],
                token0_symbol=row["token0_symbol"],
                token1_symbol=row["token1_symbol"],
                token0_decimals=row["token0_decimals"],
                token1_decimals=row["token1_decimals"],
            )
            for row in rows
        }

    def bulk_set_v2_positions(
        self, chain_id: int, holder: str, positions: dict[str, V2PositionData]
    ) -> None:
        """Bulk set V2 positions for a holder."""
        for pair, data in positions.items():
            self._conn.execute(
                """INSERT OR REPLACE INTO v2_positions 
               (chain_id, pair_address, holder_address, token0, token1, 
                token0_symbol, token1_symbol, token0_decimals, token1_decimals)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    chain_id,
                    pair.lower(),
                    holder.lower(),
                    data.token0.lower(),
                    data.token1.lower(),
                    data.token0_symbol,
                    data.token1_symbol,
                    data.token0_decimals,
                    data.token1_decimals,
                ),
            )
        self._conn.commit()

    def get_discovered_token(
        self, chain_id: int, address: str
    ) -> DiscoveredTokenData | None:
        """Get discovered token data from cache."""
        cursor = self._conn.execute(
            "SELECT address, symbol, decimals, name, discovered_from FROM discovered_tokens WHERE chain_id = ? AND address = ?",
            (chain_id, address.lower()),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return DiscoveredTokenData(
            address=row["address"],
            symbol=row["symbol"],
            decimals=row["decimals"],
            name=row["name"],
            discovered_from=row["discovered_from"],
        )

    def set_discovered_token(self, chain_id: int, data: DiscoveredTokenData) -> None:
        """Store discovered token data in cache."""
        self._conn.execute(
            "INSERT OR REPLACE INTO discovered_tokens (chain_id, address, symbol, decimals, name, discovered_from) VALUES (?, ?, ?, ?, ?, ?)",
            (
                chain_id,
                data.address.lower(),
                data.symbol,
                data.decimals,
                data.name,
                data.discovered_from,
            ),
        )
        self._conn.commit()

    def get_all_discovered_tokens(
        self, chain_id: int
    ) -> dict[str, DiscoveredTokenData]:
        """Get all discovered tokens for a chain."""
        cursor = self._conn.execute(
            "SELECT address, symbol, decimals, name, discovered_from FROM discovered_tokens WHERE chain_id = ?",
            (chain_id,),
        )
        tokens: dict[str, DiscoveredTokenData] = {}
        for row in cursor:
            tokens[row["address"]] = DiscoveredTokenData(
                address=row["address"],
                symbol=row["symbol"],
                decimals=row["decimals"],
                name=row["name"],
                discovered_from=row["discovered_from"],
            )
        return tokens

    def bulk_set_discovered_tokens(
        self, chain_id: int, tokens: list[DiscoveredTokenData]
    ) -> None:
        """Store multiple discovered tokens in cache."""
        if not tokens:
            return

        logger = get_logger()
        logger.debug("Bulk inserting %d discovered tokens", len(tokens))
        start_time = time.time()

        self._conn.executemany(
            "INSERT OR REPLACE INTO discovered_tokens (chain_id, address, symbol, decimals, name, discovered_from) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (
                    chain_id,
                    token.address.lower(),
                    token.symbol,
                    token.decimals,
                    token.name,
                    token.discovered_from,
                )
                for token in tokens
            ],
        )
        self._conn.commit()

        duration = time.time() - start_time
        logger.info(
            "Bulk inserted %d discovered tokens in %.2fs", len(tokens), duration
        )

    def get_route(self, chain_id: int, token: str, target: str) -> RouteData | None:
        """Get cached route from token to target."""
        cursor = self._conn.execute(
            "SELECT token_address, target_address, path, fee_tiers, is_v3 FROM routing_graph WHERE chain_id = ? AND token_address = ? AND target_address = ?",
            (chain_id, token.lower(), target.lower()),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return RouteData(
            token_address=row["token_address"],
            target_address=row["target_address"],
            path=json.loads(row["path"]),
            fee_tiers=json.loads(row["fee_tiers"]),
            is_v3=bool(row["is_v3"]),
        )

    def set_route(self, chain_id: int, data: RouteData) -> None:
        """Store route data in cache."""
        self._conn.execute(
            "INSERT OR REPLACE INTO routing_graph (chain_id, token_address, target_address, path, fee_tiers, is_v3, updated_at) VALUES (?, ?, ?, ?, ?, ?, unixepoch())",
            (
                chain_id,
                data.token_address.lower(),
                data.target_address.lower(),
                json.dumps(data.path),
                json.dumps(data.fee_tiers),
                1 if data.is_v3 else 0,
            ),
        )
        self._conn.commit()

    def get_all_routes(self, chain_id: int, target: str) -> dict[str, RouteData]:
        """Get all routes to a target for a chain. Keys are token addresses."""
        cursor = self._conn.execute(
            "SELECT token_address, target_address, path, fee_tiers, is_v3 FROM routing_graph WHERE chain_id = ? AND target_address = ?",
            (chain_id, target.lower()),
        )
        routes: dict[str, RouteData] = {}
        for row in cursor:
            routes[row["token_address"]] = RouteData(
                token_address=row["token_address"],
                target_address=row["target_address"],
                path=json.loads(row["path"]),
                fee_tiers=json.loads(row["fee_tiers"]),
                is_v3=bool(row["is_v3"]),
            )
        return routes

    def bulk_set_routes(self, chain_id: int, routes: list[RouteData]) -> None:
        """Store multiple routes in cache."""
        if not routes:
            return

        logger = get_logger()
        logger.debug("Bulk inserting %d routes", len(routes))
        start_time = time.time()

        self._conn.executemany(
            "INSERT OR REPLACE INTO routing_graph (chain_id, token_address, target_address, path, fee_tiers, is_v3, updated_at) VALUES (?, ?, ?, ?, ?, ?, unixepoch())",
            [
                (
                    chain_id,
                    route.token_address.lower(),
                    route.target_address.lower(),
                    json.dumps(route.path),
                    json.dumps(route.fee_tiers),
                    1 if route.is_v3 else 0,
                )
                for route in routes
            ],
        )
        self._conn.commit()

        duration = time.time() - start_time
        logger.info("Bulk inserted %d routes in %.2fs", len(routes), duration)

    def get_reverse_route(
        self, chain_id: int, token: str, target: str
    ) -> RouteData | None:
        """Get route with reversed path and fee_tiers."""
        route = self.get_route(chain_id, token, target)
        if route is None:
            return None
        # Reverse the path and fee_tiers, swap token and target addresses
        return RouteData(
            token_address=route.target_address,
            target_address=route.token_address,
            path=list(reversed(route.path)),
            fee_tiers=list(reversed(route.fee_tiers)),
            is_v3=route.is_v3,
        )

    def diff_v2_positions(
        self,
        chain_id: int,
        holder: str,
        new_positions: dict[str, V2PositionData],
    ) -> DiffResult[V2PositionData]:
        """Compare new V2 positions against existing database entries."""
        existing = self.get_v2_positions_for_holder(chain_id, holder)
        return compare_v2_positions(existing, new_positions)

    def diff_v3_pools(
        self,
        chain_id: int,
        new_pools: dict[str, V3PoolData],
    ) -> DiffResult[V3PoolData]:
        """Compare new V3 pools against existing database entries."""
        existing = self.get_all_v3_pools(chain_id)
        return compare_v3_pools(existing, new_pools)

    def diff_discovered_tokens(
        self,
        chain_id: int,
        new_tokens: dict[str, DiscoveredTokenData],
    ) -> DiffResult[DiscoveredTokenData]:
        """Compare new discovered tokens against existing database entries."""
        existing = self.get_all_discovered_tokens(chain_id)
        return compare_discovered_tokens(existing, new_tokens)

    def diff_routes(
        self,
        chain_id: int,
        target: str,
        new_routes: dict[str, RouteData],
    ) -> DiffResult[RouteData]:
        """Compare new routes against existing database entries."""
        existing = self.get_all_routes(chain_id, target)
        return compare_routes(existing, new_routes)
