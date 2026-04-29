"""Multicall module for batched contract calls."""

from offchain_lib.multicall.batcher import CallBatch, CallBatcher
from offchain_lib.multicall.decoder import (
    decode_address,
    decode_protocol_fees,
    decode_reserves,
    decode_string,
    decode_uint8,
    decode_uint256,
)
from offchain_lib.multicall.encoder import SELECTORS, encode_call, encode_call_by_name

__all__ = [
    "CallBatch",
    "CallBatcher",
    "SELECTORS",
    "decode_address",
    "decode_protocol_fees",
    "decode_reserves",
    "decode_string",
    "decode_uint8",
    "decode_uint256",
    "encode_call",
    "encode_call_by_name",
]
