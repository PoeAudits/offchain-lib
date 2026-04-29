"""Custom exception types for offchain-lib."""

__all__ = [
    "OffchainError",
    "ConfigError",
    "ConnectionError",
    "MulticallError",
    "MulticallBatchError",
    "CacheError",
    "PricingError",
    "EntityError",
    "GraphQueryError",
]


class OffchainError(Exception):
    """Base exception for all offchain-lib errors."""

    pass


class ConfigError(OffchainError):
    """Configuration-related errors."""

    pass


class ConnectionError(OffchainError):
    """RPC connection errors."""

    pass


class MulticallError(OffchainError):
    """Errors during multicall execution."""

    def __init__(self, message: str, failed_calls: list[str] | None = None) -> None:
        super().__init__(message)
        self.failed_calls = failed_calls or []


class MulticallBatchError(MulticallError):
    """Errors that fail an entire multicall batch execution."""

    def __init__(
        self,
        message: str,
        *,
        batch_size: int | None = None,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(message)
        self.batch_size = batch_size
        self.cause = cause


class CacheError(OffchainError):
    """Cache operation errors."""

    pass


class PricingError(OffchainError):
    """Price fetching errors."""

    def __init__(self, message: str, source: str | None = None) -> None:
        super().__init__(message)
        self.source = source


class EntityError(OffchainError):
    """Entity-related errors."""

    pass


class GraphQueryError(OffchainError):
    """GraphQL query errors."""

    def __init__(self, message: str, errors: list[dict] | None = None) -> None:
        super().__init__(message)
        self.errors = errors or []
