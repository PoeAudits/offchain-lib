"""Tests for utility functions."""

import pytest

from offchain_lib.utils import is_valid_address, validate_address


class TestIsValidAddress:
    """Tests for is_valid_address function."""

    def test_valid_lowercase_address(self) -> None:
        """Test valid lowercase address."""
        assert is_valid_address("0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2")

    def test_valid_uppercase_address(self) -> None:
        """Test valid uppercase address."""
        assert is_valid_address("0xC02AAA39B223FE8D0A0E5C4F27EAD9083C756CC2")

    def test_valid_mixed_case_address(self) -> None:
        """Test valid mixed case address."""
        assert is_valid_address("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")

    def test_invalid_missing_0x(self) -> None:
        """Test address without 0x prefix."""
        assert not is_valid_address("c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2")

    def test_invalid_too_short(self) -> None:
        """Test address that's too short."""
        assert not is_valid_address("0x...")
        assert not is_valid_address("0xc02aaa")

    def test_invalid_too_long(self) -> None:
        """Test address that's too long."""
        assert not is_valid_address("0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2ff")

    def test_invalid_non_hex_characters(self) -> None:
        """Test address with non-hex characters."""
        assert not is_valid_address("0xg02aaa39b223fe8d0a0e5c4f27ead9083c756cc2")
        assert not is_valid_address("0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc!")

    def test_invalid_non_string(self) -> None:
        """Test non-string input."""
        assert not is_valid_address(123)  # type: ignore
        assert not is_valid_address(None)  # type: ignore
        assert not is_valid_address([])  # type: ignore


class TestValidateAddress:
    """Tests for validate_address function."""

    def test_valid_address_returns_lowercase(self) -> None:
        """Test valid address is returned in lowercase."""
        result = validate_address("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2")
        assert result == "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"

    def test_lowercase_address_unchanged(self) -> None:
        """Test lowercase address is unchanged."""
        addr = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
        result = validate_address(addr)
        assert result == addr

    def test_invalid_non_string_raises(self) -> None:
        """Test non-string input raises ValueError."""
        with pytest.raises(ValueError, match="expected string"):
            validate_address(123)  # type: ignore

    def test_invalid_missing_0x_raises(self) -> None:
        """Test missing 0x prefix raises ValueError."""
        with pytest.raises(ValueError, match="must start with '0x'"):
            validate_address("c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2")

    def test_invalid_too_short_raises(self) -> None:
        """Test too short address raises ValueError."""
        with pytest.raises(ValueError, match="must be exactly 42 characters"):
            validate_address("0x...")

        with pytest.raises(ValueError, match="must be exactly 42 characters"):
            validate_address("0xc02aaa")

    def test_invalid_too_long_raises(self) -> None:
        """Test too long address raises ValueError."""
        with pytest.raises(ValueError, match="must be exactly 42 characters"):
            validate_address("0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2ff")

    def test_invalid_non_hex_raises(self) -> None:
        """Test non-hex characters raise ValueError."""
        with pytest.raises(ValueError, match="only hexadecimal characters"):
            validate_address("0xg02aaa39b223fe8d0a0e5c4f27ead9083c756cc2")

        with pytest.raises(ValueError, match="only hexadecimal characters"):
            validate_address("0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc!")

    def test_custom_param_name_in_error(self) -> None:
        """Test custom parameter name appears in error message."""
        with pytest.raises(ValueError, match="'holder'"):
            validate_address("0x...", param_name="holder")

        with pytest.raises(ValueError, match="'token_address'"):
            validate_address("invalid", param_name="token_address")

    def test_error_message_includes_example(self) -> None:
        """Test error messages include example addresses."""
        with pytest.raises(
            ValueError, match="Example:.*0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
        ):
            validate_address("0x...")
