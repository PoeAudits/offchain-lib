"""SQLite database schema for the cache."""

import sqlite3

__all__ = ["SCHEMA", "apply_migrations"]

SCHEMA = """
-- Static token metadata (never expires)
CREATE TABLE IF NOT EXISTS tokens (
    chain_id INTEGER NOT NULL,
    address TEXT NOT NULL,
    symbol TEXT NOT NULL,
    name TEXT NOT NULL,
    decimals INTEGER NOT NULL,
    created_at INTEGER NOT NULL DEFAULT (unixepoch()),
    PRIMARY KEY (chain_id, address)
);

-- Uniswap V2 pair metadata (static)
CREATE TABLE IF NOT EXISTS v2_pairs (
    chain_id INTEGER NOT NULL,
    address TEXT NOT NULL,
    token0 TEXT NOT NULL,
    token1 TEXT NOT NULL,
    factory TEXT NOT NULL,
    created_at INTEGER NOT NULL DEFAULT (unixepoch()),
    PRIMARY KEY (chain_id, address)
);

-- Uniswap V3 pool metadata (static)
CREATE TABLE IF NOT EXISTS v3_pools (
    chain_id INTEGER NOT NULL,
    address TEXT NOT NULL,
    token0 TEXT NOT NULL,
    token1 TEXT NOT NULL,
    fee INTEGER NOT NULL,
    tick_spacing INTEGER NOT NULL,
    factory TEXT NOT NULL,
    token0_symbol TEXT,
    token1_symbol TEXT,
    created_at INTEGER NOT NULL DEFAULT (unixepoch()),
    PRIMARY KEY (chain_id, address)
);

CREATE INDEX IF NOT EXISTS idx_v3_pools_tokens
ON v3_pools(chain_id, token0, token1);

-- V2 LP positions held by a specific address
CREATE TABLE IF NOT EXISTS v2_positions (
    chain_id INTEGER NOT NULL,
    pair_address TEXT NOT NULL,
    holder_address TEXT NOT NULL,
    token0 TEXT NOT NULL,
    token1 TEXT NOT NULL,
    token0_symbol TEXT,
    token1_symbol TEXT,
    token0_decimals INTEGER,
    token1_decimals INTEGER,
    created_at INTEGER DEFAULT (unixepoch()),
    PRIMARY KEY (chain_id, pair_address, holder_address)
);

CREATE INDEX IF NOT EXISTS idx_v2_positions_holder 
ON v2_positions(chain_id, holder_address);

-- Discovered tokens from pools (not from config)
CREATE TABLE IF NOT EXISTS discovered_tokens (
    chain_id INTEGER NOT NULL,
    address TEXT NOT NULL,
    symbol TEXT,
    decimals INTEGER,
    name TEXT,
    discovered_from TEXT,  -- 'v3_pool', 'v2_position', etc.
    created_at INTEGER NOT NULL DEFAULT (unixepoch()),
    PRIMARY KEY (chain_id, address)
);

-- Routing graph for swap routes (token → target)
CREATE TABLE IF NOT EXISTS routing_graph (
    chain_id INTEGER NOT NULL,
    token_address TEXT NOT NULL,
    target_address TEXT NOT NULL,  -- Usually WETH
    path TEXT NOT NULL,            -- JSON array of addresses
    fee_tiers TEXT NOT NULL,       -- JSON array of fee tiers
    is_v3 INTEGER NOT NULL,        -- 1 for V3, 0 for V2
    created_at INTEGER NOT NULL DEFAULT (unixepoch()),
    updated_at INTEGER NOT NULL DEFAULT (unixepoch()),
    PRIMARY KEY (chain_id, token_address, target_address)
);

-- Dynamic data cache with TTL
CREATE TABLE IF NOT EXISTS dynamic_cache (
    cache_key TEXT PRIMARY KEY,
    data BLOB NOT NULL,
    expires_at INTEGER NOT NULL,
    created_at INTEGER NOT NULL DEFAULT (unixepoch())
);

-- Price cache with source tracking
CREATE TABLE IF NOT EXISTS prices (
    chain_id INTEGER NOT NULL,
    token_address TEXT NOT NULL,
    price_usd REAL NOT NULL,
    source TEXT NOT NULL,
    block_number INTEGER,
    timestamp INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    PRIMARY KEY (chain_id, token_address, source, timestamp)
);

-- Source reliability tracking
CREATE TABLE IF NOT EXISTS source_reliability (
    source TEXT PRIMARY KEY,
    success_count INTEGER NOT NULL DEFAULT 0,
    failure_count INTEGER NOT NULL DEFAULT 0,
    total_latency_ms INTEGER NOT NULL DEFAULT 0,
    last_success INTEGER,
    last_failure INTEGER
);

-- Indexes for efficient queries
CREATE INDEX IF NOT EXISTS idx_dynamic_cache_expires ON dynamic_cache(expires_at);
CREATE INDEX IF NOT EXISTS idx_prices_expires ON prices(expires_at);
CREATE INDEX IF NOT EXISTS idx_prices_token ON prices(chain_id, token_address);
"""

# Migrations for existing databases
# SQLite doesn't have ALTER TABLE ADD COLUMN IF NOT EXISTS,
# so we check and add columns programmatically
MIGRATIONS = [
    # Migration 1: Add token0_symbol and token1_symbol to v3_pools
    {
        "table": "v3_pools",
        "columns": [
            ("token0_symbol", "TEXT"),
            ("token1_symbol", "TEXT"),
        ],
    },
]


def get_existing_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    """Get existing column names for a table."""
    cursor = conn.execute(f"PRAGMA table_info({table})")
    return {row[1] for row in cursor.fetchall()}


def apply_migrations(conn: sqlite3.Connection) -> None:
    """Apply schema migrations for existing databases."""
    for migration in MIGRATIONS:
        table = migration["table"]
        existing = get_existing_columns(conn, table)
        for column_name, column_type in migration["columns"]:
            if column_name not in existing:
                conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN {column_name} {column_type}"
                )
    conn.commit()
