"""Logging configuration for offchain-lib."""

import logging
import sys
from typing import TextIO

__all__ = ["get_logger", "configure_logging"]

# Module-level logger
_logger: logging.Logger | None = None


def get_logger() -> logging.Logger:
    """Get the library logger."""
    global _logger
    if _logger is None:
        _logger = logging.getLogger("offchain_lib")
        _logger.addHandler(logging.NullHandler())
    return _logger


def configure_logging(
    level: int = logging.INFO,
    format_string: str | None = None,
    stream: TextIO | None = None,
) -> None:
    """Configure library logging."""
    logger = get_logger()
    logger.setLevel(level)

    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Add stream handler
    handler = logging.StreamHandler(stream or sys.stderr)
    handler.setLevel(level)

    if format_string is None:
        format_string = "%(asctime)s - %(levelname)s - %(message)s"

    formatter = logging.Formatter(format_string, datefmt="%Y-%m-%d %H:%M")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
