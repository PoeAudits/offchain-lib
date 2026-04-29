# offchain-lib Integration Guide

A comprehensive guide to using the offchain-lib Python library for efficient off-chain Ethereum data gathering with automatic batching, typed results, intelligent caching, and multi-source pricing.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Core Concepts](#core-concepts)
3. [Configuration](#configuration)
4. [Usage Patterns](#usage-patterns)
5. [Working with Entities](#working-with-entities)
6. [Error Handling](#error-handling)
7. [Logging](#logging)
8. [Advanced Usage](#advanced-usage)
9. [Complete Examples](#complete-examples)

---

## Quick Start

### Installation

```bash
# Install using pip
pip install offchain-lib

# Or using uv
uv pip install offchain-lib
```

### Basic Usage

The library supports two usage patterns: **explicit batching** (recommended for maximum performance) and **direct queries** (convenient for simple use cases).

#### Pattern 1: Explicit Batching (Recommended)

```python
from offchain_lib import connect

# Connect to an Ethereum node
lib = connect("http://localhost:8545")

# Create a batch context and query data
with lib.batch() as batch:
    weth = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
    # Use a real address (e.g., Vitalik's address) or replace with your own
    weth.get_symbol().get_decimals().get_balance_of("0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045")
    
# Access results after batch execution
print(f"Symbol: {weth.symbol_value}")
print(f"Decimals: {weth.decimals_value}")
print(f"Balance: {weth.balance_value}")
```

#### Pattern 2: Direct Queries (Auto-Batching)

```python
from offchain_lib import connect

# Connect to an Ethereum node
lib = connect("http://localhost:8545")

# Use direct query API (auto-batches internally)
weth = lib.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
weth.get_symbol().get_decimals().get_balance_of("0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045")

# Results are auto-populated when accessed
print(f"Symbol: {weth.symbol_value}")  # Triggers batch execution
print(f"Decimals: {weth.decimals_value}")
print(f"Balance: {weth.balance_value}")
```

**When to use each pattern:**
- **Explicit batching**: Use when querying multiple entities for maximum RPC efficiency
- **Direct queries**: Use for quick one-off queries or when convenience is more important than optimization

---

## Core Concepts

### 1. Connection

The library provides two ways to connect to an Ethereum node:

#### Using `connect()` function (recommended)

```python
from offchain_lib import connect

lib = connect(
    rpc_url="http://localhost:8545",
    chain_id=1,  # Optional, defaults to 1 (Ethereum mainnet)
    config=None  # Optional, defaults to Config()
)
```

#### Using `OffchainLib` class directly

```python
from offchain_lib import OffchainLib

lib = OffchainLib(
    rpc_url="http://localhost:8545",
    chain_id=1,
    config=None
)
```

### 2. BatchContext

The `BatchContext` is the core orchestrator that collects calls, checks cache, executes via multicall, and populates results.

**Explicit Batch Context (Recommended for Multiple Entities):**

```python
with lib.batch() as batch:
    # Queue calls within this context
    token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")  # WETH
    token.get_symbol()
    # Results are populated automatically on context exit
```

**Auto-Batch Context (Convenient for Single Entities):**

```python
# No explicit context manager needed
token = lib.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")  # WETH
token.get_symbol()
# Batch automatically executes when you access results
print(token.symbol_value)
```

**Key Features:**
- Automatic batching of RPC calls
- Intelligent caching (static and dynamic)
- Automatic retry with configurable strategy
- Results populated when context exits (explicit) or when accessed (auto-batch)
- **Entity Reuse**: Entities can be reused across multiple batches with automatic rebinding (with warning)

### 3. Entities

Entities represent on-chain contracts with typed fields and chainable query methods. Each field is wrapped in a `FieldResult` for explicit success/failure tracking.

**Available entities:**
- **Token** - ERC20 tokens
- **V2Pair** - Uniswap V2 pairs
- **V3Pool** - Uniswap V3 pools

### 4. FieldResult

Every entity field is wrapped in a `FieldResult` that tracks query status:

```python
@dataclass
class FieldResult(Generic[T]):
    value: T | NotQueried  # The actual value or NOT_QUERIED sentinel
    success: bool          # Whether the query succeeded
    error: str | None      # Error message if failed
    
    @property
    def ok(self) -> bool:  # True if success and value is set
        return self.success and not isinstance(self.value, NotQueried)
```

---

## Configuration

### Config Classes

The library uses four dataclasses for configuration:

#### `Config` - Main configuration

```python
from offchain_lib import Config, CacheConfig, MulticallConfig, PricingConfig, GraphConfig

config = Config(
    cache=CacheConfig(),
    multicall=MulticallConfig(),
    pricing=PricingConfig(),
    graph=GraphConfig()
)

lib = connect("http://localhost:8545", config=config)
```

#### `CacheConfig` - Cache settings

```python
from pathlib import Path
from offchain_lib import CacheConfig

cache_config = CacheConfig(
    db_path=Path("~/.cache/offchain-lib/cache.db"),  # None = use XDG default
    dynamic_ttl_seconds=300,  # 5 minutes (for balances, reserves, etc.)
    price_ttl_seconds=60      # 1 minute (for price data)
)
```

#### `MulticallConfig` - Multicall settings

```python
from offchain_lib import MulticallConfig

multicall_config = MulticallConfig(
    address="0xcA11bde05977b3631167028862bE2a173976CA11",  # Multicall3
    batch_size=100,           # Number of calls per batch
    max_retries=3,            # Maximum retry attempts
    retry_delay_base=1.0      # Base delay between retries (exponential backoff)
)
```

#### `PricingConfig` - Price source settings

```python
from offchain_lib import PricingConfig

pricing_config = PricingConfig(
    sources=["defillama", "coingecko", "uniswap_v3"],  # Price sources
    outlier_threshold_pct=20.0,   # Outlier detection threshold
    min_sources=1,                 # Minimum sources required
    coingecko_api_key=None,       # Optional API keys
    defillama_api_key=None
)
```

#### `GraphConfig` - The Graph configuration

```python
from offchain_lib import GraphConfig

graph_config = GraphConfig(
    v2_subgraph_url="https://gateway.thegraph.com/api/subgraphs/id/A3Np3RQbaBA6oKJgiwDJeo5T3zrYfGHPWFYayMwtNDum",  # Uniswap V2 subgraph
    v3_subgraph_url="https://gateway.thegraph.com/api/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV",  # Uniswap V3 subgraph
    api_key=None,                 # Optional Graph API key
    timeout_seconds=30            # GraphQL query timeout
)
```

### Complete Configuration Example

```python
from pathlib import Path
from offchain_lib import connect, Config, CacheConfig, MulticallConfig, PricingConfig, GraphConfig

config = Config(
    cache=CacheConfig(
        db_path=Path("./cache.db"),
        dynamic_ttl_seconds=600,
        price_ttl_seconds=120
    ),
    multicall=MulticallConfig(
        batch_size=50,
        max_retries=5,
        retry_delay_base=2.0
    ),
    pricing=PricingConfig(
        sources=["defillama", "coingecko"],
        min_sources=2,
        coingecko_api_key="your_api_key_here"
    ),
    graph=GraphConfig(
        api_key="your_graph_api_key",
        timeout_seconds=60
    )
)

lib = connect("http://localhost:8545", chain_id=1, config=config)
```

---

## Usage Patterns

The library supports multiple usage patterns to fit different needs.

### Pattern Comparison

| Pattern | Use Case | Performance | Code Simplicity |
|---------|----------|-------------|-----------------|
| Explicit Batching | Multiple entities | ⭐⭐⭐ Best | ⭐⭐ Good |
| Direct Queries | Single entity | ⭐⭐ Good | ⭐⭐⭐ Best |
| Entity Reuse | Sequential batches | ⭐⭐ Good | ⭐⭐ Good |

### Explicit Batching (Recommended for Multiple Entities)

Use this pattern when querying multiple entities for maximum RPC efficiency:

```python
from offchain_lib import connect

lib = connect("http://localhost:8545")

with lib.batch() as batch:
    # Query multiple tokens in one batch
    weth = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
    usdc = batch.token("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48")
    
    # Chain queries
    weth.get_symbol().get_decimals()
    usdc.get_symbol().get_decimals()

# Results available after batch execution
print(f"WETH: {weth.symbol_value} ({weth.decimals_value} decimals)")
print(f"USDC: {usdc.symbol_value} ({usdc.decimals_value} decimals)")
```

**Advantages:**
- Maximum RPC efficiency (all calls in single multicall)
- Explicit control over when batches execute
- Best for querying many entities

### Direct Queries (Auto-Batching)

Use this pattern for quick one-off queries:

```python
from offchain_lib import connect

lib = connect("http://localhost:8545")

# No explicit batch context needed
weth = lib.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
weth.get_symbol().get_decimals()

# Batch auto-executes when accessing results
print(f"Symbol: {weth.symbol_value}")
print(f"Decimals: {weth.decimals_value}")
```

**Advantages:**
- Simpler, more intuitive code
- No need to manage batch contexts
- Ideal for quick scripts and single entity queries

**Note:** Each entity created with `lib.token()`, `lib.v2_pair()`, or `lib.v3_pool()` gets its own auto-batch context.

### Entity Reuse Across Batches

Entities can be reused across multiple batch contexts with automatic rebinding:

```python
from offchain_lib import connect

lib = connect("http://localhost:8545")

# First batch
with lib.batch() as batch1:
    token = batch1.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
    token.get_symbol()

print(f"Batch 1 - Symbol: {token.symbol_value}")

# Reuse entity in second batch (auto-rebinds with warning)
with lib.batch() as batch2:
    token.get_decimals()  # Automatically rebinds to new batch

print(f"Batch 2 - Decimals: {token.decimals_value}")
```

**Note:** The library will log a warning when auto-rebinding occurs. For best performance, create new entity instances in each batch.

### Mixed Pattern

You can mix explicit batching and direct queries:

```python
from offchain_lib import connect

lib = connect("http://localhost:8545")

# Use explicit batch for multiple queries
with lib.batch() as batch:
    weth = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
    weth.get_symbol().get_decimals()

print(f"WETH: {weth.symbol_value}")

# Use direct query for one-off lookup
usdc = lib.token("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48")
usdc.get_symbol()
print(f"USDC: {usdc.symbol_value}")
```

---

## Working with Entities

### Token (ERC20)

The `Token` entity provides access to ERC20 token data.

#### Available Fields

| Field | Type | Cache Type | Description |
|-------|------|------------|-------------|
| `symbol` | `str` | STATIC | Token symbol (e.g., "WETH") |
| `decimals` | `int` | STATIC | Number of decimals |
| `name` | `str` | STATIC | Token name |
| `balance` | `int` | DYNAMIC | Balance for specific holder |
| `total_supply` | `int` | DYNAMIC | Total token supply |
| `price_usd` | `float` | DYNAMIC | USD price (from external sources) |

#### Query Methods

All query methods return `self` for method chaining:

```python
with lib.batch() as batch:
    token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
    
    # Chain multiple queries
    token.get_symbol().get_decimals().get_name()
    
    # Query dynamic data
    token.get_balance_of("0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb")
    token.get_total_supply()
    
    # Query price (from external sources)
    token.get_price()  # Uses default sources
    token.get_price(sources=["defillama"])  # Specify sources
```

#### Accessing Results

**Method 1: Using `*_value` properties (raises on error)**

```python
try:
    symbol = token.symbol_value      # Raises AttributeError if not queried
    decimals = token.decimals_value  # Raises RuntimeError if failed
    name = token.name_value
    balance = token.balance_value
    supply = token.total_supply_value
    price = token.price_usd_value
except AttributeError as e:
    print(f"Field not queried: {e}")
except RuntimeError as e:
    print(f"Query failed: {e}")
```

**Method 2: Checking FieldResult directly**

```python
# Check if query succeeded
if token.symbol.ok:
    print(f"Symbol: {token.symbol.value}")
else:
    print(f"Symbol query failed: {token.symbol.error}")

# Check individual status
if token.balance.success:
    print(f"Balance: {token.balance.value}")
if not token.price_usd.success:
    print(f"Price unavailable: {token.price_usd.error}")
```

#### Complete Token Example

```python
from offchain_lib import connect

lib = connect("http://localhost:8545")

# WETH address
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
HOLDER = "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"

with lib.batch() as batch:
    weth = batch.token(WETH)
    weth.get_symbol().get_decimals().get_name()
    weth.get_balance_of(HOLDER).get_total_supply()

# Access results
print(f"Token: {weth.name_value} ({weth.symbol_value})")
print(f"Decimals: {weth.decimals_value}")
print(f"Total Supply: {weth.total_supply_value / 10**weth.decimals_value}")
print(f"Holder Balance: {weth.balance_value / 10**weth.decimals_value}")
```

### V2Pair (Uniswap V2)

The `V2Pair` entity provides access to Uniswap V2 pair data.

#### Available Fields

| Field | Type | Cache Type | Description |
|-------|------|------------|-------------|
| `token0` | `str` | STATIC | Address of token0 |
| `token1` | `str` | STATIC | Address of token1 |
| `reserves` | `tuple[int, int, int]` | DYNAMIC | (reserve0, reserve1, blockTimestampLast) |
| `total_supply` | `int` | DYNAMIC | Total LP token supply |
| `value_usd` | `float` | DYNAMIC | Total pool value in USD |

#### Query Methods

```python
with lib.batch() as batch:
    pair = batch.v2_pair("0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc")
    
    # Query static data
    pair.get_token0().get_token1()
    
    # Query dynamic data
    pair.get_reserves().get_total_supply()
```

#### Accessing Results

```python
# Using value properties
token0_addr = pair.token0_value
token1_addr = pair.token1_value
reserve0, reserve1, timestamp = pair.reserves_value

# Using convenience properties for reserves
reserve0 = pair.reserve0
reserve1 = pair.reserve1
last_update = pair.block_timestamp_last

# Check field status
if pair.reserves.ok:
    print(f"Reserves: {pair.reserve0}, {pair.reserve1}")
```

#### Complete V2Pair Example

```python
from offchain_lib import connect

lib = connect("http://localhost:8545")

# USDC-ETH pair on Uniswap V2
PAIR = "0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"

with lib.batch() as batch:
    pair = batch.v2_pair(PAIR)
    pair.get_token0().get_token1().get_reserves()
    
    # Also query token details
    token0 = batch.token(pair.token0_value)
    token0.get_symbol().get_decimals()
    
    token1 = batch.token(pair.token1_value)
    token1.get_symbol().get_decimals()

# Calculate reserves in human-readable format
reserve0_human = pair.reserve0 / 10**token0.decimals_value
reserve1_human = pair.reserve1 / 10**token1.decimals_value

print(f"Pair: {token0.symbol_value}-{token1.symbol_value}")
print(f"Reserve {token0.symbol_value}: {reserve0_human:,.2f}")
print(f"Reserve {token1.symbol_value}: {reserve1_human:,.2f}")
print(f"Last updated: block timestamp {pair.block_timestamp_last}")
```

### V3Pool (Uniswap V3)

The `V3Pool` entity provides access to Uniswap V3 pool data.

#### Available Fields

| Field | Type | Cache Type | Description |
|-------|------|------------|-------------|
| `token0` | `str` | STATIC | Address of token0 |
| `token1` | `str` | STATIC | Address of token1 |
| `fee` | `int` | STATIC | Fee tier (e.g., 3000 = 0.3%) |
| `liquidity` | `int` | DYNAMIC | Current liquidity |
| `slot0` | `Slot0Data` | DYNAMIC | Pool state (price, tick, etc.) |
| `protocol_fees` | `tuple[int, int]` | DYNAMIC | Protocol fees for token0 and token1 |

#### Slot0Data Structure

```python
@dataclass
class Slot0Data:
    sqrt_price_x96: int           # Current price as sqrt(price) * 2^96
    tick: int                      # Current tick
    observation_index: int         # Index of last oracle observation
    observation_cardinality: int   # Current max observations
    observation_cardinality_next: int  # Next max observations
    fee_protocol: int              # Protocol fee
    unlocked: bool                 # Whether pool is unlocked
```

#### Query Methods

```python
with lib.batch() as batch:
    pool = batch.v3_pool("0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8")
    
    # Query static data
    pool.get_token0().get_token1().get_fee()
    
    # Query dynamic data
    pool.get_liquidity().get_slot0().get_protocol_fees()
```

#### Accessing Results

```python
# Using value properties
token0_addr = pool.token0_value
token1_addr = pool.token1_value
fee_tier = pool.fee_value
liquidity = pool.liquidity_value
slot0 = pool.slot0_value
fees = pool.protocol_fees_value

# Convenience properties for slot0
sqrt_price = pool.sqrt_price_x96
current_tick = pool.tick

# Check field status
if pool.slot0.ok:
    print(f"Current tick: {pool.tick}")
    print(f"Price: {pool.sqrt_price_x96}")
```

#### Complete V3Pool Example

```python
from offchain_lib import connect

lib = connect("http://localhost:8545")

# USDC-ETH 0.3% pool on Uniswap V3
POOL = "0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8"

with lib.batch() as batch:
    pool = batch.v3_pool(POOL)
    pool.get_token0().get_token1().get_fee()
    pool.get_liquidity().get_slot0()
    
    # Query token details
    token0 = batch.token(pool.token0_value)
    token0.get_symbol().get_decimals()
    
    token1 = batch.token(pool.token1_value)
    token1.get_symbol().get_decimals()

# Display pool information
print(f"Pool: {token0.symbol_value}-{token1.symbol_value}")
print(f"Fee Tier: {pool.fee_value / 10000}%")
print(f"Liquidity: {pool.liquidity_value}")
print(f"Current Tick: {pool.tick}")
print(f"sqrt(Price) * 2^96: {pool.sqrt_price_x96}")

# Access full slot0 data
slot0 = pool.slot0_value
print(f"Observation Index: {slot0.observation_index}")
print(f"Unlocked: {slot0.unlocked}")
```

### Working with Multiple Entities

You can query multiple entities in a single batch for maximum efficiency:

```python
from offchain_lib import connect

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

# All results are now available
print(f"Tokens: {weth.symbol_value}, {usdc.symbol_value}")
print(f"V2 Reserves: {v2_pair.reserve0}, {v2_pair.reserve1}")
print(f"V3 Liquidity: {v3_pool.liquidity_value}")
```

---

## Error Handling

The library provides a comprehensive exception hierarchy for different error scenarios.

### Exception Hierarchy

```
OffchainError (base exception)
├── ConfigError (configuration issues)
├── ConnectionError (RPC connection failures)
├── MulticallError (multicall execution failures)
├── CacheError (cache operation failures)
├── PricingError (price fetching failures)
├── EntityError (entity-related errors)
└── GraphQueryError (GraphQL query errors)
```

### Importing Exceptions

```python
from offchain_lib import (
    OffchainError,      # Base for all library errors
    ConfigError,        # Configuration issues
    ConnectionError,    # RPC connection failures
    MulticallError,     # Multicall execution failures
    CacheError,         # Cache operation failures
    PricingError,       # Price fetching failures
    EntityError,        # Entity-related errors
    GraphQueryError,    # GraphQL query errors
)
```

### Exception Details

#### MulticallError

Includes information about failed calls:

```python
try:
    with lib.batch() as batch:
        # ... queries
        pass
except MulticallError as e:
    print(f"Multicall failed: {e}")
    print(f"Failed calls: {e.failed_calls}")
```

#### PricingError

Includes the source that failed:

```python
try:
    with lib.batch() as batch:
        token.get_price(sources=["defillama"])
except PricingError as e:
    print(f"Price fetch failed: {e}")
    print(f"Source: {e.source}")
```

#### GraphQueryError

Includes GraphQL errors:

```python
try:
    # Graph query example
    from offchain_lib import UniswapV2Graph
    graph = UniswapV2Graph(config.graph)
    positions = graph.get_positions("0x...")
except GraphQueryError as e:
    print(f"Graph query failed: {e}")
    print(f"Errors: {e.errors}")
```

### Handling Field Query Errors

There are two approaches to handling field query errors:

#### Approach 1: Try-Except with value properties

```python
with lib.batch() as batch:
    token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")  # WETH
    token.get_symbol().get_decimals()

try:
    symbol = token.symbol_value
    decimals = token.decimals_value
    print(f"{symbol} has {decimals} decimals")
except AttributeError as e:
    print(f"Field not queried: {e}")
except RuntimeError as e:
    print(f"Query failed: {e}")
```

#### Approach 2: Check FieldResult status

```python
with lib.batch() as batch:
    token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")  # WETH
    token.get_symbol().get_decimals()

# Check each field individually
if token.symbol.ok:
    print(f"Symbol: {token.symbol.value}")
else:
    if isinstance(token.symbol.value, NotQueried):
        print("Symbol was not queried")
    elif not token.symbol.success:
        print(f"Symbol query failed: {token.symbol.error}")

if token.decimals.ok:
    print(f"Decimals: {token.decimals.value}")
```

### Complete Error Handling Example

```python
from offchain_lib import (
    connect,
    OffchainError,
    ConnectionError,
    MulticallError,
    EntityError,
    GraphQueryError
)

lib = connect("http://localhost:8545")

try:
    with lib.batch() as batch:
        token = batch.token("0xInvalidAddress")
        token.get_symbol().get_decimals()
    
    # Try to access results
    print(f"Symbol: {token.symbol_value}")
    
except ConnectionError as e:
    print(f"Failed to connect to RPC: {e}")
except MulticallError as e:
    print(f"Batch execution failed: {e}")
    print(f"Failed calls: {e.failed_calls}")
except EntityError as e:
    print(f"Entity error: {e}")
except AttributeError as e:
    print(f"Field not queried: {e}")
except RuntimeError as e:
    print(f"Query failed: {e}")
except OffchainError as e:
    print(f"Library error: {e}")
```

---

## Logging

The library uses Python's standard logging module with configurable output.

### Importing Logging Functions

```python
from offchain_lib import configure_logging, get_logger
import logging
```

### Configuring Logging

```python
# Basic configuration
configure_logging(level=logging.INFO)

# Detailed configuration
configure_logging(
    level=logging.DEBUG,
    format_string="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr  # or any file-like object
)
```

### Log Levels Used by the Library

| Level | Purpose | Example Messages |
|-------|---------|------------------|
| DEBUG | Cache hits, individual call results | "Static cache hits: 5", "Executing 10 RPC calls" |
| INFO | Batch execution summary, price aggregation | "Executing batch: 15 calls, 2 price calls" |
| WARNING | Retries, rate limits, partial failures | "Batch execution: 10 succeeded, 2 failed" |
| ERROR | Failed calls, connection errors | "Failed to connect to RPC endpoint" |

### Using the Logger

```python
from offchain_lib import get_logger

# Get the library logger
logger = get_logger()

# Use in your code
logger.info("Starting data fetch")
logger.debug("Custom debug message")
```

### Complete Logging Example

```python
import logging
from offchain_lib import connect, configure_logging

# Enable detailed logging
configure_logging(level=logging.DEBUG)

lib = connect("http://localhost:8545")

with lib.batch() as batch:
    token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
    token.get_symbol().get_decimals()

# The logger will output:
# 2026-01-05 10:00 - INFO - Executing batch: 2 calls, 0 price calls
# 2026-01-05 10:00 - DEBUG - Static cache hits: 0
# 2026-01-05 10:00 - DEBUG - Executing 2 RPC calls
# 2026-01-05 10:00 - DEBUG - Batch execution: 2 succeeded
# 2026-01-05 10:00 - INFO - Batch execution complete

print(f"Symbol: {token.symbol_value}")
```

---

## Advanced Usage

### Accessing Web3 and Cache

The `OffchainLib` instance provides direct access to Web3 and cache:

```python
lib = connect("http://localhost:8545")

# Access Web3 instance
w3 = lib.w3
block_number = w3.eth.block_number
print(f"Current block: {block_number}")

# Access cache database
cache = lib.cache
conn = cache.connect()
# Use connection for custom cache operations
```

### Custom Cache Path

```python
from pathlib import Path
from offchain_lib import connect, Config, CacheConfig

config = Config(
    cache=CacheConfig(
        db_path=Path("./my_custom_cache.db")
    )
)

lib = connect("http://localhost:8545", config=config)
```

### Retry Configuration

```python
from offchain_lib import connect, Config, MulticallConfig

# Configure aggressive retry strategy
config = Config(
    multicall=MulticallConfig(
        max_retries=10,
        retry_delay_base=2.0  # Exponential backoff starting at 2 seconds
    )
)

lib = connect("http://localhost:8545", config=config)
```

### Cache TTL Configuration

```python
from offchain_lib import connect, Config, CacheConfig

# Customize cache TTL
config = Config(
    cache=CacheConfig(
        dynamic_ttl_seconds=600,  # 10 minutes for dynamic data
        price_ttl_seconds=300      # 5 minutes for price data
    )
)

lib = connect("http://localhost:8545", config=config)
```

### Multiple Chain Support

```python
# Create separate instances for different chains
mainnet = connect("http://localhost:8545", chain_id=1)
polygon = connect("https://polygon-rpc.com", chain_id=137)
arbitrum = connect("https://arb1.arbitrum.io/rpc", chain_id=42161)

# Use them independently
with mainnet.batch() as batch:
    eth_token = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")  # WETH on mainnet
    eth_token.get_symbol()

with polygon.batch() as batch:
    matic_token = batch.token("0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270")  # WMATIC on Polygon
    matic_token.get_symbol()
```

---

## Complete Examples

### Example 1: Portfolio Tracker

Track multiple token balances for a wallet:

```python
from offchain_lib import connect, configure_logging
import logging

configure_logging(level=logging.INFO)

lib = connect("http://localhost:8545")

WALLET = "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"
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

print(f"Portfolio for {WALLET}:\n")
for name, token in tokens.items():
    if token.balance.ok:
        balance_human = token.balance_value / 10**token.decimals_value
        print(f"{token.symbol_value:6} | Balance: {balance_human:>15,.4f}")
    else:
        print(f"{name:6} | Balance: ERROR - {token.balance.error}")
```

### Example 2: Liquidity Pool Dashboard

Monitor multiple Uniswap V2 and V3 pools:

```python
from offchain_lib import connect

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
    
    # Query token metadata
    token_addrs = set()
    for _, pair in v2_pairs:
        token_addrs.add(pair.token0_value)
        token_addrs.add(pair.token1_value)
    for _, pool in v3_pools:
        token_addrs.add(pool.token0_value)
        token_addrs.add(pool.token1_value)
    
    tokens = {}
    for addr in token_addrs:
        t = batch.token(addr)
        t.get_symbol().get_decimals()
        tokens[addr] = t

print("=== Uniswap V2 Pools ===\n")
for name, pair in v2_pairs:
    if pair.reserves.ok:
        token0 = tokens[pair.token0_value]
        token1 = tokens[pair.token1_value]
        reserve0 = pair.reserve0 / 10**token0.decimals_value
        reserve1 = pair.reserve1 / 10**token1.decimals_value
        print(f"{name}")
        print(f"  {token0.symbol_value}: {reserve0:,.2f}")
        print(f"  {token1.symbol_value}: {reserve1:,.2f}")
        print()

print("\n=== Uniswap V3 Pools ===\n")
for name, pool in v3_pools:
    if pool.liquidity.ok:
        token0 = tokens[pool.token0_value]
        token1 = tokens[pool.token1_value]
        print(f"{name}")
        print(f"  Pair: {token0.symbol_value}-{token1.symbol_value}")
        print(f"  Liquidity: {pool.liquidity_value:,}")
        print(f"  Current Tick: {pool.tick}")
        print()
```

### Example 3: Error-Resilient Data Fetching

Handle errors gracefully and continue processing:

```python
from offchain_lib import connect, OffchainError

lib = connect("http://localhost:8545")

TOKENS = [
    "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",  # WETH
    "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",  # USDC
    "0xInvalidAddress",                               # Invalid
    "0x6B175474E89094C44Da98b954EedeAC495271d0F",  # DAI
]

try:
    with lib.batch() as batch:
        tokens = []
        for address in TOKENS:
            token = batch.token(address)
            token.get_symbol().get_decimals().get_name()
            tokens.append(token)
except OffchainError as e:
    print(f"Batch execution error: {e}")

# Process results, handling individual failures
print("Token Results:\n")
for i, token in enumerate(tokens):
    print(f"Token {i+1}: {TOKENS[i]}")
    
    # Check each field
    if token.symbol.ok:
        print(f"  Symbol: {token.symbol.value}")
    else:
        print(f"  Symbol: FAILED - {token.symbol.error}")
    
    if token.decimals.ok:
        print(f"  Decimals: {token.decimals.value}")
    else:
        print(f"  Decimals: FAILED - {token.decimals.error}")
    
    if token.name.ok:
        print(f"  Name: {token.name.value}")
    else:
        print(f"  Name: FAILED - {token.name.error}")
    
    print()
```

### Example 4: Custom Configuration

Use all configuration options together:

```python
from pathlib import Path
import logging
from offchain_lib import (
    connect,
    configure_logging,
    Config,
    CacheConfig,
    MulticallConfig,
    PricingConfig,
    GraphConfig,
)

# Configure logging
configure_logging(level=logging.DEBUG)

# Create custom configuration
config = Config(
    cache=CacheConfig(
        db_path=Path("./data/cache.db"),
        dynamic_ttl_seconds=600,
        price_ttl_seconds=120
    ),
    multicall=MulticallConfig(
        batch_size=50,
        max_retries=5,
        retry_delay_base=2.0
    ),
    pricing=PricingConfig(
        sources=["defillama", "coingecko"],
        outlier_threshold_pct=25.0,
        min_sources=2,
        coingecko_api_key="your_api_key"
    ),
    graph=GraphConfig(
        api_key="your_graph_api_key",
        timeout_seconds=60
    )
)

# Connect with custom config
lib = connect(
    rpc_url="http://localhost:8545",
    chain_id=1,
    config=config
)

# Use the library
with lib.batch() as batch:
    weth = batch.token("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
    weth.get_symbol().get_decimals()
    weth.get_price(sources=["defillama"])  # Specify price sources

print(f"Token: {weth.symbol_value}")
print(f"Decimals: {weth.decimals_value}")

if weth.price_usd.ok:
    print(f"Price: ${weth.price_usd_value:.2f}")
else:
    print(f"Price: {weth.price_usd.error}")
```

---

## API Reference Summary

### Main Functions

```python
connect(rpc_url: str, chain_id: int = 1, config: Config | None = None) -> OffchainLib
```

### Classes

```python
class OffchainLib:
    def __init__(self, rpc_url: str, chain_id: int = 1, config: Config | None = None)
    def batch(self) -> BatchContext
    def token(self, address: str) -> Token  # Direct query API
    def v2_pair(self, address: str) -> V2Pair  # Direct query API
    def v3_pool(self, address: str) -> V3Pool  # Direct query API
    @property
    def w3(self) -> Web3
    @property
    def cache(self) -> CacheDatabase

class BatchContext:
    def token(self, address: str) -> Token
    def v2_pair(self, address: str) -> V2Pair
    def v3_pool(self, address: str) -> V3Pool
```

### Configuration Classes

```python
@dataclass
class Config:
    cache: CacheConfig
    multicall: MulticallConfig
    pricing: PricingConfig
    graph: GraphConfig

@dataclass
class CacheConfig:
    db_path: Path | None = None
    dynamic_ttl_seconds: int = 300
    price_ttl_seconds: int = 60

@dataclass
class MulticallConfig:
    address: str = "0xcA11bde05977b3631167028862bE2a173976CA11"
    batch_size: int = 100
    max_retries: int = 3
    retry_delay_base: float = 1.0

@dataclass
class PricingConfig:
    sources: list[str]
    outlier_threshold_pct: float = 20.0
    min_sources: int = 1
    coingecko_api_key: str | None = None
    defillama_api_key: str | None = None

@dataclass
class GraphConfig:
    v2_subgraph_url: str = "https://gateway.thegraph.com/api/subgraphs/id/A3Np3RQbaBA6oKJgiwDJeo5T3zrYfGHPWFYayMwtNDum"
    v3_subgraph_url: str = "https://gateway.thegraph.com/api/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV"
    api_key: str | None = None
    timeout_seconds: int = 30
```

### Entity Classes

```python
@dataclass
class Token(BaseEntity):
    # Fields
    symbol: FieldResult[str]
    decimals: FieldResult[int]
    name: FieldResult[str]
    balance: FieldResult[int]
    total_supply: FieldResult[int]
    price_usd: FieldResult[float]
    
    # Methods
    def get_symbol(self) -> Token
    def get_decimals(self) -> Token
    def get_name(self) -> Token
    def get_balance_of(self, holder: str) -> Token
    def get_total_supply(self) -> Token
    def get_price(self, sources: list[str] | None = None) -> Token
    
    # Properties
    @property
    def symbol_value(self) -> str
    # ... (similar for other fields)

@dataclass
class V2Pair(BaseEntity):
    # Fields
    token0: FieldResult[str]
    token1: FieldResult[str]
    reserves: FieldResult[tuple[int, int, int]]
    total_supply: FieldResult[int]
    value_usd: FieldResult[float]
    
    # Methods
    def get_token0(self) -> V2Pair
    def get_token1(self) -> V2Pair
    def get_reserves(self) -> V2Pair
    def get_total_supply(self) -> V2Pair
    
    # Properties
    @property
    def reserve0(self) -> int
    @property
    def reserve1(self) -> int
    # ... (similar for other fields)

@dataclass
class V3Pool(BaseEntity):
    # Fields
    token0: FieldResult[str]
    token1: FieldResult[str]
    fee: FieldResult[int]
    liquidity: FieldResult[int]
    slot0: FieldResult[Slot0Data]
    protocol_fees: FieldResult[tuple[int, int]]
    
    # Methods
    def get_token0(self) -> V3Pool
    def get_token1(self) -> V3Pool
    def get_fee(self) -> V3Pool
    def get_liquidity(self) -> V3Pool
    def get_slot0(self) -> V3Pool
    def get_protocol_fees(self) -> V3Pool
    
    # Properties
    @property
    def sqrt_price_x96(self) -> int
    @property
    def tick(self) -> int
    # ... (similar for other fields)
```

### Exception Classes

```python
class OffchainError(Exception): pass
class ConfigError(OffchainError): pass
class ConnectionError(OffchainError): pass
class MulticallError(OffchainError):
    failed_calls: list[str]
class CacheError(OffchainError): pass
class PricingError(OffchainError):
    source: str | None
class EntityError(OffchainError): pass
class GraphQueryError(OffchainError):
    errors: list[dict]
```

### Logging Functions

```python
def configure_logging(
    level: int = logging.INFO,
    format_string: str | None = None,
    stream: TextIO | None = None
) -> None

def get_logger() -> logging.Logger
```

---

## Best Practices

### Usage Patterns

1. **Use explicit batching for multiple entities** - When querying 2+ entities, use `with lib.batch()` for maximum RPC efficiency
2. **Use direct queries for single entities** - For quick one-off queries, `lib.token()` is more convenient
3. **Avoid entity reuse across batches** - While supported with auto-rebind, creating new entities is more performant
4. **Chain methods efficiently** - All query methods return `self` for method chaining

### Error Handling

5. **Check field status** - Use `.ok` property or try-except to handle query failures gracefully
6. **Handle errors gracefully** - Individual field failures don't prevent other fields from succeeding
7. **Validate addresses early** - The library validates addresses on entity creation, raising `ValueError` for invalid addresses

### Performance

8. **Configure caching appropriately** - Adjust TTL based on your data freshness requirements
9. **Reuse connections** - Create one `OffchainLib` instance per chain and reuse it
10. **Batch related queries** - Group related queries in a single batch for maximum RPC efficiency
11. **Enable logging for debugging** - Use DEBUG level to understand cache behavior and RPC call patterns

### Example: Optimized Multi-Entity Query

```python
# ✓ GOOD: Explicit batch for multiple entities
with lib.batch() as batch:
    weth = batch.token(WETH).get_symbol().get_decimals()
    usdc = batch.token(USDC).get_symbol().get_decimals()
    dai = batch.token(DAI).get_symbol().get_decimals()
# 3 tokens queried in 1 RPC call

# ✗ LESS OPTIMAL: Direct queries for multiple entities  
weth = lib.token(WETH).get_symbol().get_decimals()
usdc = lib.token(USDC).get_symbol().get_decimals()
dai = lib.token(DAI).get_symbol().get_decimals()
# 3 tokens = 3 separate RPC calls
```

---

## Support

For issues, questions, or contributions, please refer to the project repository.
