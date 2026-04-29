"""MulticallExecutor for executing batched calls."""

from typing import Any, Protocol

from eth_abi.abi import decode, encode

from offchain_lib.config import MulticallConfig
from offchain_lib.core.types import CallResult, PendingCall
from offchain_lib.errors import MulticallBatchError
from offchain_lib.logging import get_logger
from offchain_lib.multicall.batcher import CallBatcher
from offchain_lib.multicall.encoder import SELECTORS

__all__ = ["MulticallExecutor", "Web3Provider"]


class Web3Provider(Protocol):
    """Protocol for web3 provider interface."""

    def eth_call(self, tx: dict[str, Any], block: str) -> bytes: ...


class _BatchRpcError(Exception):
    """Structured batch RPC failure details."""

    def __init__(self, message: str, cause: Exception) -> None:
        super().__init__(message)
        self.message = message
        self.cause = cause


class MulticallExecutor:
    """Executes batched calls via Multicall3 tryAggregate."""

    def __init__(self, provider: Web3Provider, config: MulticallConfig | None = None) -> None:
        self._provider = provider
        self._config = config or MulticallConfig()
        self._batcher = CallBatcher(batch_size=self._config.batch_size)

    def execute(
        self,
        calls: list[PendingCall],
        block: str = "latest",
        *,
        fail_fast: bool = False,
    ) -> list[CallResult]:
        """Execute calls via multicall, returning results in order."""
        logger = get_logger()

        if not calls:
            return []

        # Calculate total number of batches
        total_batches = (len(calls) + self._config.batch_size - 1) // self._config.batch_size

        logger.debug("MulticallExecutor: executing %d calls at block %s", len(calls), block)
        results: list[CallResult | None] = [None] * len(calls)

        batch_count = 0
        for batch in self._batcher.batch_calls(calls):
            batch_count += 1
            # Show progress at INFO level for better visibility
            logger.info(
                "Executing batch %d/%d (%d calls)...",
                batch_count,
                total_batches,
                len(batch.calls),
            )
            batch_results = self._execute_batch(
                batch.calls,
                block,
                fail_fast=fail_fast,
            )
            for idx, result in zip(batch.indices, batch_results, strict=True):
                results[idx] = result

        logger.debug("MulticallExecutor: completed %d batches", batch_count)
        return [r for r in results if r is not None]

    def _execute_batch(
        self,
        calls: list[PendingCall],
        block: str,
        *,
        fail_fast: bool = False,
    ) -> list[CallResult]:
        """Execute a single batch via tryAggregate."""
        logger = get_logger()

        try:
            return self._execute_batch_raw(calls, block)
        except _BatchRpcError as rpc_error:
            logger.error("Multicall batch failed: %s", rpc_error.message)
            if fail_fast:
                # Strict mode stays fail-fast, but isolate OOG batches to differentiate
                # outer-call gas exhaustion from toxic per-call failures.
                if len(calls) > 1 and self._is_outer_oog_error(rpc_error.message):
                    logger.warning(
                        "Strict mode OOG isolation: splitting batch of %d calls",
                        len(calls),
                    )
                    return self._execute_batch_isolated(calls, block)

                raise MulticallBatchError(
                    (
                        "Multicall3 tryAggregate eth_call failed for batch "
                        f"of {len(calls)} calls: {rpc_error.message}"
                    ),
                    batch_size=len(calls),
                    cause=rpc_error.cause,
                ) from rpc_error.cause
            return [CallResult(success=False, data=b"", error=rpc_error.message) for _ in calls]
        except Exception as e:
            logger.error("Failed to decode multicall response: %s", e)
            if fail_fast:
                raise MulticallBatchError(
                    f"Multicall3 tryAggregate decode failed for batch of {len(calls)} calls: {e}",
                    batch_size=len(calls),
                    cause=e,
                ) from e
            return [CallResult(success=False, data=b"", error=f"Decode error: {e}") for _ in calls]

    def _execute_batch_raw(self, calls: list[PendingCall], block: str) -> list[CallResult]:
        """Execute a single batch via tryAggregate without fallback handling."""
        tx = self._build_try_aggregate_tx(calls)

        try:
            response = self._provider.eth_call(tx, block)
        except Exception as e:
            raise _BatchRpcError(message=self._format_error(e), cause=e) from e

        # Decode tryAggregate response: (bool success, bytes returnData)[]
        (decoded_results,) = decode(["(bool,bytes)[]"], response)

        results: list[CallResult] = []
        for success, data in decoded_results:
            results.append(
                CallResult(
                    success=success,
                    data=data,
                    error=None if success else "Call reverted",
                )
            )

        return results

    def _execute_batch_isolated(self, calls: list[PendingCall], block: str) -> list[CallResult]:
        """Recursively isolate strict-mode OOG failures to identify toxic calls."""
        if len(calls) == 1:
            try:
                return self._execute_batch_raw(calls, block)
            except _BatchRpcError as rpc_error:
                call = calls[0]
                selector = "0x" + call.selector.hex()
                raise MulticallBatchError(
                    (
                        "Multicall3 tryAggregate eth_call failed for isolated single call "
                        f"target={call.target} selector={selector}: {rpc_error.message}"
                    ),
                    batch_size=1,
                    cause=rpc_error.cause,
                ) from rpc_error.cause

        midpoint = len(calls) // 2
        left = calls[:midpoint]
        right = calls[midpoint:]
        return self._execute_batch_isolated(left, block) + self._execute_batch_isolated(
            right, block
        )

    def _build_try_aggregate_tx(self, calls: list[PendingCall]) -> dict[str, Any]:
        """Build eth_call tx for Multicall3 tryAggregate."""
        # tryAggregate(bool requireSuccess, (address target, bytes callData)[] calls)
        call_tuples = [(call.target, call.selector + call.args) for call in calls]
        calldata = SELECTORS["tryAggregate"] + encode(
            ["bool", "(address,bytes)[]"],
            [False, call_tuples],
        )

        tx: dict[str, Any] = {
            "to": self._config.address,
            "data": "0x" + calldata.hex(),
        }
        if self._config.outer_call_gas is not None:
            tx["gas"] = self._config.outer_call_gas
        return tx

    def _format_error(self, error: Exception) -> str:
        """Render provider errors including nested payloads."""
        parts: list[str] = []
        if error.args:
            parts.extend(str(arg) for arg in error.args)
        else:
            parts.append(str(error))
        text = " | ".join(part for part in parts if part)
        return text or error.__class__.__name__

    def _is_outer_oog_error(self, error_text: str) -> bool:
        """Best-effort detection of batch-level OutOfGas failures."""
        lower = error_text.lower()
        return "outofgas" in lower or "out of gas" in lower

    def execute_single(self, call: PendingCall, block: str = "latest") -> CallResult:
        """Execute a single call directly without multicall."""
        tx = {
            "to": call.target,
            "data": "0x" + (call.selector + call.args).hex(),
        }

        try:
            response = self._provider.eth_call(tx, block)
            return CallResult(success=True, data=response)
        except Exception as e:
            return CallResult(success=False, data=b"", error=str(e))
