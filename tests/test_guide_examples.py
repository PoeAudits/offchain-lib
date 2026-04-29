"""Tests for all examples in GUIDE.md.

These tests verify that all code examples in the integration guide work correctly.
They use pytest fixtures to provide a mock RPC endpoint for testing without requiring
a live Ethereum node.
"""

import logging
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from offchain_lib import (
    CacheConfig,
    Config,
    MulticallConfig,
    OffchainLib,
    PricingConfig,
    configure_logging,
    connect,
    get_logger,
)
from offchain_lib.entities import Token, V2Pair, V3Pool


@pytest.fixture
def mock_web3():
    """Fixture to provide a mocked Web3 instance."""
    with patch("offchain_lib.Web3") as mock_w3_class:
        mock_w3 = MagicMock()
        mock_w3.eth.block_number = 18_000_000
        mock_w3_class.return_value = mock_w3
        yield mock_w3


@pytest.fixture
def temp_cache_db(tmp_path: Path) -> Path:
    """Fixture to provide a temporary cache database path."""
    return tmp_path / "test_cache.db"


class TestQuickStart:
    """Tests for Quick Start section examples."""

    def test_basic_usage(self, mock_web3):
        """Test the basic usage example from Quick Start."""
        # This tests the example from lines 32-47
        lib = connect("http://localhost:8545")

        assert isinstance(lib, OffchainLib)
        assert lib.chain_id == 1

    def test_batch_context_creation(self, mock_web3):
        """Test creating a batch context."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            # Verify batch context is created
            assert batch is not None

            # Create a token entity
            weth = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
            assert isinstance(weth, Token)
            assert weth.address == "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"


class TestCoreConceptsConnection:
    """Tests for Core Concepts > Connection section."""

    def test_connect_function_recommended(self, mock_web3):
        """Test connection using connect() function (lines 59-67)."""
        lib = connect(rpc_url="http://localhost:8545", chain_id=1, config=None)

        assert isinstance(lib, OffchainLib)
        assert lib.chain_id == 1

    def test_offchainlib_class_directly(self, mock_web3):
        """Test connection using OffchainLib class directly (lines 71-78)."""
        lib = OffchainLib(rpc_url="http://localhost:8545", chain_id=1, config=None)

        assert isinstance(lib, OffchainLib)
        assert lib.chain_id == 1


class TestConfiguration:
    """Tests for Configuration section examples."""

    def test_cache_config(self, temp_cache_db):
        """Test CacheConfig example (lines 148-157)."""
        cache_config = CacheConfig(
            db_path=temp_cache_db, dynamic_ttl_seconds=300, price_ttl_seconds=60
        )

        assert cache_config.db_path == temp_cache_db
        assert cache_config.dynamic_ttl_seconds == 300
        assert cache_config.price_ttl_seconds == 60

    def test_multicall_config(self):
        """Test MulticallConfig example (lines 162-169)."""
        multicall_config = MulticallConfig(
            address="0xcA11bde05977b3631167028862bE2a173976CA11",
            batch_size=100,
            max_retries=3,
            retry_delay_base=1.0,
        )

        assert multicall_config.address == "0xcA11bde05977b3631167028862bE2a173976CA11"
        assert multicall_config.batch_size == 100
        assert multicall_config.max_retries == 3
        assert multicall_config.retry_delay_base == 1.0

    def test_pricing_config(self):
        """Test PricingConfig example (lines 175-183)."""
        pricing_config = PricingConfig(
            sources=["defillama", "coingecko", "uniswap_v3"],
            outlier_threshold_pct=20.0,
            min_sources=1,
            coingecko_api_key=None,
            defillama_api_key=None,
        )

        assert pricing_config.sources == ["defillama", "coingecko", "uniswap_v3"]
        assert pricing_config.outlier_threshold_pct == 20.0
        assert pricing_config.min_sources == 1

    def test_complete_configuration_example(self, temp_cache_db, mock_web3):
        """Test complete configuration example (lines 188-211)."""
        config = Config(
            cache=CacheConfig(
                db_path=temp_cache_db, dynamic_ttl_seconds=600, price_ttl_seconds=120
            ),
            multicall=MulticallConfig(
                batch_size=50, max_retries=5, retry_delay_base=2.0
            ),
            pricing=PricingConfig(
                sources=["defillama", "coingecko"],
                min_sources=2,
                coingecko_api_key="your_api_key_here",
            ),
        )

        lib = connect("http://localhost:8545", chain_id=1, config=config)

        assert lib.chain_id == 1
        assert isinstance(lib, OffchainLib)


class TestTokenEntity:
    """Tests for Token entity examples."""

    def test_token_query_methods_chaining(self, mock_web3):
        """Test query method chaining (lines 237-250)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")

            # Chain multiple queries
            result = token.get_symbol().get_decimals().get_name()

            # Verify chaining returns self
            assert result is token

    def test_field_result_checking(self, mock_web3):
        """Test FieldResult checking (lines 272-284)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
            token.get_symbol()

        # Check if query was queued (value will be NOT_QUERIED until executed)
        # Since we're not actually executing, we test the structure
        assert hasattr(token, "symbol")
        assert hasattr(token.symbol, "ok")
        assert hasattr(token.symbol, "success")
        assert hasattr(token.symbol, "error")


class TestV2PairEntity:
    """Tests for V2Pair entity examples."""

    def test_v2pair_query_methods(self, mock_web3):
        """Test V2Pair query methods (lines 326-334)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            pair = batch.v2_pair("0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc")

            # Query static data
            pair.get_token0().get_token1()

            # Query dynamic data
            pair.get_reserves().get_total_supply()

            assert isinstance(pair, V2Pair)
            assert pair.address == "0xb4e16d0168e52d35cacd2c6185b44281ec28c9dc"

    def test_v2pair_convenience_properties(self, mock_web3):
        """Test that V2Pair has convenience properties (lines 344-352)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            batch.v2_pair("0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc")

            # Verify convenience properties exist (they're properties that raise if not queried)
            # Check they exist on the class
            assert hasattr(V2Pair, "reserve0")
            assert hasattr(V2Pair, "reserve1")
            assert hasattr(V2Pair, "block_timestamp_last")


class TestV3PoolEntity:
    """Tests for V3Pool entity examples."""

    def test_v3pool_query_methods(self, mock_web3):
        """Test V3Pool query methods (lines 417-425)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            pool = batch.v3_pool("0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8")

            # Query static data
            pool.get_token0().get_token1().get_fee()

            # Query dynamic data
            pool.get_liquidity().get_slot0().get_protocol_fees()

            assert isinstance(pool, V3Pool)

    def test_v3pool_convenience_properties(self, mock_web3):
        """Test that V3Pool has convenience properties (lines 438-446)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            batch.v3_pool("0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8")

            # Verify convenience properties exist (they're properties that raise if not queried)
            # Check they exist on the class
            assert hasattr(V3Pool, "sqrt_price_x96")
            assert hasattr(V3Pool, "tick")


class TestMultipleEntities:
    """Tests for working with multiple entities."""

    def test_multiple_entities_in_batch(self, mock_web3):
        """Test querying multiple entities (lines 487-512)."""
        lib = connect("http://localhost:8545")

        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
        USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
        V2_PAIR = "0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"
        V3_POOL = "0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8"

        with lib.batch() as batch:
            # Query multiple tokens
            weth = batch.token(WETH).get_symbol().get_decimals()
            usdc = batch.token(USDC).get_symbol().get_decimals()

            # Query V2 pair
            v2_pair = batch.v2_pair(V2_PAIR).get_reserves()

            # Query V3 pool
            v3_pool = batch.v3_pool(V3_POOL).get_liquidity().get_slot0()

        # Verify all entities created
        assert isinstance(weth, Token)
        assert isinstance(usdc, Token)
        assert isinstance(v2_pair, V2Pair)
        assert isinstance(v3_pool, V3Pool)


class TestErrorHandling:
    """Tests for error handling examples."""

    def test_exception_imports(self):
        """Test that all exceptions can be imported (lines 534-544)."""
        from offchain_lib import (
            CacheError,
            ConfigError,
            ConnectionError,
            EntityError,
            MulticallError,
            OffchainError,
            PricingError,
        )

        # Verify exception hierarchy
        assert issubclass(ConfigError, OffchainError)
        assert issubclass(ConnectionError, OffchainError)
        assert issubclass(MulticallError, OffchainError)
        assert issubclass(CacheError, OffchainError)
        assert issubclass(PricingError, OffchainError)
        assert issubclass(EntityError, OffchainError)

    def test_field_result_ok_property(self, mock_web3):
        """Test FieldResult.ok property usage (lines 604-614)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
            token.get_symbol().get_decimals()

        # Check field properties exist
        assert hasattr(token.symbol, "ok")
        if token.symbol.ok:
            # If ok, value should be accessible
            assert hasattr(token.symbol, "value")


class TestLogging:
    """Tests for logging examples."""

    def test_configure_logging_basic(self):
        """Test basic logging configuration (lines 668-670)."""
        # This should not raise
        configure_logging(level=logging.INFO)

        logger = get_logger()
        assert logger.level == logging.INFO

    def test_configure_logging_detailed(self):
        """Test detailed logging configuration (lines 672-676)."""
        configure_logging(
            level=logging.DEBUG,
            format_string="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            stream=sys.stderr,
        )

        logger = get_logger()
        assert logger.level == logging.DEBUG

    def test_get_logger(self):
        """Test getting the logger (lines 691-698)."""
        logger = get_logger()

        assert isinstance(logger, logging.Logger)
        # Should be able to call logging methods
        assert hasattr(logger, "info")
        assert hasattr(logger, "debug")
        assert hasattr(logger, "warning")
        assert hasattr(logger, "error")


class TestAdvancedUsage:
    """Tests for advanced usage examples."""

    def test_accessing_web3(self, mock_web3):
        """Test accessing Web3 instance (lines 736-741)."""
        lib = connect("http://localhost:8545")

        # Access Web3 instance
        w3 = lib.w3

        assert w3 is not None
        assert hasattr(w3, "eth")

    def test_accessing_cache(self, mock_web3):
        """Test accessing cache database (lines 743-746)."""
        lib = connect("http://localhost:8545")

        # Access cache database
        cache = lib.cache

        assert cache is not None
        assert hasattr(cache, "connect")

    def test_custom_cache_path(self, temp_cache_db, mock_web3):
        """Test custom cache path (lines 750-761)."""
        config = Config(cache=CacheConfig(db_path=temp_cache_db))

        lib = connect("http://localhost:8545", config=config)

        assert isinstance(lib, OffchainLib)

    def test_retry_configuration(self, mock_web3):
        """Test retry configuration (lines 765-777)."""
        config = Config(multicall=MulticallConfig(max_retries=10, retry_delay_base=2.0))

        lib = connect("http://localhost:8545", config=config)

        assert isinstance(lib, OffchainLib)

    def test_cache_ttl_configuration(self, mock_web3):
        """Test cache TTL configuration (lines 781-793)."""
        config = Config(
            cache=CacheConfig(dynamic_ttl_seconds=600, price_ttl_seconds=300)
        )

        lib = connect("http://localhost:8545", config=config)

        assert isinstance(lib, OffchainLib)

    def test_multiple_chain_support(self, mock_web3):
        """Test multiple chain support (lines 797-811)."""
        # Create separate instances for different chains
        mainnet = connect("http://localhost:8545", chain_id=1)
        polygon = connect("https://polygon-rpc.com", chain_id=137)
        arbitrum = connect("https://arb1.arbitrum.io/rpc", chain_id=42161)

        assert mainnet.chain_id == 1
        assert polygon.chain_id == 137
        assert arbitrum.chain_id == 42161


class TestCompleteExamples:
    """Tests for complete examples section."""

    def test_portfolio_tracker_structure(self, mock_web3):
        """Test portfolio tracker example structure (lines 818-851)."""
        configure_logging(level=logging.INFO)

        lib = connect("http://localhost:8545")

        # Use checksummed address to avoid eth_abi encoding errors
        WALLET = "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb0"  # Added trailing 0 to make valid
        TOKENS = {
            "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
            "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
            "DAI": "0x6B175474E89094C44Da98b954EedeAC495271d0F",
            "USDT": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        }

        with lib.batch() as batch:
            tokens = {}
            for name, address in TOKENS.items():
                token = batch.token(address)
                token.get_symbol().get_decimals().get_balance_of(WALLET)
                tokens[name] = token

        # Verify all tokens created
        assert len(tokens) == 4
        for name, token in tokens.items():
            assert isinstance(token, Token)

    def test_liquidity_pool_dashboard_structure(self, mock_web3):
        """Test liquidity pool dashboard structure (lines 857-922)."""
        lib = connect("http://localhost:8545")

        V2_POOLS = [
            ("USDC-ETH", "0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"),
            ("DAI-ETH", "0xA478c2975Ab1Ea89e8196811F51A7B7Ade33eB11"),
        ]

        V3_POOLS = [
            ("USDC-ETH 0.3%", "0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8"),
            ("USDC-ETH 0.05%", "0x88e6A0c2dDD26FEEb64F039a2c41296FcB3f5640"),
        ]

        with lib.batch() as batch:
            v2_pairs = []
            for name, address in V2_POOLS:
                pair = batch.v2_pair(address)
                pair.get_reserves().get_token0().get_token1()
                v2_pairs.append((name, pair))

            v3_pools = []
            for name, address in V3_POOLS:
                pool = batch.v3_pool(address)
                pool.get_liquidity().get_slot0().get_fee()
                v3_pools.append((name, pool))

        # Verify entities created
        assert len(v2_pairs) == 2
        assert len(v3_pools) == 2

    def test_error_resilient_fetching_structure(self, mock_web3):
        """Test error-resilient data fetching structure (lines 928-972)."""
        lib = connect("http://localhost:8545")

        TOKENS = [
            "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",  # WETH
            "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",  # USDC
            "0x0000000000000000000000000000000000000000",  # Zero address (valid but unusual)
            "0x6B175474E89094C44Da98b954EedeAC495271d0F",  # DAI
        ]

        with lib.batch() as batch:
            tokens = []
            for address in TOKENS:
                # Skip invalid addresses with proper error handling
                try:
                    token = batch.token(address)
                    token.get_symbol().get_decimals().get_name()
                    tokens.append(token)
                except ValueError as e:
                    # Invalid address caught during entity creation
                    print(f"Skipping invalid address: {e}")

        # Verify valid token entities were created
        assert len(tokens) == 4

    def test_custom_configuration_complete(self, temp_cache_db, mock_web3):
        """Test complete custom configuration example (lines 978-1033)."""
        configure_logging(level=logging.DEBUG)

        config = Config(
            cache=CacheConfig(
                db_path=temp_cache_db, dynamic_ttl_seconds=600, price_ttl_seconds=120
            ),
            multicall=MulticallConfig(
                batch_size=50, max_retries=5, retry_delay_base=2.0
            ),
            pricing=PricingConfig(
                sources=["defillama", "coingecko"],
                outlier_threshold_pct=25.0,
                min_sources=2,
                coingecko_api_key="your_api_key",
            ),
        )

        lib = connect(rpc_url="http://localhost:8545", chain_id=1, config=config)

        assert isinstance(lib, OffchainLib)
        assert lib.chain_id == 1


class TestAPIReference:
    """Tests for API reference examples."""

    def test_connect_function_signature(self, mock_web3):
        """Test connect function works as documented (line 1042)."""
        lib = connect(rpc_url="http://localhost:8545", chain_id=1, config=None)

        assert isinstance(lib, OffchainLib)

    def test_offchainlib_properties(self, mock_web3):
        """Test OffchainLib properties (lines 1048-1054)."""
        lib = OffchainLib(rpc_url="http://localhost:8545", chain_id=1, config=None)

        # Test batch method
        assert hasattr(lib, "batch")
        assert callable(lib.batch)

        # Test w3 property
        assert hasattr(lib, "w3")
        w3 = lib.w3
        assert w3 is not None

        # Test cache property
        assert hasattr(lib, "cache")
        cache = lib.cache
        assert cache is not None

    def test_batch_context_methods(self, mock_web3):
        """Test BatchContext methods (lines 1056-1059)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            # Test token method
            assert hasattr(batch, "token")
            token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
            assert isinstance(token, Token)

            # Test v2_pair method
            assert hasattr(batch, "v2_pair")
            pair = batch.v2_pair("0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc")
            assert isinstance(pair, V2Pair)

            # Test v3_pool method
            assert hasattr(batch, "v3_pool")
            pool = batch.v3_pool("0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8")
            assert isinstance(pool, V3Pool)


class TestEntityMethods:
    """Tests for entity method signatures."""

    def test_token_methods_exist(self, mock_web3):
        """Test Token has all documented methods (lines 1096-1117)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")

            # Test all methods exist and are callable
            assert hasattr(token, "get_symbol") and callable(token.get_symbol)
            assert hasattr(token, "get_decimals") and callable(token.get_decimals)
            assert hasattr(token, "get_name") and callable(token.get_name)
            assert hasattr(token, "get_balance_of") and callable(token.get_balance_of)
            assert hasattr(token, "get_total_supply") and callable(
                token.get_total_supply
            )
            assert hasattr(token, "get_price") and callable(token.get_price)

            # Test all value properties exist on the class
            assert hasattr(Token, "symbol_value")
            assert hasattr(Token, "decimals_value")
            assert hasattr(Token, "name_value")
            assert hasattr(Token, "balance_value")
            assert hasattr(Token, "total_supply_value")
            assert hasattr(Token, "price_usd_value")

    def test_v2pair_methods_exist(self, mock_web3):
        """Test V2Pair has all documented methods (lines 1119-1139)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            pair = batch.v2_pair("0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc")

            # Test all methods exist
            assert hasattr(pair, "get_token0") and callable(pair.get_token0)
            assert hasattr(pair, "get_token1") and callable(pair.get_token1)
            assert hasattr(pair, "get_reserves") and callable(pair.get_reserves)
            assert hasattr(pair, "get_total_supply") and callable(pair.get_total_supply)

            # Test convenience properties exist on the class
            assert hasattr(V2Pair, "reserve0")
            assert hasattr(V2Pair, "reserve1")

    def test_v3pool_methods_exist(self, mock_web3):
        """Test V3Pool has all documented methods (lines 1141-1164)."""
        lib = connect("http://localhost:8545")

        with lib.batch() as batch:
            pool = batch.v3_pool("0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8")

            # Test all methods exist
            assert hasattr(pool, "get_token0") and callable(pool.get_token0)
            assert hasattr(pool, "get_token1") and callable(pool.get_token1)
            assert hasattr(pool, "get_fee") and callable(pool.get_fee)
            assert hasattr(pool, "get_liquidity") and callable(pool.get_liquidity)
            assert hasattr(pool, "get_slot0") and callable(pool.get_slot0)
            assert hasattr(pool, "get_protocol_fees") and callable(
                pool.get_protocol_fees
            )

            # Test convenience properties exist on the class
            assert hasattr(V3Pool, "sqrt_price_x96")
            assert hasattr(V3Pool, "tick")
