"""Tests for the QuoterV2 entity."""

from __future__ import annotations

from dataclasses import fields

from eth_abi.abi import encode

from offchain_lib.core.batch import BatchContext, _decode_result
from offchain_lib.core.types import CacheType
from offchain_lib.entities import QuoteResult, QuoterV2
from offchain_lib.multicall.encoder import SELECTORS


class _FakeLib:
    def __init__(self, chain_id: int = 1) -> None:
        self.chain_id = chain_id


def test_quote_exact_input_single_queues_expected_call() -> None:
    ctx = BatchContext(_FakeLib(chain_id=1))
    quoter = ctx.quoter_v2("0x61fFE014bA17989E743c5F6cB21bF9697530B21e")

    token_in = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
    token_out = "0xA0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"

    returned = quoter.quote_exact_input_single(
        token_in=token_in,
        token_out=token_out,
        amount_in=123_456,
        fee=3_000,
        sqrt_price_limit_x96=42,
    )

    assert returned is quoter
    assert quoter._batch is ctx
    assert quoter in ctx._entities

    assert len(ctx._pending_calls) == 1
    call = ctx._pending_calls[0]
    assert call.target == quoter.address
    assert call.selector == SELECTORS["quoteExactInputSingle"]
    assert call.cache_type is CacheType.NONE
    assert (
        call.cache_key == "1:0x61ffe014ba17989e743c5f6cb21bf9697530b21e:quoteExactInputSingle:"
        "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2:"
        "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48:123456:3000"
    )
    assert call.args == encode(
        ["(address,address,uint256,uint24,uint160)"],
        [(token_in.lower(), token_out.lower(), 123_456, 3_000, 42)],
    )


def test_quote_result_is_dataclass() -> None:
    result = QuoteResult(
        amount_out=1,
        sqrt_price_x96_after=2,
        initialized_ticks_crossed=3,
        gas_estimate=4,
    )

    assert [field.name for field in fields(QuoteResult)] == [
        "amount_out",
        "sqrt_price_x96_after",
        "initialized_ticks_crossed",
        "gas_estimate",
    ]
    assert result == QuoteResult(1, 2, 3, 4)


def test_decode_result_returns_quote_result() -> None:
    raw = encode(["uint256", "uint160", "uint32", "uint256"], [111, 222, 333, 444])

    decoded = _decode_result(raw, "quoteExactInputSingle")

    assert isinstance(decoded, QuoteResult)
    assert decoded.amount_out == 111
    assert decoded.sqrt_price_x96_after == 222
    assert decoded.initialized_ticks_crossed == 333
    assert decoded.gas_estimate == 444


def test_batch_context_quoter_v2_factory_binds_entity() -> None:
    ctx = BatchContext(_FakeLib(chain_id=10))

    quoter = ctx.quoter_v2("0x61fFE014bA17989E743c5F6cB21bF9697530B21e")

    assert isinstance(quoter, QuoterV2)
    assert quoter.address == "0x61ffe014ba17989e743c5f6cb21bf9697530b21e"
    assert quoter.chain_id == 10
    assert quoter._batch is ctx
    assert quoter in ctx._entities
