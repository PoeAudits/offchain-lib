"""Core types used throughout the library."""

from dataclasses import dataclass
from enum import Enum

__all__ = [
    "CacheType",
    "CallResult",
    "PendingCall",
    "PriceCall",
]


class CacheType(Enum):
    """Cache type for call results."""

    NONE = "none"
    STATIC = "static"
    DYNAMIC = "dynamic"


@dataclass
class PendingCall:
    """A pending multicall request."""

    target: str
    selector: bytes
    args: bytes
    cache_type: CacheType = CacheType.NONE
    cache_key: str | None = None


@dataclass
class PriceCall:
    """A pending price request."""

    token_address: str
    chain_id: int
    block_number: int | None = None


@dataclass
class CallResult:
    """Result from a multicall execution."""

    success: bool
    data: bytes
    decoded: object | None = None
    error: str | None = None
