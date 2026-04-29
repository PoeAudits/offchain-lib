# GUIDE.md Test Coverage

This document provides a summary of test coverage for all examples in GUIDE.md.

## Test File
`tests/test_guide_examples.py` - Comprehensive tests for all GUIDE.md examples

## Test Summary

**Total Tests:** 36 tests across 11 test classes
**Status:** ✅ All tests passing

## Coverage by Section

### 1. Quick Start (2 tests)
- ✅ **test_basic_usage** - Tests basic library connection and usage (lines 32-47)
- ✅ **test_batch_context_creation** - Tests batch context creation and token entity creation

### 2. Core Concepts - Connection (2 tests)
- ✅ **test_connect_function_recommended** - Tests `connect()` function usage (lines 59-67)
- ✅ **test_offchainlib_class_directly** - Tests `OffchainLib` class instantiation (lines 71-78)

### 3. Configuration (4 tests)
- ✅ **test_cache_config** - Tests CacheConfig example (lines 148-157)
- ✅ **test_multicall_config** - Tests MulticallConfig example (lines 162-169)
- ✅ **test_pricing_config** - Tests PricingConfig example (lines 175-183)
- ✅ **test_complete_configuration_example** - Tests complete Config example (lines 188-211)

### 4. Token Entity (2 tests)
- ✅ **test_token_query_methods_chaining** - Tests method chaining (lines 237-250)
- ✅ **test_field_result_checking** - Tests FieldResult structure (lines 272-284)

### 5. V2Pair Entity (2 tests)
- ✅ **test_v2pair_query_methods** - Tests V2Pair query methods (lines 326-334)
- ✅ **test_v2pair_convenience_properties** - Tests convenience properties (reserve0, reserve1, block_timestamp_last)

### 6. V3Pool Entity (2 tests)
- ✅ **test_v3pool_query_methods** - Tests V3Pool query methods (lines 417-425)
- ✅ **test_v3pool_convenience_properties** - Tests convenience properties (sqrt_price_x96, tick)

### 7. Multiple Entities (1 test)
- ✅ **test_multiple_entities_in_batch** - Tests querying multiple entities in a single batch (lines 487-512)

### 8. Error Handling (2 tests)
- ✅ **test_exception_imports** - Tests all exception classes and hierarchy (lines 534-544)
- ✅ **test_field_result_ok_property** - Tests FieldResult.ok property usage (lines 604-614)

### 9. Logging (3 tests)
- ✅ **test_configure_logging_basic** - Tests basic logging configuration (lines 668-670)
- ✅ **test_configure_logging_detailed** - Tests detailed logging configuration (lines 672-676)
- ✅ **test_get_logger** - Tests getting logger instance (lines 691-698)

### 10. Advanced Usage (6 tests)
- ✅ **test_accessing_web3** - Tests Web3 instance access (lines 736-741)
- ✅ **test_accessing_cache** - Tests cache database access (lines 743-746)
- ✅ **test_custom_cache_path** - Tests custom cache path configuration (lines 750-761)
- ✅ **test_retry_configuration** - Tests retry configuration (lines 765-777)
- ✅ **test_cache_ttl_configuration** - Tests cache TTL configuration (lines 781-793)
- ✅ **test_multiple_chain_support** - Tests multiple chain instances (lines 797-811)

### 11. Complete Examples (4 tests)
- ✅ **test_portfolio_tracker_structure** - Tests portfolio tracker example (lines 818-851)
- ✅ **test_liquidity_pool_dashboard_structure** - Tests liquidity pool dashboard (lines 857-922)
- ✅ **test_error_resilient_fetching_structure** - Tests error-resilient fetching (lines 928-972)
- ✅ **test_custom_configuration_complete** - Tests complete custom config example (lines 978-1033)

### 12. API Reference (3 tests)
- ✅ **test_connect_function_signature** - Tests connect() function signature (line 1042)
- ✅ **test_offchainlib_properties** - Tests OffchainLib properties (lines 1048-1054)
- ✅ **test_batch_context_methods** - Tests BatchContext methods (lines 1056-1059)

### 13. Entity Methods (3 tests)
- ✅ **test_token_methods_exist** - Tests Token methods and properties (lines 1096-1117)
- ✅ **test_v2pair_methods_exist** - Tests V2Pair methods and properties (lines 1119-1139)
- ✅ **test_v3pool_methods_exist** - Tests V3Pool methods and properties (lines 1141-1164)

## Test Implementation Details

### Mocking Strategy
- Uses `unittest.mock.patch` to mock Web3 instances for testing without requiring a live Ethereum node
- Uses `pytest.fixture` for reusable test setup (mock_web3, temp_cache_db)
- Tests focus on API structure and integration rather than actual RPC calls

### What's Tested
✅ All configuration classes and their parameters
✅ All entity types (Token, V2Pair, V3Pool)
✅ Method chaining functionality
✅ FieldResult structure and properties
✅ Exception hierarchy
✅ Logging configuration
✅ Convenience properties for accessing nested data
✅ All documented methods exist and are callable
✅ Complete example structures

### What's NOT Tested (Integration Tests Required)
- Actual RPC call execution (requires live node)
- Multicall contract interaction
- Cache persistence and retrieval
- Price fetching from external sources
- Real-world error scenarios (network failures, invalid contracts, etc.)

## Running the Tests

```bash
# Run only GUIDE.md tests
make test tests/test_guide_examples.py

# Or with pytest directly
uv run pytest tests/test_guide_examples.py -v

# Run all tests including guide examples
make test
```

## Test Coverage Metrics

- **36 test cases** covering **all major sections** of GUIDE.md
- Tests reference specific line numbers in GUIDE.md for traceability
- Each test includes docstrings explaining what GUIDE.md section it covers
- All tests pass successfully ✅

## Maintenance

When updating GUIDE.md:
1. Update corresponding tests in `tests/test_guide_examples.py`
2. Update line number references in test docstrings
3. Run tests to verify examples still work
4. Update this coverage document

## Future Improvements

Potential areas for expanded test coverage:
- Integration tests with a local Ganache/Hardhat node
- End-to-end tests with real contract deployments
- Performance benchmarks for batch operations
- Cache hit/miss ratio testing
- Price aggregation accuracy tests
