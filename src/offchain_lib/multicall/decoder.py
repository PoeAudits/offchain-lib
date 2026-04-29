"""ABI decoding utilities for multicall results."""

from eth_abi.abi import decode

__all__ = [
    "decode_address",
    "decode_protocol_fees",
    "decode_reserves",
    "decode_string",
    "decode_uint8",
    "decode_uint256",
]


def decode_string(data: bytes) -> str:
    """Decode a string return value."""
    if len(data) < 64:
        raise ValueError(f"Data too short for string: {len(data)} bytes")
    (result,) = decode(["string"], data)
    return result


def decode_uint256(data: bytes) -> int:
    """Decode a uint256 return value."""
    if len(data) < 32:
        raise ValueError(f"Data too short for uint256: {len(data)} bytes")
    (result,) = decode(["uint256"], data)
    return result


def decode_uint8(data: bytes) -> int:
    """Decode a uint8 return value."""
    if len(data) < 32:
        raise ValueError(f"Data too short for uint8: {len(data)} bytes")
    (result,) = decode(["uint8"], data)
    return result


def decode_address(data: bytes) -> str:
    """Decode an address return value."""
    if len(data) < 32:
        raise ValueError(f"Data too short for address: {len(data)} bytes")
    (result,) = decode(["address"], data)
    return result


def decode_reserves(data: bytes) -> tuple[int, int, int]:
    """Decode Uniswap V2 getReserves return value."""
    if len(data) < 96:
        raise ValueError(f"Data too short for reserves: {len(data)} bytes")
    reserve0, reserve1, block_timestamp_last = decode(
        ["uint112", "uint112", "uint32"], data
    )
    return reserve0, reserve1, block_timestamp_last


def decode_protocol_fees(data: bytes) -> tuple[int, int]:
    """Decode Uniswap V3 protocolFees return value."""
    if len(data) < 64:
        raise ValueError(f"Data too short for protocolFees: {len(data)} bytes")
    token0_fees, token1_fees = decode(["uint128", "uint128"], data)
    return token0_fees, token1_fees
