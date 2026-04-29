#!/usr/bin/env python3
"""Demonstration of enhanced logging in offchain-lib."""

import logging

from offchain_lib import configure_logging, connect

# Configure logging to see all the details
configure_logging(level=logging.INFO)

# Connect to Ethereum mainnet
lib = connect("http://localhost:8545")

# Common token addresses
TOKENS = [
    ("WETH", "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"),
    ("USDC", "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"),
    ("DAI", "0x6B175474E89094C44Da98b954EedeAC495271d0F"),
    ("USDT", "0xdAC17F958D2ee523a2206206994597C13D831ec7"),
    ("WBTC", "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599"),
]

print("\n" + "=" * 80)
print("DEMO: Enhanced Logging with Large Batch")
print("=" * 80)
print("\nThis demo shows the new detailed logging features:")
print("  • Batch statistics (total calls, batch size, expected RPC requests)")
print("  • Cache configuration details")
print("  • Cache hit rates with percentages")
print("  • Progress updates during execution")
print("  • Performance summary with timing")
print("\n" + "=" * 80 + "\n")

# First batch - no cache (cold start)
print("FIRST RUN (Cold Cache):")
print("-" * 80)
with lib.batch() as batch:
    tokens = []
    for name, addr in TOKENS:
        token = batch.token(addr)
        token.get_symbol().get_decimals().get_name()
        tokens.append((name, token))

print("\nResults:")
for name, token in tokens:
    print(f"  {name}: {token.symbol_value} ({token.decimals_value} decimals)")

# Second batch - should hit cache (warm start)
print("\n\n" + "=" * 80)
print("SECOND RUN (Warm Cache - should see 100% cache hits):")
print("-" * 80)
with lib.batch() as batch:
    tokens = []
    for name, addr in TOKENS:
        token = batch.token(addr)
        token.get_symbol().get_decimals().get_name()
        tokens.append((name, token))

print("\nResults:")
for name, token in tokens:
    print(f"  {name}: {token.symbol_value} ({token.decimals_value} decimals)")

print("\n" + "=" * 80)
print("DEMO COMPLETE")
print("=" * 80)
print("\nNotice how:")
print("  1. First run shows detailed batch statistics and RPC execution")
print("  2. Second run shows 100% cache hits - no RPC calls needed!")
print("  3. All timing information helps identify performance bottlenecks")
print("  4. Cache configuration is clearly visible")
print("\n")
