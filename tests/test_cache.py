"""Tests for cache operations."""

import tempfile
from pathlib import Path

from offchain_lib.cache import (
    CacheDatabase,
    DiscoveredTokenData,
    DynamicCache,
    StaticCache,
    TokenData,
    V3PoolData,
)


class TestCacheDatabase:
    def test_creates_tables(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)

            # Connect to create tables
            conn = db.connect()

            # Check tables exist
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            table_names = {row[0] for row in tables}

            assert "tokens" in table_names
            assert "v2_pairs" in table_names
            assert "v3_pools" in table_names
            assert "v2_positions" in table_names
            assert "discovered_tokens" in table_names
            assert "dynamic_cache" in table_names
            assert "prices" in table_names

            db.close()


class TestStaticCache:
    def test_get_set_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            # Initially empty
            result = cache.get_token(1, "0x" + "a" * 40)
            assert result is None

            # Set and get
            token_data = TokenData(
                chain_id=1,
                address="0x" + "a" * 40,
                symbol="TEST",
                name="Test Token",
                decimals=18,
            )
            cache.set_token(token_data)
            result = cache.get_token(1, "0x" + "a" * 40)
            assert result is not None
            assert result.symbol == "TEST"
            assert result.decimals == 18

            db.close()

    def test_get_set_v3_pool(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            pool_address = "0x" + "b" * 40
            token0_address = "0x" + "c" * 40
            token1_address = "0x" + "d" * 40
            factory_address = "0x" + "e" * 40

            # Initially empty
            result = cache.get_v3_pool(1, pool_address)
            assert result is None

            # Set and get
            pool_data = V3PoolData(
                chain_id=1,
                address=pool_address,
                token0=token0_address,
                token1=token1_address,
                fee=3000,
                tick_spacing=60,
                factory=factory_address,
                token0_symbol="WETH",
                token1_symbol="USDC",
            )
            cache.set_v3_pool(pool_data)
            result = cache.get_v3_pool(1, pool_address)
            assert result is not None
            assert result.token0 == token0_address.lower()
            assert result.token1 == token1_address.lower()
            assert result.fee == 3000
            assert result.tick_spacing == 60
            assert result.token0_symbol == "WETH"
            assert result.token1_symbol == "USDC"

            db.close()

    def test_get_set_v3_pool_without_symbols(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            pool_address = "0x" + "b" * 40
            token0_address = "0x" + "c" * 40
            token1_address = "0x" + "d" * 40
            factory_address = "0x" + "e" * 40

            # Set without symbols (optional fields)
            pool_data = V3PoolData(
                chain_id=1,
                address=pool_address,
                token0=token0_address,
                token1=token1_address,
                fee=500,
                tick_spacing=10,
                factory=factory_address,
            )
            cache.set_v3_pool(pool_data)
            result = cache.get_v3_pool(1, pool_address)
            assert result is not None
            assert result.fee == 500
            assert result.token0_symbol is None
            assert result.token1_symbol is None

            db.close()

    def test_get_all_v3_pools(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            factory_address = "0x" + "e" * 40

            # Add multiple pools
            pool1 = V3PoolData(
                chain_id=1,
                address="0x" + "1" * 40,
                token0="0x" + "a" * 40,
                token1="0x" + "b" * 40,
                fee=3000,
                tick_spacing=60,
                factory=factory_address,
                token0_symbol="WETH",
                token1_symbol="USDC",
            )
            pool2 = V3PoolData(
                chain_id=1,
                address="0x" + "2" * 40,
                token0="0x" + "c" * 40,
                token1="0x" + "d" * 40,
                fee=500,
                tick_spacing=10,
                factory=factory_address,
                token0_symbol="WETH",
                token1_symbol="USDT",
            )
            pool3_other_chain = V3PoolData(
                chain_id=137,
                address="0x" + "3" * 40,
                token0="0x" + "e" * 40,
                token1="0x" + "f" * 40,
                fee=3000,
                tick_spacing=60,
                factory=factory_address,
            )

            cache.set_v3_pool(pool1)
            cache.set_v3_pool(pool2)
            cache.set_v3_pool(pool3_other_chain)

            # Get all for chain 1
            pools = cache.get_all_v3_pools(1)
            assert len(pools) == 2
            assert ("0x" + "1" * 40) in pools
            assert ("0x" + "2" * 40) in pools
            assert pools["0x" + "1" * 40].fee == 3000
            assert pools["0x" + "2" * 40].fee == 500

            # Get all for chain 137
            pools_polygon = cache.get_all_v3_pools(137)
            assert len(pools_polygon) == 1
            assert ("0x" + "3" * 40) in pools_polygon

            db.close()

    def test_bulk_set_v3_pools(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            factory_address = "0x" + "e" * 40

            pools = [
                V3PoolData(
                    chain_id=1,
                    address="0x" + "1" * 40,
                    token0="0x" + "a" * 40,
                    token1="0x" + "b" * 40,
                    fee=3000,
                    tick_spacing=60,
                    factory=factory_address,
                    token0_symbol="WETH",
                    token1_symbol="USDC",
                ),
                V3PoolData(
                    chain_id=1,
                    address="0x" + "2" * 40,
                    token0="0x" + "c" * 40,
                    token1="0x" + "d" * 40,
                    fee=500,
                    tick_spacing=10,
                    factory=factory_address,
                    token0_symbol="WETH",
                    token1_symbol="USDT",
                ),
                V3PoolData(
                    chain_id=1,
                    address="0x" + "3" * 40,
                    token0="0x" + "e" * 40,
                    token1="0x" + "f" * 40,
                    fee=10000,
                    tick_spacing=200,
                    factory=factory_address,
                ),
            ]

            cache.bulk_set_v3_pools(pools)

            # Verify all were stored
            result = cache.get_all_v3_pools(1)
            assert len(result) == 3
            assert result["0x" + "1" * 40].fee == 3000
            assert result["0x" + "2" * 40].fee == 500
            assert result["0x" + "3" * 40].fee == 10000
            assert result["0x" + "1" * 40].token0_symbol == "WETH"
            assert result["0x" + "3" * 40].token0_symbol is None

            db.close()

    def test_bulk_set_v3_pools_updates_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            factory_address = "0x" + "e" * 40
            pool_address = "0x" + "1" * 40

            # Set initial pool without symbols
            initial_pool = V3PoolData(
                chain_id=1,
                address=pool_address,
                token0="0x" + "a" * 40,
                token1="0x" + "b" * 40,
                fee=3000,
                tick_spacing=60,
                factory=factory_address,
            )
            cache.set_v3_pool(initial_pool)

            # Bulk update with symbols
            updated_pools = [
                V3PoolData(
                    chain_id=1,
                    address=pool_address,
                    token0="0x" + "a" * 40,
                    token1="0x" + "b" * 40,
                    fee=3000,
                    tick_spacing=60,
                    factory=factory_address,
                    token0_symbol="WETH",
                    token1_symbol="USDC",
                ),
            ]
            cache.bulk_set_v3_pools(updated_pools)

            result = cache.get_v3_pool(1, pool_address)
            assert result is not None
            assert result.token0_symbol == "WETH"
            assert result.token1_symbol == "USDC"

            db.close()


class TestDynamicCache:
    def test_get_set_with_ttl(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = DynamicCache(conn, ttl_seconds=300)

            cache_key = "1:0x" + "a" * 40 + ":totalSupply"

            # Set value
            cache.set(cache_key, b"\x00\x01")

            # Get value
            result = cache.get(cache_key)
            assert result == b"\x00\x01"

            db.close()


class TestDiscoveredTokensCache:
    def test_get_set_discovered_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            token_address = "0x" + "a" * 40

            # Initially returns None
            result = cache.get_discovered_token(1, token_address)
            assert result is None

            # Set and get
            token_data = DiscoveredTokenData(
                address=token_address,
                symbol="TEST",
                decimals=18,
                name="Test Token",
                discovered_from="v3_pool",
            )
            cache.set_discovered_token(1, token_data)
            result = cache.get_discovered_token(1, token_address)

            # Verify all fields are stored correctly
            assert result is not None
            assert result.address == token_address.lower()
            assert result.symbol == "TEST"
            assert result.decimals == 18
            assert result.name == "Test Token"
            assert result.discovered_from == "v3_pool"

            db.close()

    def test_get_all_discovered_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            # Add multiple tokens on chain 1
            token1 = DiscoveredTokenData(
                address="0x" + "1" * 40,
                symbol="TOKEN1",
                decimals=18,
                name="Token One",
                discovered_from="v3_pool",
            )
            token2 = DiscoveredTokenData(
                address="0x" + "2" * 40,
                symbol="TOKEN2",
                decimals=6,
                name="Token Two",
                discovered_from="v2_position",
            )
            cache.set_discovered_token(1, token1)
            cache.set_discovered_token(1, token2)

            # Add one token on chain 137
            token3 = DiscoveredTokenData(
                address="0x" + "3" * 40,
                symbol="TOKEN3",
                decimals=18,
                discovered_from="v3_pool",
            )
            cache.set_discovered_token(137, token3)

            # Verify get_all_discovered_tokens(1) returns only chain 1 tokens
            tokens_chain1 = cache.get_all_discovered_tokens(1)
            assert len(tokens_chain1) == 2
            assert ("0x" + "1" * 40) in tokens_chain1
            assert ("0x" + "2" * 40) in tokens_chain1
            assert tokens_chain1["0x" + "1" * 40].symbol == "TOKEN1"
            assert tokens_chain1["0x" + "2" * 40].symbol == "TOKEN2"
            assert tokens_chain1["0x" + "1" * 40].decimals == 18
            assert tokens_chain1["0x" + "2" * 40].decimals == 6

            # Verify chain 137 has only one token
            tokens_chain137 = cache.get_all_discovered_tokens(137)
            assert len(tokens_chain137) == 1
            assert ("0x" + "3" * 40) in tokens_chain137

            db.close()

    def test_bulk_set_discovered_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            # Create list of 3 DiscoveredTokenData
            tokens = [
                DiscoveredTokenData(
                    address="0x" + "1" * 40,
                    symbol="TOKEN1",
                    decimals=18,
                    name="Token One",
                    discovered_from="v3_pool",
                ),
                DiscoveredTokenData(
                    address="0x" + "2" * 40,
                    symbol="TOKEN2",
                    decimals=6,
                    name="Token Two",
                    discovered_from="v2_position",
                ),
                DiscoveredTokenData(
                    address="0x" + "3" * 40,
                    symbol="TOKEN3",
                    decimals=8,
                    discovered_from="v3_pool",
                ),
            ]

            # Bulk insert them
            cache.bulk_set_discovered_tokens(1, tokens)

            # Verify all are stored correctly
            result = cache.get_all_discovered_tokens(1)
            assert len(result) == 3
            assert result["0x" + "1" * 40].symbol == "TOKEN1"
            assert result["0x" + "1" * 40].decimals == 18
            assert result["0x" + "1" * 40].name == "Token One"
            assert result["0x" + "2" * 40].symbol == "TOKEN2"
            assert result["0x" + "2" * 40].decimals == 6
            assert result["0x" + "3" * 40].symbol == "TOKEN3"
            assert result["0x" + "3" * 40].decimals == 8
            assert result["0x" + "3" * 40].name is None

            db.close()

    def test_bulk_set_discovered_tokens_updates_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = CacheDatabase(db_path)
            conn = db.connect()
            cache = StaticCache(conn)

            token_address = "0x" + "a" * 40

            # Set a token without symbol
            initial_token = DiscoveredTokenData(
                address=token_address,
                symbol=None,
                decimals=18,
                discovered_from="v3_pool",
            )
            cache.set_discovered_token(1, initial_token)

            # Verify initial state
            result = cache.get_discovered_token(1, token_address)
            assert result is not None
            assert result.symbol is None
            assert result.decimals == 18

            # Bulk set the same token with symbol
            updated_tokens = [
                DiscoveredTokenData(
                    address=token_address,
                    symbol="UPDATED",
                    decimals=18,
                    name="Updated Token",
                    discovered_from="v3_pool",
                ),
            ]
            cache.bulk_set_discovered_tokens(1, updated_tokens)

            # Verify the update was applied
            result = cache.get_discovered_token(1, token_address)
            assert result is not None
            assert result.symbol == "UPDATED"
            assert result.decimals == 18
            assert result.name == "Updated Token"
            assert result.address == token_address.lower()

            db.close()
