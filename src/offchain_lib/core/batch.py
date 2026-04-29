"""BatchContext for collecting and executing batched calls."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from eth_abi.abi import decode

from offchain_lib.cache.dynamic import DynamicCache
from offchain_lib.cache.static import StaticCache
from offchain_lib.core.executor import MulticallExecutor
from offchain_lib.core.retry import RetryStrategy, with_retry
from offchain_lib.core.types import CacheType, CallResult, PendingCall, PriceCall
from offchain_lib.entities.base import FieldResult
from offchain_lib.logging import get_logger

if TYPE_CHECKING:
    from offchain_lib import OffchainLib
    from offchain_lib.entities.quoter_v2 import QuoterV2
    from offchain_lib.entities.token import Token
    from offchain_lib.entities.v2_factory import V2Factory
    from offchain_lib.entities.v2_pair import V2Pair
    from offchain_lib.entities.v3_factory import V3Factory
    from offchain_lib.entities.v3_pool import V3Pool

__all__ = ["BatchContext"]

# Mapping from cache_key field suffix to entity field name and decode type
FIELD_DECODERS: dict[str, tuple[str, list[str]]] = {
    # Token fields
    "symbol": ("symbol", ["string"]),
    "decimals": ("decimals", ["uint8"]),
    "name": ("name", ["string"]),
    "totalSupply": ("total_supply", ["uint256"]),
    "balanceOf": ("balance", ["uint256"]),
    # V2Pair fields
    "token0": ("token0", ["address"]),
    "token1": ("token1", ["address"]),
    "getReserves": ("reserves", ["uint112", "uint112", "uint32"]),
    # V3Pool fields
    "fee": ("fee", ["uint24"]),
    "liquidity": ("liquidity", ["uint128"]),
    "slot0": (
        "slot0",
        ["uint160", "int24", "uint16", "uint16", "uint16", "uint8", "bool"],
    ),
    "protocolFees": ("protocol_fees", ["uint128", "uint128"]),
    # V2Factory fields
    "getPair": ("pair", ["address"]),
    # V3Factory fields
    "getPool": ("pool", ["address"]),
    # QuoterV2 fields
    "quoteExactInputSingle": (
        "quote_result",
        ["uint256", "uint160", "uint32", "uint256"],
    ),
}


def _extract_field_name(cache_key: str) -> str:
    """Extract field name from cache_key (e.g., '1:0x123:symbol' -> 'symbol')."""
    parts = cache_key.split(":")
    # Handle cases like "1:0x123:balanceOf:0x456" -> "balanceOf"
    if len(parts) >= 3:
        return parts[2]
    return ""


def _decode_result(data: bytes, field_name: str) -> Any:
    """Decode raw bytes based on field type."""
    decoder_info = FIELD_DECODERS.get(field_name)
    if decoder_info is None:
        return data  # Return raw bytes if unknown field

    _, types = decoder_info
    decoded = decode(types, data)

    # Special handling for slot0 - convert to Slot0Data
    if field_name == "slot0":
        from offchain_lib.entities.v3_pool import Slot0Data

        return Slot0Data(
            sqrt_price_x96=decoded[0],
            tick=decoded[1],
            observation_index=decoded[2],
            observation_cardinality=decoded[3],
            observation_cardinality_next=decoded[4],
            fee_protocol=decoded[5],
            unlocked=decoded[6],
        )

    # Special handling for QuoterV2 result struct
    if field_name == "quoteExactInputSingle":
        from offchain_lib.entities.quoter_v2 import QuoteResult

        return QuoteResult(
            amount_out=decoded[0],
            sqrt_price_x96_after=decoded[1],
            initialized_ticks_crossed=decoded[2],
            gas_estimate=decoded[3],
        )

    # For reserves and protocolFees, return as tuple
    if field_name == "getReserves":
        return (decoded[0], decoded[1], decoded[2])
    if field_name == "protocolFees":
        return (decoded[0], decoded[1])

    # For address types, return lowercase string
    if (
        field_name in ("token0", "token1", "getPool", "getPair")
        and len(types) == 1
        and types[0] == "address"
    ):
        return decoded[0].lower()

    # For single values, unwrap the tuple
    if len(decoded) == 1:
        return decoded[0]

    return decoded


class _PriceCallData:
    """Internal tracking for price calls."""

    def __init__(self, call: PriceCall, sources: list[str] | None) -> None:
        self.call = call
        self.sources = sources


class BatchContext:
    """Context manager that collects and executes batched calls."""

    def __init__(self, lib: OffchainLib, *, strict: bool = False) -> None:
        self._lib = lib
        self._strict = strict
        self._pending_calls: list[PendingCall] = []
        self._pending_call_entities: list[Any] = []  # Entity for each pending call
        self._price_calls: list[_PriceCallData] = []
        self._price_call_entities: list[Any] = []  # Entity for each price call
        self._entities: list[Any] = []

    def __enter__(self) -> BatchContext:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        if exc_type is None:
            self._execute()
            # Mark all entities as having their batch executed
            for entity in self._entities:
                if hasattr(entity, "_mark_batch_executed"):
                    entity._mark_batch_executed()

    def token(self, address: str) -> Token:
        """Create a Token entity bound to this batch."""
        from offchain_lib.entities.token import Token

        entity = Token(address=address, chain_id=self._lib.chain_id, _batch=self)
        self._entities.append(entity)
        return entity

    def v2_pair(self, address: str) -> V2Pair:
        """Create a V2Pair entity bound to this batch."""
        from offchain_lib.entities.v2_pair import V2Pair

        entity = V2Pair(address=address, chain_id=self._lib.chain_id, _batch=self)
        self._entities.append(entity)
        return entity

    def v3_pool(self, address: str) -> V3Pool:
        """Create a V3Pool entity bound to this batch."""
        from offchain_lib.entities.v3_pool import V3Pool

        entity = V3Pool(address=address, chain_id=self._lib.chain_id, _batch=self)
        self._entities.append(entity)
        return entity

    def v2_factory(self, address: str) -> V2Factory:
        """Create a V2Factory entity bound to this batch."""
        from offchain_lib.entities.v2_factory import V2Factory

        entity = V2Factory(address=address, chain_id=self._lib.chain_id, _batch=self)
        self._entities.append(entity)
        return entity

    def v3_factory(self, address: str) -> V3Factory:
        """Create a V3Factory entity bound to this batch."""
        from offchain_lib.entities.v3_factory import V3Factory

        entity = V3Factory(address=address, chain_id=self._lib.chain_id, _batch=self)
        self._entities.append(entity)
        return entity

    def quoter_v2(self, address: str) -> QuoterV2:
        """Create a QuoterV2 entity bound to this batch."""
        from offchain_lib.entities.quoter_v2 import QuoterV2

        entity = QuoterV2(address=address, chain_id=self._lib.chain_id, _batch=self)
        self._entities.append(entity)
        return entity

    def _queue_call(self, call: PendingCall, entity: Any) -> None:
        """Queue a call for batch execution."""
        self._pending_calls.append(call)
        self._pending_call_entities.append(entity)

    def _queue_price_call(
        self, call: PriceCall, entity: Any, sources: list[str] | None = None
    ) -> None:
        """Queue a price fetch for batch execution."""
        self._price_calls.append(_PriceCallData(call, sources))
        self._price_call_entities.append(entity)

    def _execute(self) -> None:
        """Execute all pending calls."""
        import time

        logger = get_logger()

        if not self._pending_calls and not self._price_calls:
            logger.debug("No pending calls to execute")
            return

        start_time = time.time()

        # Calculate batching statistics
        total_calls = len(self._pending_calls)
        batch_size = self._lib.config.multicall.batch_size
        num_batches = (total_calls + batch_size - 1) // batch_size if total_calls > 0 else 0

        # Log detailed breakdown
        logger.info("=" * 60)
        logger.info("Batch Execution Starting")
        logger.info("=" * 60)
        logger.info("Total calls queued: %d", total_calls)
        logger.info("Price calls queued: %d", len(self._price_calls))
        logger.info("Batch size: %d calls/batch", batch_size)
        logger.info("Expected batches: %d", num_batches)
        logger.info("Expected RPC requests: %d", num_batches)
        logger.info("Cache configuration:")
        logger.info("  - Static cache: enabled")
        logger.info("  - Dynamic cache TTL: %ds", self._lib.config.cache.dynamic_ttl_seconds)
        logger.info("  - Price cache TTL: %ds", self._lib.config.cache.price_ttl_seconds)
        logger.info("Multicall address: %s", self._lib.config.multicall.address)
        logger.info("=" * 60)

        # Ensure database is connected
        conn = self._lib.cache.connect()
        static_cache = StaticCache(conn)
        dynamic_cache = DynamicCache(conn, self._lib.config.cache.dynamic_ttl_seconds)

        # 1. Check static cache and populate entities, filter out cached calls
        calls_to_execute, entities_to_execute = self._check_static_cache(
            self._pending_calls, self._pending_call_entities, static_cache
        )
        cache_hits_static = len(self._pending_calls) - len(calls_to_execute)
        if cache_hits_static > 0:
            hit_pct = (cache_hits_static / total_calls * 100) if total_calls > 0 else 0
            logger.info(
                "Static cache hits: %d/%d (%.1f%%)",
                cache_hits_static,
                total_calls,
                hit_pct,
            )

        # 2. Check dynamic cache with valid TTL
        calls_before_dynamic = len(calls_to_execute)
        calls_to_execute, entities_to_execute = self._check_dynamic_cache(
            calls_to_execute, entities_to_execute, dynamic_cache
        )
        cache_hits_dynamic = calls_before_dynamic - len(calls_to_execute)
        if cache_hits_dynamic > 0:
            hit_pct = (cache_hits_dynamic / total_calls * 100) if total_calls > 0 else 0
            logger.info(
                "Dynamic cache hits: %d/%d (%.1f%%)",
                cache_hits_dynamic,
                total_calls,
                hit_pct,
            )

        # 3. Execute remaining calls via MulticallExecutor with retry
        total_cache_hits = cache_hits_static + cache_hits_dynamic
        calls_remaining = len(calls_to_execute)

        if calls_remaining > 0:
            actual_batches = (
                (calls_remaining + batch_size - 1) // batch_size if calls_remaining > 0 else 0
            )
            logger.info(
                "Executing %d RPC calls across %d batches (cache saved %d calls)",
                calls_remaining,
                actual_batches,
                total_cache_hits,
            )

            rpc_start = time.time()
            results = self._execute_with_retry(calls_to_execute)
            rpc_duration = time.time() - rpc_start

            # Count successes and failures
            successes = sum(1 for r in results if r.success)
            failures = len(results) - successes
            if failures > 0:
                logger.warning(
                    "RPC execution: %d succeeded, %d failed in %.2fs",
                    successes,
                    failures,
                    rpc_duration,
                )
            else:
                logger.info(
                    "RPC execution: %d succeeded in %.2fs (%.0f calls/sec)",
                    successes,
                    rpc_duration,
                    successes / rpc_duration if rpc_duration > 0 else 0,
                )

            # 4. Process results: populate entities and collect cache updates
            populate_start = time.time()
            dynamic_cache_updates: list[tuple[str, bytes]] = []
            static_cache_count = 0

            for call, entity, result in zip(
                calls_to_execute, entities_to_execute, results, strict=True
            ):
                self._populate_result(entity, call, result)

                # Collect cache updates on success
                if result.success and call.cache_key:
                    if call.cache_type == CacheType.DYNAMIC:
                        dynamic_cache_updates.append((call.cache_key, result.data))
                    elif call.cache_type == CacheType.STATIC:
                        self._update_static_cache(
                            call, result.data, entity, static_cache, _no_commit=True
                        )
                        static_cache_count += 1

            populate_duration = time.time() - populate_start
            logger.debug(
                "Result population: %.2fs for %d results",
                populate_duration,
                len(results),
            )

            # 5. Bulk write cache updates
            cache_start = time.time()

            # Commit all static cache updates in one transaction
            if static_cache_count > 0:
                static_cache.commit()
                logger.debug(
                    "Static cache commit: %d entries",
                    static_cache_count,
                )

            # Bulk write dynamic cache updates
            if dynamic_cache_updates:
                dynamic_cache.set_many(dynamic_cache_updates)
                logger.debug(
                    "Dynamic cache bulk write: %d entries",
                    len(dynamic_cache_updates),
                )

            cache_duration = time.time() - cache_start
            if static_cache_count > 0 or dynamic_cache_updates:
                logger.debug(
                    "Cache writes completed in %.2fs",
                    cache_duration,
                )
        else:
            logger.info("All calls served from cache - no RPC requests needed!")

        # 6. Handle price calls (placeholder for Phase 4)
        self._execute_price_calls()

        # Final summary
        total_duration = time.time() - start_time
        logger.info("=" * 60)
        logger.info("Batch Execution Summary")
        logger.info("=" * 60)
        logger.info("Total duration: %.2fs", total_duration)
        logger.info("Total calls processed: %d", total_calls)
        logger.info(
            "Cache hits: %d (%.1f%%)",
            total_cache_hits,
            (total_cache_hits / total_calls * 100) if total_calls > 0 else 0,
        )
        logger.info("RPC calls made: %d", calls_remaining)
        if calls_remaining > 0:
            logger.info(
                "Average time per call: %.3fs",
                total_duration / total_calls if total_calls > 0 else 0,
            )
        logger.info("=" * 60)

    def _check_static_cache(
        self,
        calls: list[PendingCall],
        entities: list[Any],
        cache: StaticCache,
    ) -> tuple[list[PendingCall], list[Any]]:
        """Check static cache and populate entities. Returns uncached calls and entities."""
        remaining_calls: list[PendingCall] = []
        remaining_entities: list[Any] = []

        for call, entity in zip(calls, entities, strict=True):
            if call.cache_type != CacheType.STATIC or call.cache_key is None:
                remaining_calls.append(call)
                remaining_entities.append(entity)
                continue

            # Try to get from static cache
            cached_value = self._get_static_cached_value(call, entity, cache)
            if cached_value is not None:
                # Populate entity with cached value
                field_name = _extract_field_name(call.cache_key)
                entity_field = FIELD_DECODERS.get(field_name, (field_name, []))[0]
                if hasattr(entity, entity_field):
                    setattr(
                        entity,
                        entity_field,
                        FieldResult(value=cached_value, success=True),
                    )
            else:
                remaining_calls.append(call)
                remaining_entities.append(entity)

        return remaining_calls, remaining_entities

    def _get_static_cached_value(
        self, call: PendingCall, entity: Any, cache: StaticCache
    ) -> Any | None:
        """Get cached value for a static call from appropriate cache table."""
        if call.cache_key is None:
            return None

        field_name = _extract_field_name(call.cache_key)
        chain_id = entity.chain_id
        address = entity.address

        # Check entity type and field to determine which cache to query
        from offchain_lib.entities.token import Token
        from offchain_lib.entities.v2_pair import V2Pair
        from offchain_lib.entities.v3_pool import V3Pool

        if isinstance(entity, Token) and field_name in ("symbol", "decimals", "name"):
            cached = cache.get_token(chain_id, address)
            if cached is not None:
                return getattr(cached, field_name)

        elif isinstance(entity, V2Pair) and field_name in ("token0", "token1"):
            cached = cache.get_v2_pair(chain_id, address)
            if cached is not None:
                return getattr(cached, field_name)

        elif isinstance(entity, V3Pool) and field_name in ("token0", "token1", "fee"):
            cached = cache.get_v3_pool(chain_id, address)
            if cached is not None:
                return getattr(cached, field_name)

        return None

    def _check_dynamic_cache(
        self,
        calls: list[PendingCall],
        entities: list[Any],
        cache: DynamicCache,
    ) -> tuple[list[PendingCall], list[Any]]:
        """Check dynamic cache with TTL. Returns uncached/expired calls and entities."""
        remaining_calls: list[PendingCall] = []
        remaining_entities: list[Any] = []

        for call, entity in zip(calls, entities, strict=True):
            if call.cache_type != CacheType.DYNAMIC or call.cache_key is None:
                remaining_calls.append(call)
                remaining_entities.append(entity)
                continue

            # Try to get from dynamic cache
            cached_data = cache.get(call.cache_key)
            if cached_data is not None:
                # Decode and populate entity
                field_name = _extract_field_name(call.cache_key)
                try:
                    decoded_value = _decode_result(cached_data, field_name)
                    entity_field = FIELD_DECODERS.get(field_name, (field_name, []))[0]
                    if hasattr(entity, entity_field):
                        setattr(
                            entity,
                            entity_field,
                            FieldResult(value=decoded_value, success=True),
                        )
                except Exception:
                    # If decode fails, re-fetch
                    remaining_calls.append(call)
                    remaining_entities.append(entity)
            else:
                remaining_calls.append(call)
                remaining_entities.append(entity)

        return remaining_calls, remaining_entities

    def _execute_with_retry(self, calls: list[PendingCall]) -> list[CallResult]:
        """Execute calls with retry logic."""
        # Create Web3 provider adapter
        w3 = self._lib.w3

        class _Web3Adapter:
            def eth_call(self, tx: dict[str, Any], block: str) -> bytes:
                result = w3.eth.call(tx, block)  # type: ignore[arg-type]
                return bytes(result)

        executor = MulticallExecutor(_Web3Adapter(), self._lib.config.multicall)

        # Strict mode is used by setup fail-fast stages and must not retry
        # multicall batch execution failures.
        if self._strict:
            return executor.execute(calls, fail_fast=True)

        strategy = RetryStrategy(
            max_retries=self._lib.config.multicall.max_retries,
            delay_base=self._lib.config.multicall.retry_delay_base,
        )

        def execute_fn() -> list[CallResult]:
            return executor.execute(calls)

        try:
            return with_retry(execute_fn, strategy)
        except Exception as e:
            if self._strict:
                raise
            # If all retries fail, return failure results for all calls
            return [CallResult(success=False, data=b"", error=str(e)) for _ in calls]

    def _populate_result(self, entity: Any, call: PendingCall, result: CallResult) -> None:
        """Populate an entity field with a call result."""
        if call.cache_key is None:
            return

        field_name = _extract_field_name(call.cache_key)
        entity_field = FIELD_DECODERS.get(field_name, (field_name, []))[0]

        if not hasattr(entity, entity_field):
            return

        if result.success:
            try:
                decoded_value = _decode_result(result.data, field_name)
                setattr(entity, entity_field, FieldResult(value=decoded_value, success=True))
            except Exception as e:
                setattr(
                    entity,
                    entity_field,
                    FieldResult(success=False, error=f"Decode error: {e}"),
                )
        else:
            error_msg = result.error or "Call reverted"
            setattr(entity, entity_field, FieldResult(success=False, error=error_msg))

    def _update_static_cache(
        self,
        call: PendingCall,
        data: bytes,
        entity: Any,
        cache: StaticCache,
        *,
        _no_commit: bool = False,
    ) -> None:
        """Update static cache with decoded value."""
        if call.cache_key is None:
            return

        field_name = _extract_field_name(call.cache_key)
        parts = call.cache_key.split(":")
        if len(parts) < 3:
            return

        chain_id = int(parts[0])
        address = parts[1]

        # Decode the value
        try:
            decoded_value = _decode_result(data, field_name)
        except Exception:
            return

        # Use entity type to determine which cache table to update
        from offchain_lib.cache.static import TokenData, V2PairData, V3PoolData
        from offchain_lib.entities.token import Token
        from offchain_lib.entities.v2_pair import V2Pair
        from offchain_lib.entities.v3_pool import V3Pool

        if isinstance(entity, Token) and field_name in ("symbol", "decimals", "name"):
            existing = cache.get_token(chain_id, address)
            if existing is None:
                # Create with placeholder values for missing fields
                token_data = TokenData(
                    chain_id=chain_id,
                    address=address,
                    symbol=decoded_value if field_name == "symbol" else "",
                    name=decoded_value if field_name == "name" else "",
                    decimals=decoded_value if field_name == "decimals" else 0,
                )
            else:
                # Update existing
                token_data = TokenData(
                    chain_id=chain_id,
                    address=address,
                    symbol=decoded_value if field_name == "symbol" else existing.symbol,
                    name=decoded_value if field_name == "name" else existing.name,
                    decimals=decoded_value if field_name == "decimals" else existing.decimals,
                )
            cache.set_token(token_data, _no_commit=_no_commit)

        elif isinstance(entity, V2Pair) and field_name in ("token0", "token1"):
            existing = cache.get_v2_pair(chain_id, address)
            if existing is None:
                pair_data = V2PairData(
                    chain_id=chain_id,
                    address=address,
                    token0=decoded_value if field_name == "token0" else "",
                    token1=decoded_value if field_name == "token1" else "",
                    factory="",  # Will be filled when factory is queried
                )
            else:
                pair_data = V2PairData(
                    chain_id=chain_id,
                    address=address,
                    token0=decoded_value if field_name == "token0" else existing.token0,
                    token1=decoded_value if field_name == "token1" else existing.token1,
                    factory=existing.factory,
                )
            cache.set_v2_pair(pair_data, _no_commit=_no_commit)

        elif isinstance(entity, V3Pool) and field_name in ("token0", "token1", "fee"):
            existing = cache.get_v3_pool(chain_id, address)
            if existing is None:
                pool_data = V3PoolData(
                    chain_id=chain_id,
                    address=address,
                    token0=decoded_value if field_name == "token0" else "",
                    token1=decoded_value if field_name == "token1" else "",
                    fee=decoded_value if field_name == "fee" else 0,
                    tick_spacing=0,  # Will be filled when queried
                    factory="",
                )
            else:
                pool_data = V3PoolData(
                    chain_id=chain_id,
                    address=address,
                    token0=decoded_value if field_name == "token0" else existing.token0,
                    token1=decoded_value if field_name == "token1" else existing.token1,
                    fee=decoded_value if field_name == "fee" else existing.fee,
                    tick_spacing=existing.tick_spacing,
                    factory=existing.factory,
                )
            cache.set_v3_pool(pool_data, _no_commit=_no_commit)

    def _execute_price_calls(self) -> None:
        """Execute price calls (placeholder for Phase 4)."""
        # Phase 4 will implement actual price fetching from external sources
        # For now, mark all price fields as not available
        for price_data, entity in zip(self._price_calls, self._price_call_entities, strict=True):
            if entity is not None and hasattr(entity, "price_usd"):
                setattr(
                    entity,
                    "price_usd",
                    FieldResult(success=False, error="Price fetching not yet implemented"),
                )
