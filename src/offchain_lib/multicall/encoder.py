"""ABI encoding utilities for multicall."""

from eth_abi.abi import encode

__all__ = [
    "SELECTORS",
    "encode_call",
]

# Common ERC20 and DEX function selectors
SELECTORS: dict[str, bytes] = {
    # ERC20
    "name": bytes.fromhex("06fdde03"),
    "symbol": bytes.fromhex("95d89b41"),
    "decimals": bytes.fromhex("313ce567"),
    "totalSupply": bytes.fromhex("18160ddd"),
    "balanceOf": bytes.fromhex("70a08231"),
    # Uniswap V2 Pair
    "token0": bytes.fromhex("0dfe1681"),
    "token1": bytes.fromhex("d21220a7"),
    "getReserves": bytes.fromhex("0902f1ac"),
    "factory": bytes.fromhex("c45a0155"),
    # Uniswap V3 Pool
    "fee": bytes.fromhex("ddca3f43"),
    "tickSpacing": bytes.fromhex("d0c93a7c"),
    "slot0": bytes.fromhex("3850c7bd"),
    "liquidity": bytes.fromhex("1a686502"),
    "feeGrowthGlobal0X128": bytes.fromhex("f3058399"),
    "feeGrowthGlobal1X128": bytes.fromhex("46141319"),
    "protocolFees": bytes.fromhex("1ad8b03b"),
    # Uniswap V2 Factory
    "getPair": bytes.fromhex("e6a43905"),  # getPair(address,address)
    # Uniswap V3 Factory
    "getPool": bytes.fromhex("1698ee82"),  # getPool(address,address,uint24)
    # Multicall3
    "tryAggregate": bytes.fromhex("bce38bd7"),
    "aggregate3": bytes.fromhex("82ad56cb"),
    # Uniswap QuoterV2
    "quoteExactInputSingle": bytes.fromhex("c6a5026a"),
}


def encode_call(selector: bytes, types: list[str], values: list[object]) -> bytes:
    """Encode a function call with selector and arguments."""
    if not types:
        return selector
    encoded_args = encode(types, values)
    return selector + encoded_args


def encode_call_by_name(name: str, types: list[str], values: list[object]) -> bytes:
    """Encode a function call by selector name."""
    selector = SELECTORS.get(name)
    if selector is None:
        raise ValueError(f"Unknown selector: {name}")
    return encode_call(selector, types, values)
