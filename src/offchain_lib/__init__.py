"""Off-chain Ethereum data gathering library."""

from web3 import Web3

from offchain_lib.cache.database import CacheDatabase
from offchain_lib.config import (
    CacheConfig,
    Config,
    GraphConfig,
    MulticallConfig,
    PricingConfig,
)
from offchain_lib.graph import GraphClient, UniswapV2Graph, V2PositionResult
from offchain_lib.core.batch import BatchContext
from offchain_lib.entities import QuoteResult, QuoterV2
from offchain_lib.errors import (
    CacheError,
    ConfigError,
    ConnectionError,
    EntityError,
    GraphQueryError,
    MulticallBatchError,
    MulticallError,
    OffchainError,
    PricingError,
)
from offchain_lib.logging import configure_logging, get_logger

__all__ = [
    "BatchContext",
    "CacheConfig",
    "CacheError",
    "Config",
    "ConfigError",
    "ConnectionError",
    "EntityError",
    "GraphClient",
    "GraphConfig",
    "GraphQueryError",
    "MulticallBatchError",
    "MulticallConfig",
    "MulticallError",
    "OffchainError",
    "OffchainLib",
    "PricingConfig",
    "PricingError",
    "QuoteResult",
    "QuoterV2",
    "UniswapV2Graph",
    "V2PositionResult",
    "configure_logging",
    "connect",
    "get_logger",
]


class OffchainLib:
    """Main library entry point."""

    def __init__(
        self,
        rpc_url: str,
        chain_id: int = 1,
        config: Config | None = None,
    ) -> None:
        self.rpc_url = rpc_url
        self.chain_id = chain_id
        self.config = config or Config()
        self._w3: Web3 | None = None
        self._cache = CacheDatabase(self.config.cache.db_path)

    @property
    def w3(self) -> Web3:
        if self._w3 is None:
            self._w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        return self._w3

    @property
    def cache(self) -> CacheDatabase:
        return self._cache

    def batch(self, *, strict: bool = False) -> BatchContext:
        """Create a new batch context."""
        return BatchContext(self, strict=strict)

    def token(self, address: str) -> "BatchContext.Token":  # type: ignore[name-defined]
        """Create a token entity with auto-batching.

        This is a convenience method that creates an implicit batch context.
        The entity will automatically execute queries when accessed.

        Args:
            address: Token contract address

        Returns:
            Token entity that auto-batches calls

        Example:
            >>> token = lib.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
            >>> token.get_symbol().get_decimals()
            >>> print(token.symbol_value)  # Auto-executes batch
        """
        from offchain_lib.entities.token import Token

        # Create entity with auto-batch capability
        batch_ctx = BatchContext(self)
        entity = Token(address=address, chain_id=self.chain_id, _batch=batch_ctx)
        batch_ctx._entities.append(entity)
        # Store the batch context for auto-execution
        entity._auto_batch = batch_ctx  # type: ignore[attr-defined]
        return entity  # type: ignore[return-value]

    def v2_pair(self, address: str) -> "BatchContext.V2Pair":  # type: ignore[name-defined]
        """Create a V2 pair entity with auto-batching.

        This is a convenience method that creates an implicit batch context.
        The entity will automatically execute queries when accessed.

        Args:
            address: Pair contract address

        Returns:
            V2Pair entity that auto-batches calls

        Example:
            >>> pair = lib.v2_pair("0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc")
            >>> pair.get_reserves()
            >>> print(pair.reserve0)  # Auto-executes batch
        """
        from offchain_lib.entities.v2_pair import V2Pair

        batch_ctx = BatchContext(self)
        entity = V2Pair(address=address, chain_id=self.chain_id, _batch=batch_ctx)
        batch_ctx._entities.append(entity)
        entity._auto_batch = batch_ctx  # type: ignore[attr-defined]
        return entity  # type: ignore[return-value]

    def v3_pool(self, address: str) -> "BatchContext.V3Pool":  # type: ignore[name-defined]
        """Create a V3 pool entity with auto-batching.

        This is a convenience method that creates an implicit batch context.
        The entity will automatically execute queries when accessed.

        Args:
            address: Pool contract address

        Returns:
            V3Pool entity that auto-batches calls

        Example:
            >>> pool = lib.v3_pool("0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8")
            >>> pool.get_liquidity().get_slot0()
            >>> print(pool.liquidity_value)  # Auto-executes batch
        """
        from offchain_lib.entities.v3_pool import V3Pool

        batch_ctx = BatchContext(self)
        entity = V3Pool(address=address, chain_id=self.chain_id, _batch=batch_ctx)
        batch_ctx._entities.append(entity)
        entity._auto_batch = batch_ctx  # type: ignore[attr-defined]
        return entity  # type: ignore[return-value]


def connect(rpc_url: str, chain_id: int = 1, config: Config | None = None) -> OffchainLib:
    """Connect to an Ethereum node."""
    return OffchainLib(rpc_url, chain_id, config)
