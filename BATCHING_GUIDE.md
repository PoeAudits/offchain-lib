# Batching Best Practices Guide

A comprehensive guide to efficiently batching RPC calls with offchain-lib.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Batching Patterns](#batching-patterns)
- [Cache Integration](#cache-integration)
- [Performance Optimization](#performance-optimization)
- [Configuration Tuning](#configuration-tuning)
- [Error Handling](#error-handling)
- [Troubleshooting](#troubleshooting)

---

## Overview

offchain-lib uses Multicall3 to aggregate multiple contract calls into a single RPC request, dramatically reducing network overhead. The library automatically:

1. **Collects calls** during a batch context
2. **Checks caches** (static for immutable data, dynamic for time-sensitive data)
3. **Executes remaining calls** via Multicall3
4. **Populates results** back to entities
5. **Updates caches** for future calls

**Performance impact:**

| Calls | Without Batching | With Batching | Speedup |
|-------|------------------|---------------|---------|
| 10 | 10 requests | 1 request | 10x |
| 100 | 100 requests | 1 request | 100x |
| 1000 | 1000 requests | 10 requests | 100x |

---

## Quick Start

### Basic Batching

```python
from offchain_lib import connect

lib = connect("http://localhost:8545")

# All calls within the batch context are collected and executed together
with lib.batch() as batch:
    weth = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
    weth.get_symbol().get_decimals().get_balance_of("0x1234...")
    
    usdc = batch.token("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48")
    usdc.get_symbol().get_decimals()

# Results available after context exit
print(weth.symbol_value)      # "WETH"
print(weth.decimals_value)    # 18
print(usdc.symbol_value)      # "USDC"
```

### Method Chaining

All query methods return `self`, enabling fluent method chaining:

```python
with lib.batch() as batch:
    # Chain multiple calls on the same entity
    token = batch.token(address).get_symbol().get_decimals().get_name()
    
    # Create multiple entities with chained calls
    tokens = [
        batch.token(addr).get_symbol().get_decimals()
        for addr in addresses
    ]
```

---

## Batching Patterns

### Pattern 1: Explicit Batching (Recommended)

Use explicit batch contexts for maximum control and efficiency:

```python
with lib.batch() as batch:
    # Queue all calls
    tokens = []
    for address in token_addresses:
        token = batch.token(address)
        token.get_symbol().get_decimals().get_total_supply()
        tokens.append(token)
    
    pairs = []
    for address in pair_addresses:
        pair = batch.v2_pair(address)
        pair.get_reserves().get_token0().get_token1()
        pairs.append(pair)

# All calls executed in minimal RPC requests
# Access results
for token in tokens:
    print(f"{token.symbol_value}: {token.decimals_value} decimals")
```

**Benefits:**
- Clear execution boundary
- Maximum batching efficiency
- Predictable performance
- Easy to reason about

### Pattern 2: Auto-Batching (Convenience)

For simple use cases, the library auto-executes when you access values:

```python
# No explicit context manager needed
token = lib.token(address)
token.get_symbol().get_decimals()

# Auto-executes batch when accessing value
print(token.symbol_value)
```

**When to use:**
- Single entity queries
- REPL/debugging sessions
- Quick prototyping

**Avoid for:**
- Multiple entities (inefficient)
- Performance-critical code
- Production workloads

### Pattern 3: Nested Entity Queries

Query related entities in a single batch:

```python
with lib.batch() as batch:
    # Get pair info
    pair = batch.v2_pair(pair_address)
    pair.get_token0().get_token1().get_reserves()

# After batch executes, use pair info to query tokens
with lib.batch() as batch:
    token0 = batch.token(pair.token0_value)
    token1 = batch.token(pair.token1_value)
    token0.get_symbol().get_decimals()
    token1.get_symbol().get_decimals()

print(f"{token0.symbol_value}/{token1.symbol_value}")
```

### Pattern 4: Batch Multiple Entity Types

Mix different entity types in a single batch:

```python
with lib.batch() as batch:
    # Tokens
    weth = batch.token(WETH_ADDRESS).get_symbol().get_decimals()
    usdc = batch.token(USDC_ADDRESS).get_symbol().get_decimals()
    
    # V2 Pairs
    weth_usdc_v2 = batch.v2_pair(V2_PAIR_ADDRESS).get_reserves()
    
    # V3 Pools
    weth_usdc_v3 = batch.v3_pool(V3_POOL_ADDRESS).get_slot0().get_liquidity()

# All executed together
print(f"V2 Reserves: {weth_usdc_v2.reserve0_value}, {weth_usdc_v2.reserve1_value}")
print(f"V3 Liquidity: {weth_usdc_v3.liquidity_value}")
```

### Pattern 5: Large-Scale Data Collection

For collecting data on many entities:

```python
# Process in chunks to manage memory
CHUNK_SIZE = 500

all_results = []
for i in range(0, len(addresses), CHUNK_SIZE):
    chunk = addresses[i:i + CHUNK_SIZE]
    
    with lib.batch() as batch:
        tokens = [
            batch.token(addr).get_symbol().get_decimals().get_total_supply()
            for addr in chunk
        ]
    
    # Process results immediately to free memory
    for token in tokens:
        if token.symbol.ok and token.decimals.ok:
            all_results.append({
                "address": token.address,
                "symbol": token.symbol_value,
                "decimals": token.decimals_value,
            })
```

---

## Cache Integration

### Understanding Cache Types

offchain-lib uses two cache tiers:

| Cache Type | Data | TTL | Examples |
|------------|------|-----|----------|
| **Static** | Immutable | Forever | symbol, decimals, name, token0, token1, fee |
| **Dynamic** | Time-sensitive | 5 min (default) | balances, reserves, liquidity, totalSupply |

### Cache-Aware Querying

The library automatically checks caches before making RPC calls:

```python
# First call: fetches from RPC, caches result
with lib.batch() as batch:
    token = batch.token(address).get_symbol().get_decimals()
# symbol and decimals now cached

# Second call: instant cache hit, no RPC needed
with lib.batch() as batch:
    token = batch.token(address).get_symbol().get_decimals()
```

### Forcing Fresh Data

For time-sensitive queries where you need fresh data:

```python
from offchain_lib import Config, CacheConfig

# Short TTL for real-time applications
config = Config(
    cache=CacheConfig(
        dynamic_ttl_seconds=30,  # 30 second TTL
    )
)
lib = connect("http://localhost:8545", config=config)
```

### Cache Warm-Up Strategy

Pre-populate cache for frequently accessed entities:

```python
# Warm up cache on startup
def warm_cache(lib, token_addresses: list[str]):
    """Pre-fetch common token data into cache."""
    with lib.batch() as batch:
        for addr in token_addresses:
            batch.token(addr).get_symbol().get_decimals().get_name()
    # All static data now cached for future use

# Common tokens cache
COMMON_TOKENS = [
    "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",  # WETH
    "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",  # USDC
    "0xdAC17F958D2ee523a2206206994597C13D831ec7",  # USDT
    # ... more tokens
]

warm_cache(lib, COMMON_TOKENS)
```

---

## Performance Optimization

### 1. Maximize Batch Size

Group as many calls as possible in a single batch:

```python
# GOOD: All calls in one batch
with lib.batch() as batch:
    tokens = [batch.token(addr).get_symbol() for addr in addresses]

# BAD: Separate batches (more RPC requests)
for addr in addresses:
    with lib.batch() as batch:
        token = batch.token(addr).get_symbol()
```

### 2. Minimize Redundant Queries

Don't query the same data twice:

```python
# GOOD: Query once, reuse result
with lib.batch() as batch:
    token = batch.token(address).get_symbol().get_decimals()

symbol = token.symbol_value  # Use cached result
decimals = token.decimals_value

# BAD: Querying same field multiple times
with lib.batch() as batch:
    batch.token(address).get_symbol()
with lib.batch() as batch:
    batch.token(address).get_symbol()  # Unnecessary
```

### 3. Leverage Static Cache

Query immutable data first, then time-sensitive data:

```python
# Phase 1: Get static data (cached after first run)
with lib.batch() as batch:
    tokens = [
        batch.token(addr).get_symbol().get_decimals()
        for addr in addresses
    ]

# Phase 2: Get dynamic data (uses cache for symbol/decimals)
with lib.batch() as batch:
    for token in tokens:
        # Only balance needs RPC, symbol/decimals from cache
        batch.token(token.address).get_symbol().get_decimals().get_balance_of(holder)
```

### 4. Use Appropriate Batch Sizes

Configure batch size based on your RPC provider:

```python
from offchain_lib import Config, MulticallConfig

# For rate-limited public RPCs
config = Config(
    multicall=MulticallConfig(
        batch_size=50,  # Smaller batches
    )
)

# For dedicated nodes
config = Config(
    multicall=MulticallConfig(
        batch_size=200,  # Larger batches
    )
)
```

### 5. Parallel Processing with Multiple Batches

For very large datasets, use multiple parallel connections:

```python
import concurrent.futures
from offchain_lib import connect

def process_chunk(chunk: list[str]) -> list[dict]:
    lib = connect("http://localhost:8545")
    with lib.batch() as batch:
        tokens = [batch.token(addr).get_symbol().get_decimals() for addr in chunk]
    return [{"symbol": t.symbol_value, "decimals": t.decimals_value} for t in tokens]

# Split into chunks and process in parallel
chunks = [addresses[i:i+100] for i in range(0, len(addresses), 100)]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(process_chunk, chunks))
```

---

## Configuration Tuning

### For High-Throughput Applications

```python
from offchain_lib import connect, Config, MulticallConfig, CacheConfig

config = Config(
    multicall=MulticallConfig(
        batch_size=200,        # More calls per request
        max_retries=5,         # More retry attempts
        retry_delay_base=0.5,  # Faster initial retry
    ),
    cache=CacheConfig(
        dynamic_ttl_seconds=60,  # Shorter TTL for fresher data
    ),
)

lib = connect("http://localhost:8545", config=config)
```

### For Rate-Limited RPCs

```python
config = Config(
    multicall=MulticallConfig(
        batch_size=50,         # Smaller batches to avoid rate limits
        max_retries=5,         # More retries for rate limit recovery
        retry_delay_base=2.0,  # Longer delay between retries
    ),
    cache=CacheConfig(
        dynamic_ttl_seconds=600,  # Longer TTL to reduce RPC calls
    ),
)
```

### For Development/Testing

```python
config = Config(
    cache=CacheConfig(
        dynamic_ttl_seconds=86400,  # 1 day TTL
    ),
)
```

---

## Error Handling

### Checking Query Success

Always check if a query succeeded before using the value:

```python
with lib.batch() as batch:
    token = batch.token(address).get_symbol().get_balance_of(holder)

# Method 1: Check .ok property
if token.symbol.ok:
    print(f"Symbol: {token.symbol.value}")
else:
    print(f"Symbol query failed: {token.symbol.error}")

# Method 2: Use try/except with convenience properties
try:
    print(f"Symbol: {token.symbol_value}")
except RuntimeError as e:
    print(f"Query failed: {e}")
except AttributeError:
    print("Field was not queried")
```

### Handling Partial Failures

Individual calls can fail without affecting others:

```python
with lib.batch() as batch:
    tokens = [batch.token(addr).get_symbol().get_decimals() for addr in addresses]

successful = []
failed = []

for token in tokens:
    if token.symbol.ok and token.decimals.ok:
        successful.append({
            "address": token.address,
            "symbol": token.symbol_value,
            "decimals": token.decimals_value,
        })
    else:
        failed.append({
            "address": token.address,
            "error": token.symbol.error or token.decimals.error,
        })

print(f"Successful: {len(successful)}, Failed: {len(failed)}")
```

### Retry Behavior

The library automatically retries failed batches with exponential backoff:

- **Attempt 1**: Immediate
- **Attempt 2**: 1-1.25s delay
- **Attempt 3**: 2-2.5s delay
- **Attempt 4**: 4-5s delay

Configure retry behavior:

```python
config = Config(
    multicall=MulticallConfig(
        max_retries=5,         # Increase from default 3
        retry_delay_base=2.0,  # Double the base delay
    ),
)
```

---

## Troubleshooting

### Issue: Slow Performance

**Symptoms:** Batch execution taking longer than expected.

**Solutions:**

1. **Check cache hit rate** - Enable debug logging:
   ```python
   from offchain_lib import configure_logging
   import logging
   configure_logging(level=logging.DEBUG)
   ```

2. **Increase batch size** - Reduce number of RPC requests:
   ```python
   config = Config(multicall=MulticallConfig(batch_size=200))
   ```

3. **Verify RPC performance** - Test direct RPC latency

### Issue: High RPC Usage

**Symptoms:** More RPC calls than expected.

**Solutions:**

1. **Ensure batching is used** - Check for accidental auto-execution:
   ```python
   # BAD: Auto-executes on each iteration
   for addr in addresses:
       lib.token(addr).get_symbol().symbol_value
   
   # GOOD: Single batch
   with lib.batch() as batch:
       tokens = [batch.token(addr).get_symbol() for addr in addresses]
   ```

2. **Increase cache TTL** - Reduce cache misses:
   ```python
   config = Config(cache=CacheConfig(dynamic_ttl_seconds=600))
   ```

3. **Pre-warm cache** - Cache static data on startup

### Issue: Rate Limiting

**Symptoms:** Requests failing with rate limit errors.

**Solutions:**

1. **Reduce batch size**:
   ```python
   config = Config(multicall=MulticallConfig(batch_size=25))
   ```

2. **Increase retry delay**:
   ```python
   config = Config(multicall=MulticallConfig(retry_delay_base=3.0))
   ```

3. **Add delays between batches**:
   ```python
   import time
   
   for chunk in chunks:
       with lib.batch() as batch:
           # ... process chunk
       time.sleep(1)  # Rate limit protection
   ```

### Issue: Memory Usage

**Symptoms:** High memory consumption with large datasets.

**Solutions:**

1. **Process in chunks**:
   ```python
   for i in range(0, len(addresses), 500):
       chunk = addresses[i:i+500]
       with lib.batch() as batch:
           tokens = [batch.token(addr).get_symbol() for addr in chunk]
       # Process and clear tokens
       process(tokens)
       del tokens
   ```

2. **Use generators** - Don't hold all results in memory

### Issue: Entity Reuse Warning

**Symptoms:** Log warning about "Entity bound to completed batch".

**Cause:** Querying an entity after its batch has executed.

**Solution:** Create new entities for new batches:

```python
# BAD: Reusing entity across batches
with lib.batch() as batch:
    token = batch.token(address).get_symbol()

token.get_decimals()  # Warning! Creates new batch

# GOOD: Create new entity
with lib.batch() as batch:
    token = batch.token(address).get_symbol()

with lib.batch() as batch:
    token = batch.token(address).get_decimals()  # New entity
```

---

## Summary of Best Practices

1. **Always use explicit batch contexts** for production code
2. **Maximize calls per batch** - group related queries together
3. **Leverage caching** - query static data first, let it cache
4. **Check query success** before accessing values
5. **Configure appropriately** for your RPC provider
6. **Process large datasets in chunks** to manage memory
7. **Pre-warm cache** for frequently accessed entities
8. **Monitor performance** with debug logging when needed

---

## Quick Reference

```python
from offchain_lib import connect, Config, MulticallConfig, CacheConfig

# Configure
config = Config(
    multicall=MulticallConfig(
        batch_size=100,      # Calls per RPC request
        max_retries=3,       # Retry attempts
        retry_delay_base=1.0 # Initial retry delay
    ),
    cache=CacheConfig(
        dynamic_ttl_seconds=300,  # Dynamic cache TTL
    ),
)

lib = connect("http://localhost:8545", config=config)

# Batch calls
with lib.batch() as batch:
    token = batch.token(address).get_symbol().get_decimals()
    pair = batch.v2_pair(pair_addr).get_reserves()

# Access results (after batch exit)
if token.symbol.ok:
    print(token.symbol_value)

# Check for errors
if not token.balance.success:
    print(f"Error: {token.balance.error}")
```
