"""Tests for entity classes."""

import pytest

from offchain_lib.entities import (
    NOT_QUERIED,
    FieldResult,
    NotQueried,
    Token,
    V2Pair,
    V3Pool,
)


class TestNotQueried:
    def test_singleton(self) -> None:
        assert NOT_QUERIED is NotQueried()

    def test_bool_false(self) -> None:
        assert not NOT_QUERIED

    def test_repr(self) -> None:
        assert repr(NOT_QUERIED) == "NotQueried"


class TestFieldResult:
    def test_default_not_queried(self) -> None:
        result: FieldResult[str] = FieldResult()
        assert isinstance(result.value, NotQueried)
        assert not result.success
        assert result.error is None
        assert not result.ok

    def test_successful_result(self) -> None:
        result: FieldResult[str] = FieldResult(value="WETH", success=True)
        assert result.value == "WETH"
        assert result.success
        assert result.ok

    def test_failed_result(self) -> None:
        result: FieldResult[str] = FieldResult(success=False, error="Call reverted")
        assert not result.ok


class TestToken:
    def test_address_lowercased(self) -> None:
        token = Token(address="0xABCDEF1234567890abcdef1234567890ABCDEF12")
        assert token.address == "0xabcdef1234567890abcdef1234567890abcdef12"

    def test_default_chain_id(self) -> None:
        token = Token(address="0x" + "0" * 40)
        assert token.chain_id == 1

    def test_not_bound_raises(self) -> None:
        token = Token(address="0x" + "0" * 40)
        with pytest.raises(RuntimeError, match="not bound to a batch"):
            token.get_symbol()

    def test_invalid_address_raises(self) -> None:
        """Test that invalid addresses raise ValueError."""
        with pytest.raises(ValueError, match="Invalid Ethereum address"):
            Token(address="0x...")

        with pytest.raises(ValueError, match="Invalid Ethereum address"):
            Token(address="invalid")

        with pytest.raises(ValueError, match="must be exactly 42 characters"):
            Token(address="0xshort")


class TestV2Pair:
    def test_address_lowercased(self) -> None:
        pair = V2Pair(address="0xABCDEF1234567890abcdef1234567890ABCDEF12")
        assert pair.address == "0xabcdef1234567890abcdef1234567890abcdef12"


class TestV3Pool:
    def test_address_lowercased(self) -> None:
        pool = V3Pool(address="0xABCDEF1234567890abcdef1234567890ABCDEF12")
        assert pool.address == "0xabcdef1234567890abcdef1234567890abcdef12"

    def test_get_balance_of_invalid_holder_raises(self) -> None:
        """Test that get_balance_of validates holder address."""
        token = Token(address="0x" + "0" * 40)
        token._batch = object()  # Mock batch to avoid "not bound" error

        with pytest.raises(ValueError, match="Invalid Ethereum address.*holder"):
            token.get_balance_of("0x...")

        with pytest.raises(ValueError, match="Invalid Ethereum address.*holder"):
            token.get_balance_of("invalid")
