"""Library configuration dataclasses."""

from dataclasses import dataclass, field
from pathlib import Path

__all__ = [
    "CacheConfig",
    "Config",
    "GraphConfig",
    "MulticallConfig",
    "PricingConfig",
]


@dataclass
class CacheConfig:
    """Cache configuration."""

    db_path: Path | None = None  # None = use XDG default
    dynamic_ttl_seconds: int = 300  # 5 minutes default
    price_ttl_seconds: int = 60  # 1 minute default


@dataclass
class MulticallConfig:
    """Multicall configuration."""

    address: str = "0xcA11bde05977b3631167028862bE2a173976CA11"  # Multicall3
    batch_size: int = 100
    outer_call_gas: int | None = None
    max_retries: int = 3
    retry_delay_base: float = 1.0


@dataclass
class PricingConfig:
    """Pricing configuration."""

    sources: list[str] = field(default_factory=lambda: ["defillama", "coingecko", "uniswap_v3"])
    outlier_threshold_pct: float = 20.0
    min_sources: int = 1
    coingecko_api_key: str | None = None
    defillama_api_key: str | None = None


@dataclass
class GraphConfig:
    """The Graph configuration."""

    v2_subgraph_url: str = (
        "https://gateway.thegraph.com/api/subgraphs/id/A3Np3RQbaBA6oKJgiwDJeo5T3zrYfGHPWFYayMwtNDum"
    )
    v3_subgraph_url: str = (
        "https://gateway.thegraph.com/api/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV"
    )
    api_key: str | None = None
    timeout_seconds: int = 30


@dataclass
class Config:
    """Library configuration."""

    cache: CacheConfig = field(default_factory=CacheConfig)
    multicall: MulticallConfig = field(default_factory=MulticallConfig)
    pricing: PricingConfig = field(default_factory=PricingConfig)
    graph: GraphConfig = field(default_factory=GraphConfig)
