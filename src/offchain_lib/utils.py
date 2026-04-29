"""Utility functions for offchain-lib."""

from __future__ import annotations

import re

__all__ = [
    "validate_address",
    "is_valid_address",
]


def is_valid_address(address: str) -> bool:
    """Check if a string is a valid Ethereum address.

    Args:
        address: String to validate

    Returns:
        True if valid Ethereum address, False otherwise
    """
    if not isinstance(address, str):
        return False

    # Must start with 0x and have exactly 40 hex characters after it
    if not address.startswith("0x"):
        return False

    if len(address) != 42:  # 0x + 40 hex chars
        return False

    # Check if all characters after 0x are valid hex
    hex_part = address[2:]
    return bool(re.match(r"^[0-9a-fA-F]{40}$", hex_part))


def validate_address(address: str, param_name: str = "address") -> str:
    """Validate an Ethereum address and return it lowercased.

    Args:
        address: Address to validate
        param_name: Name of the parameter (for error messages)

    Returns:
        Lowercased valid address

    Raises:
        ValueError: If address is invalid

    Examples:
        >>> validate_address("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
        '0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2'

        >>> validate_address("0x...")  # doctest: +SKIP
        ValueError: Invalid Ethereum address for 'address': '0x...'
    """
    if not isinstance(address, str):
        raise ValueError(
            f"Invalid Ethereum address for '{param_name}': expected string, "
            f"got {type(address).__name__}"
        )

    if not address.startswith("0x"):
        raise ValueError(
            f"Invalid Ethereum address for '{param_name}': '{address}'. "
            f"Address must start with '0x'. "
            f"Example: '0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2'"
        )

    if len(address) != 42:
        raise ValueError(
            f"Invalid Ethereum address for '{param_name}': '{address}'. "
            f"Address must be exactly 42 characters (0x + 40 hex characters), "
            f"but got {len(address)} characters. "
            f"Example: '0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2'"
        )

    hex_part = address[2:]
    if not re.match(r"^[0-9a-fA-F]{40}$", hex_part):
        raise ValueError(
            f"Invalid Ethereum address for '{param_name}': '{address}'. "
            f"Address must contain only hexadecimal characters (0-9, a-f, A-F) after '0x'. "
            f"Example: '0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2'"
        )

    return address.lower()
