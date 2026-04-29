"""Strict-mode behavior for multicall execution."""

from __future__ import annotations

from eth_abi.abi import decode, encode

import pytest

from offchain_lib.config import CacheConfig, Config
from offchain_lib.core.batch import BatchContext
from offchain_lib.config import MulticallConfig
from offchain_lib.core.executor import MulticallExecutor
from offchain_lib.core.types import PendingCall
from offchain_lib.errors import MulticallBatchError


class _RaisingProvider:
    def eth_call(
        self, tx: dict[str, str], block: str
    ) -> bytes:  # pragma: no cover - signature shim
        raise RuntimeError("EthCall timeout")


class _StaticProvider:
    def __init__(self, response: bytes) -> None:
        self._response = response

    def eth_call(
        self, tx: dict[str, str], block: str
    ) -> bytes:  # pragma: no cover - signature shim
        return self._response


class _CaptureTxProvider:
    def __init__(self, response: bytes) -> None:
        self._response = response
        self.last_tx: dict[str, object] | None = None

    def eth_call(
        self, tx: dict[str, object], block: str
    ) -> bytes:  # pragma: no cover - signature shim
        self.last_tx = tx
        return self._response


class _SelectiveOutOfGasProvider:
    def __init__(self, toxic_targets: set[str]) -> None:
        self.toxic_targets = {target.lower() for target in toxic_targets}

    def eth_call(
        self, tx: dict[str, str], block: str
    ) -> bytes:  # pragma: no cover - signature shim
        calldata = bytes.fromhex(tx["data"][2:])
        _, call_tuples = decode(["bool", "(address,bytes)[]"], calldata[4:])
        targets = [target.lower() for target, _ in call_tuples]

        if any(target in self.toxic_targets for target in targets):
            raise RuntimeError("{'code': -32603, 'message': 'EVM error OutOfGas'}")

        return encode(["(bool,bytes)[]"], [[(True, b"") for _ in targets]])


class _FailingEth:
    def __init__(self) -> None:
        self.call_count = 0

    def call(self, tx: dict[str, str], block: str) -> bytes:  # pragma: no cover - shim
        self.call_count += 1
        raise RuntimeError("EthCall timeout")


class _FakeW3:
    def __init__(self) -> None:
        self.eth = _FailingEth()


class _FakeLib:
    def __init__(self, max_retries: int) -> None:
        self.w3 = _FakeW3()
        self.config = Config(
            cache=CacheConfig(dynamic_ttl_seconds=1, price_ttl_seconds=1),
            multicall=MulticallConfig(batch_size=10, max_retries=max_retries, retry_delay_base=0.0),
        )


def _pending_calls(count: int) -> list[PendingCall]:
    return [
        PendingCall(
            target="0x0000000000000000000000000000000000000001",
            selector=b"\x12\x34\x56\x78",
            args=b"",
        )
        for _ in range(count)
    ]


def test_executor_non_strict_batch_rpc_failure_returns_call_failures() -> None:
    executor = MulticallExecutor(_RaisingProvider(), MulticallConfig(batch_size=10))

    results = executor.execute(_pending_calls(3), fail_fast=False)

    assert len(results) == 3
    assert all(not result.success for result in results)
    assert all(result.error is not None for result in results)


def test_executor_strict_batch_rpc_failure_raises_multicall_batch_error() -> None:
    executor = MulticallExecutor(_RaisingProvider(), MulticallConfig(batch_size=10))

    with pytest.raises(MulticallBatchError) as exc_info:
        executor.execute(_pending_calls(2), fail_fast=True)

    exc = exc_info.value
    text = str(exc)
    assert "tryAggregate" in text
    assert "eth_call failed" in text
    assert "batch of 2 calls" in text


def test_executor_strict_decode_failure_raises_multicall_batch_error() -> None:
    # Encodes a wrong return shape so decode(["(bool,bytes)[]"]) fails.
    malformed_response = encode(["uint256"], [1])
    executor = MulticallExecutor(
        _StaticProvider(malformed_response), MulticallConfig(batch_size=10)
    )

    with pytest.raises(MulticallBatchError) as exc_info:
        executor.execute(_pending_calls(1), fail_fast=True)

    exc = exc_info.value
    text = str(exc)
    assert "tryAggregate" in text
    assert "decode failed" in text


def test_batchcontext_strict_mode_bypasses_retry_on_batch_failure() -> None:
    lib = _FakeLib(max_retries=5)
    ctx = BatchContext(lib, strict=True)

    with pytest.raises(MulticallBatchError):
        ctx._execute_with_retry(_pending_calls(1))

    assert lib.w3.eth.call_count == 1


def test_executor_includes_outer_gas_in_eth_call_tx() -> None:
    response = encode(["(bool,bytes)[]"], [[(True, b"")]])
    provider = _CaptureTxProvider(response)
    executor = MulticallExecutor(
        provider,
        MulticallConfig(batch_size=10, outer_call_gas=30_000_000),
    )

    results = executor.execute(_pending_calls(1), fail_fast=True)

    assert len(results) == 1
    assert results[0].success is True
    assert provider.last_tx is not None
    assert provider.last_tx["gas"] == 30_000_000


def test_executor_strict_oog_isolates_and_reports_toxic_single_call() -> None:
    toxic_target = "0x0000000000000000000000000000000000000002"
    provider = _SelectiveOutOfGasProvider({toxic_target})
    executor = MulticallExecutor(provider, MulticallConfig(batch_size=10))

    calls = [
        PendingCall(
            target="0x0000000000000000000000000000000000000001",
            selector=b"\x12\x34\x56\x78",
            args=b"",
        ),
        PendingCall(target=toxic_target, selector=b"\x87\x65\x43\x21", args=b""),
    ]

    with pytest.raises(MulticallBatchError) as exc_info:
        executor.execute(calls, fail_fast=True)

    text = str(exc_info.value)
    assert "isolated single call" in text
    assert f"target={toxic_target}" in text
    assert "selector=0x87654321" in text
