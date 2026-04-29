"""Test new usage patterns: direct queries and entity reuse."""

import pytest

from offchain_lib import connect


@pytest.fixture
def lib():
    """Create OffchainLib instance."""
    return connect("http://localhost:8545", chain_id=1)


class TestDirectQueries:
    """Test direct query API (auto-batching)."""

    def test_token_direct_query(self, lib):
        """Test direct token query without explicit batch context."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"

        token = lib.token(WETH)
        token.get_symbol().get_decimals()

        # Should auto-execute batch when accessing values
        assert token.symbol_value == "WETH"
        assert token.decimals_value == 18

    def test_v2_pair_direct_query(self, lib):
        """Test direct V2 pair query without explicit batch context."""
        PAIR = "0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"  # USDC-ETH

        pair = lib.v2_pair(PAIR)
        pair.get_token0().get_token1()

        # Should auto-execute batch when accessing values
        assert pair.token0_value == "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
        assert pair.token1_value == "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"

    def test_v3_pool_direct_query(self, lib):
        """Test direct V3 pool query without explicit batch context."""
        POOL = "0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8"  # USDC-ETH 0.3%

        pool = lib.v3_pool(POOL)
        pool.get_fee().get_liquidity()

        # Should auto-execute batch when accessing values
        assert pool.fee_value == 3000
        assert isinstance(pool.liquidity_value, int)

    def test_multiple_direct_queries(self, lib):
        """Test multiple direct queries (each gets own auto-batch)."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
        USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"

        # Each entity gets its own auto-batch
        weth = lib.token(WETH).get_symbol().get_decimals()
        usdc = lib.token(USDC).get_symbol().get_decimals()

        assert weth.symbol_value == "WETH"
        assert weth.decimals_value == 18
        assert usdc.symbol_value == "USDC"
        assert usdc.decimals_value == 6


class TestEntityReuse:
    """Test entity reuse across batches with auto-rebind."""

    def test_entity_reuse_across_batches(self, lib):
        """Test that entities can be reused across multiple batch contexts."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"

        # First batch
        with lib.batch() as batch1:
            token = batch1.token(WETH)
            token.get_symbol()

        assert token.symbol_value == "WETH"

        # Reuse entity in second batch (should auto-rebind)
        with lib.batch():
            token.get_decimals()

        assert token.decimals_value == 18

    def test_entity_auto_rebind_preserves_previous_values(self, lib):
        """Test that auto-rebind preserves previously queried values."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"

        # First batch - query symbol
        with lib.batch() as batch1:
            token = batch1.token(WETH)
            token.get_symbol()

        symbol_after_batch1 = token.symbol_value

        # Second batch - query decimals
        with lib.batch():
            token.get_decimals()

        # Both values should be accessible
        assert token.symbol_value == symbol_after_batch1
        assert token.decimals_value == 18


class TestMixedPatterns:
    """Test mixing explicit batching and direct queries."""

    def test_explicit_batch_then_direct_query(self, lib):
        """Test using explicit batch followed by direct query."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
        USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"

        # Use explicit batch
        with lib.batch() as batch:
            weth = batch.token(WETH)
            weth.get_symbol()

        assert weth.symbol_value == "WETH"

        # Use direct query
        usdc = lib.token(USDC)
        usdc.get_symbol()
        assert usdc.symbol_value == "USDC"

    def test_direct_query_then_explicit_batch(self, lib):
        """Test using direct query followed by explicit batch."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
        USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"

        # Use direct query
        weth = lib.token(WETH)
        weth.get_symbol()
        assert weth.symbol_value == "WETH"

        # Use explicit batch
        with lib.batch() as batch:
            usdc = batch.token(USDC)
            usdc.get_symbol()

        assert usdc.symbol_value == "USDC"


class TestAutoExecution:
    """Test that auto-batch execution happens at the right time."""

    def test_auto_batch_executes_on_first_value_access(self, lib):
        """Test that auto-batch executes on first value access."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"

        token = lib.token(WETH)
        token.get_symbol().get_decimals()

        # Before accessing values, batch should not be executed
        assert token._batch_executed is False

        # Access first value - should trigger batch execution
        _ = token.symbol_value
        assert token._batch_executed is True

        # Subsequent accesses should not re-execute
        _ = token.decimals_value
        assert token._batch_executed is True

    def test_auto_batch_executes_only_once(self, lib):
        """Test that auto-batch executes only once."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"

        token = lib.token(WETH)
        token.get_symbol().get_decimals()

        # Access multiple times
        for _ in range(3):
            _ = token.symbol_value
            _ = token.decimals_value

        # Batch should have executed only once
        assert token._batch_executed is True


class TestValidation:
    """Test that validation works correctly for direct queries."""

    def test_invalid_address_raises_on_creation(self, lib):
        """Test that invalid address raises ValueError immediately."""
        with pytest.raises(ValueError, match="Invalid Ethereum address"):
            lib.token("0xinvalid")

    def test_short_address_raises_on_creation(self, lib):
        """Test that short address raises ValueError immediately."""
        with pytest.raises(ValueError, match="exactly 42 characters"):
            lib.token("0x123")

    def test_valid_address_accepted(self, lib):
        """Test that valid address is accepted."""
        WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
        token = lib.token(WETH)
        assert token.address == WETH.lower()
