"""Base GraphQL client for The Graph queries."""

import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

from offchain_lib.errors import GraphQueryError
from offchain_lib.logging import get_logger


@dataclass
class GraphClient:
    """Base client for The Graph queries."""

    url: str
    api_key: str | None = None
    timeout_seconds: int = 30

    def query(
        self, query: str, variables: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Execute a GraphQL query.

        Args:
            query: GraphQL query string
            variables: Optional query variables

        Returns:
            Query result data

        Raises:
            GraphQueryError: If the query fails or returns errors
            httpx.HTTPError: If the HTTP request fails
        """
        logger = get_logger()
        query_name = self._extract_query_name(query)

        logger.debug("[Graph] Executing query: %s", query_name)
        start_time = time.time()

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload: dict[str, Any] = {"query": query}
        if variables:
            payload["variables"] = variables

        try:
            response = httpx.post(
                self.url,
                json=payload,
                headers=headers,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()

            result = response.json()
            if "errors" in result:
                error_messages = [e.get("message", str(e)) for e in result["errors"]]
                raise GraphQueryError(
                    f"GraphQL query failed: {'; '.join(error_messages)}",
                    errors=result["errors"],
                )

            data = result.get("data", {})

            duration = time.time() - start_time
            response_size = len(str(data))
            logger.info(
                "[Graph] Query %s completed in %.2fs (%d bytes)",
                query_name,
                duration,
                response_size,
            )

            return data
        except httpx.HTTPError as e:
            logger.error(
                "[Graph] HTTP error for query %s: %s (URL: %s)",
                query_name,
                str(e),
                self.url,
            )
            raise

    def _extract_query_name(self, query: str) -> str:
        """Extract query name from GraphQL query string."""
        match = re.search(r"query\s+(\w+)", query)
        if match:
            return match.group(1)
        return "Unknown"
