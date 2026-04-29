## offchain-lib

Off-chain Ethereum data gathering library used by the jar project.

### Entities

- `Token`, `V2Pair`, `V3Pool`, `V2Factory`, `V3Factory`
- `QuoterV2` and `QuoteResult`

### QuoterV2

`QuoterV2` supports `quote_exact_input_single(...)` and decodes the result into a `QuoteResult` dataclass:

- `amount_out`
- `sqrt_price_x96_after`
- `initialized_ticks_crossed`
- `gas_estimate`

Use it through a batch context:

```python
from offchain_lib import OffchainLib

lib = OffchainLib(rpc_url="http://localhost:8545")

with lib.batch() as batch:
    quoter = batch.quoter_v2("0x61fFE014bA17989E743c5F6cB21bF9697530B21e")
    quoter.quote_exact_input_single(token_in, token_out, amount_in, fee)
```

The top-level package also exports `QuoterV2` and `QuoteResult`:

```python
from offchain_lib import QuoterV2, QuoteResult
```

### Source-tree import path

The jar project verifies `offchain_lib` resolves from the sibling source tree at
`/home/thomas/Overlord/projects/libs/offchain-lib/src` when imported through
`offchain/__init__.py`. No editable reinstall is required for the updated
entity exports.
