"""Uniswap V2 subgraph queries."""

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

from offchain_lib.logging import get_logger

if TYPE_CHECKING:
    from .client import GraphClient


@dataclass
class V2TokenPrice:
    """Token price data from V2 subgraph."""

    derived_eth: float
    total_liquidity: float


@dataclass
class V2PositionResult:
    """Result from a V2 position query."""

    pair_address: str
    balance: int
    token0: str
    token1: str
    token0_symbol: str
    token1_symbol: str
    token0_decimals: int
    token1_decimals: int
    reserve0: int
    reserve1: int
    total_supply: int

    @staticmethod
    def from_dict(data: dict) -> "V2PositionResult":
        """Create from subgraph response dict."""
        pair = data["pair"]
        balance_str = data["liquidityTokenBalance"]
        balance = int(float(balance_str) * 10**18)

        return V2PositionResult(
            pair_address=pair["id"],
            balance=balance,
            token0=pair["token0"]["id"],
            token1=pair["token1"]["id"],
            token0_symbol=pair["token0"]["symbol"],
            token1_symbol=pair["token1"]["symbol"],
            token0_decimals=int(pair["token0"]["decimals"]),
            token1_decimals=int(pair["token1"]["decimals"]),
            reserve0=int(
                float(pair["reserve0"]) * 10 ** int(pair["token0"]["decimals"])
            ),
            reserve1=int(
                float(pair["reserve1"]) * 10 ** int(pair["token1"]["decimals"])
            ),
            total_supply=int(float(pair["totalSupply"]) * 10**18),
        )


@dataclass
class UniswapV2Graph:
    """Uniswap V2 subgraph queries."""

    client: "GraphClient"

    def get_positions_for_holder(
        self,
        holder: str,
        min_balance: int = 0,
        first: int = 1000,
    ) -> list[V2PositionResult]:
        """Get all V2 LP positions for a holder address.

        Uses automatic pagination to fetch all positions, not just the first batch.
        Will paginate through results until fewer than `first` results are returned
        or the maximum skip limit (5000) is reached.

        Args:
            holder: Address to query positions for
            min_balance: Minimum LP token balance to include (in wei). Default 0.
            first: Batch size per query (default 1000, max 1000). Used internally
                   for pagination but kept for backward compatibility.

        Returns:
            List of all V2PositionResult objects, deduplicated by pair_address

        Note:
            Due to The Graph's skip limit of 5000, this method can retrieve up to
            6000 positions. If a holder has more than 6000 positions, only the first
            6000 will be returned (ordered by liquidityTokenBalance descending).
        """
        query = """
        query GetPositions($holder: String!, $minBalance: BigInt!, $first: Int!, $skip: Int!) {
            liquidityPositions(
                where: { user: $holder, liquidityTokenBalance_gt: $minBalance }
                first: $first
                skip: $skip
                orderBy: liquidityTokenBalance
                orderDirection: desc
            ) {
                id
                liquidityTokenBalance
                pair {
                    id
                    token0 { id, symbol, decimals }
                    token1 { id, symbol, decimals }
                    reserve0
                    reserve1
                    totalSupply
                }
            }
        }
        """

        logger = get_logger()
        start_time = time.time()

        # Validate batch size
        batch_size = min(first, 1000)  # Cap at The Graph's limit

        # Pagination state
        all_positions: dict[str, V2PositionResult] = {}  # Dedupe by pair_address
        skip = 0
        max_skip = 5000

        while True:
            # Prepare variables
            variables = {
                "holder": holder.lower(),
                "minBalance": str(min_balance),
                "first": batch_size,
                "skip": skip,
            }

            # Execute query
            logger.debug(
                "[V2Graph] Fetching positions batch (skip=%d, limit=%d)",
                skip,
                batch_size,
            )
            data = self.client.query(query, variables)
            positions = data.get("liquidityPositions", [])

            # Parse and deduplicate
            for pos_data in positions:
                result = V2PositionResult.from_dict(pos_data)
                # Deduplicate by pair_address (keep first occurrence = highest balance)
                if result.pair_address not in all_positions:
                    all_positions[result.pair_address] = result

            # Check if we're done
            batch_count = len(positions)
            logger.info(
                "[V2Graph] Retrieved %d positions in batch %d (total: %d)",
                batch_count,
                (skip // batch_size) + 1,
                len(all_positions),
            )

            if batch_count < batch_size:
                # Received fewer results than requested, we've reached the end
                break

            # Move to next batch
            skip += batch_size

            # Check skip limit
            if skip > max_skip:
                logger.warning(
                    "[V2Graph] Reached skip limit of %d. Retrieved %d positions. "
                    "Holder may have more positions not included.",
                    max_skip,
                    len(all_positions),
                )
                break

        duration = time.time() - start_time
        logger.info(
            "[V2Graph] Query completed: %d positions retrieved in %.2fs",
            len(all_positions),
            duration,
        )

        # Return as list (order preserved from query: highest balance first)
        return list(all_positions.values())

    def get_token_prices(
        self,
        token_addresses: list[str],
    ) -> dict[str, V2TokenPrice]:
        """Get token prices in ETH with liquidity data from V2 pools."""
        query = """
        query GetPrices($tokens: [String!]!) {
            tokens(where: { id_in: $tokens }) {
                id
                derivedETH
                totalLiquidity
            }
        }
        """
        variables = {"tokens": [t.lower() for t in token_addresses]}
        data = self.client.query(query, variables)

        return {
            t["id"]: V2TokenPrice(
                derived_eth=float(t["derivedETH"]),
                total_liquidity=float(t["totalLiquidity"]),
            )
            for t in data["tokens"]
            if t["derivedETH"]
        }
