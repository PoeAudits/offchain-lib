#!/usr/bin/env python3
"""Demonstration of all usage patterns in offchain-lib."""

from offchain_lib import connect

# Connect to Ethereum mainnet
lib = connect("http://localhost:8545")

# Common addresses
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
DAI = "0x6B175474E89094C44Da98b954EedeAC495271d0F"

print("=" * 70)
print("PATTERN 1: Explicit Batching (Recommended for Multiple Entities)")
print("=" * 70)

with lib.batch() as batch:
    # Query multiple tokens in one batch for maximum efficiency
    weth = batch.token(WETH).get_symbol().get_decimals()
    usdc = batch.token(USDC).get_symbol().get_decimals()
    dai = batch.token(DAI).get_symbol().get_decimals()

# Access results after batch execution
print(f"WETH: {weth.symbol_value} ({weth.decimals_value} decimals)")
print(f"USDC: {usdc.symbol_value} ({usdc.decimals_value} decimals)")
print(f"DAI: {dai.symbol_value} ({dai.decimals_value} decimals)")
print("✓ All 3 tokens queried in 1 RPC call\n")

print("=" * 70)
print("PATTERN 2: Direct Queries (Convenient for Single Entities)")
print("=" * 70)

# No explicit batch context needed - auto-batches internally
weth = lib.token(WETH)
weth.get_symbol().get_decimals()

# Batch auto-executes when accessing results
print(f"Symbol: {weth.symbol_value}")
print(f"Decimals: {weth.decimals_value}")
print("✓ Direct query with auto-batching\n")

print("=" * 70)
print("PATTERN 3: Entity Reuse Across Batches")
print("=" * 70)

# First batch
with lib.batch() as batch1:
    token = batch1.token(WETH)
    token.get_symbol()

print(f"Batch 1 - Symbol: {token.symbol_value}")

# Reuse entity in second batch (auto-rebinds)
with lib.batch() as batch2:
    token.get_decimals()  # Automatically rebinds to new batch

print(f"Batch 2 - Decimals: {token.decimals_value}")
print("✓ Entity reused across batches with auto-rebind\n")

print("=" * 70)
print("PATTERN 4: Mixed Usage")
print("=" * 70)

# Mix explicit batching and direct queries
with lib.batch() as batch:
    weth = batch.token(WETH).get_symbol()

print(f"Explicit batch - WETH symbol: {weth.symbol_value}")

# Direct query for one-off lookup
usdc = lib.token(USDC).get_symbol()
print(f"Direct query - USDC symbol: {usdc.symbol_value}")
print("✓ Mixed patterns work together\n")

print("=" * 70)
print("PATTERN 5: V2 Pair with Direct Query")
print("=" * 70)

PAIR = "0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"  # USDC-ETH
pair = lib.v2_pair(PAIR)
pair.get_reserves().get_token0().get_token1()

print(f"Pair: {pair.token0_value[:10]}... - {pair.token1_value[:10]}...")
print(f"Reserve0: {pair.reserve0:,}")
print(f"Reserve1: {pair.reserve1:,}")
print("✓ V2 Pair direct query works\n")

print("=" * 70)
print("PATTERN 6: V3 Pool with Direct Query")
print("=" * 70)

POOL = "0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8"  # USDC-ETH 0.3%
pool = lib.v3_pool(POOL)
pool.get_liquidity().get_fee()

print(f"Liquidity: {pool.liquidity_value:,}")
print(f"Fee: {pool.fee_value / 10000}%")
print("✓ V3 Pool direct query works\n")

print("=" * 70)
print("SUMMARY: All 6 patterns demonstrated successfully!")
print("=" * 70)
print("\nRecommendations:")
print("  • Use explicit batching for 2+ entities (best performance)")
print("  • Use direct queries for quick one-off lookups (convenience)")
print("  • Avoid entity reuse when possible (create new entities instead)")
