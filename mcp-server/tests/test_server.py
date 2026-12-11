import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from fastmcp import Client
from fastmcp.exceptions import ToolError
import httpx

from budgetmanager_mcp.auth import backend_auth_headers
from budgetmanager_mcp.backend_client import (
    fetch_currency_conversion,
    fetch_transactions,
    resolve_transaction_dates,
)
from budgetmanager_mcp.config import Settings
from budgetmanager_mcp.server import mcp


class BackendAuthTests(unittest.TestCase):
    def test_builds_drf_token_header(self) -> None:
        self.assertEqual(
            backend_auth_headers("test-token"),
            {"Authorization": "Token test-token"},
        )

    def test_requires_token(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "not configured"):
            backend_auth_headers(None)


class TransactionDateTests(unittest.TestCase):
    def test_defaults_to_current_month_to_date(self) -> None:
        today = date(2026, 12, 11)
        self.assertEqual(
            resolve_transaction_dates(None, None, today=today),
            (date(2026, 12, 1), today),
        )

    def test_preserves_one_sided_date_ranges(self) -> None:
        from_date = date(2026, 1, 5)
        to_date = date(2026, 1, 20)
        self.assertEqual(
            resolve_transaction_dates(from_date, None),
            (from_date, None),
        )
        self.assertEqual(
            resolve_transaction_dates(None, to_date),
            (None, to_date),
        )

    def test_rejects_reversed_date_range(self) -> None:
        with self.assertRaisesRegex(ValueError, "cannot be after"):
            resolve_transaction_dates(date(2026, 2, 1), date(2026, 1, 31))


class BackendClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_converts_currency_using_backend_endpoint(self) -> None:
        settings = Settings(
            server_host="127.0.0.1",
            server_port=8003,
            backend_api_base_url="http://backend:8001",
            backend_api_token="test-token",
        )

        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(
                request.url.path,
                "/currencies/convert/USD/EUR/100.50",
            )
            self.assertEqual(
                request.headers["Authorization"], "Token test-token"
            )
            return httpx.Response(
                200,
                json={
                    "base_code": "USD",
                    "target_code": "EUR",
                    "conversion_result": 92.0,
                },
            )

        result = await fetch_currency_conversion(
            settings,
            Decimal("100.50"),
            "USD",
            "EUR",
            transport=httpx.MockTransport(handler),
        )
        self.assertEqual(result["conversion_result"], 92.0)

    async def test_fetches_transactions_with_auth_and_filters(self) -> None:
        settings = Settings(
            server_host="127.0.0.1",
            server_port=8003,
            backend_api_base_url="http://backend:8001",
            backend_api_token="test-token",
        )

        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(
                request.url.path, "/transactions/get_transactions"
            )
            self.assertEqual(
                request.headers["Authorization"], "Token test-token"
            )
            self.assertEqual(request.url.params["from_date"], "2026-12-01")
            self.assertEqual(request.url.params["to_date"], "2026-12-11")
            self.assertEqual(request.url.params["include_drafts"], "false")
            self.assertEqual(request.url.params["currency"], "EUR")
            return httpx.Response(200, json={"expenses": []})

        result = await fetch_transactions(
            settings,
            date(2026, 12, 1),
            date(2026, 12, 11),
            transport=httpx.MockTransport(handler),
        )
        self.assertEqual(result, {"expenses": []})

    async def test_can_include_drafts(self) -> None:
        settings = Settings(
            server_host="127.0.0.1",
            server_port=8003,
            backend_api_base_url="http://backend:8001",
            backend_api_token="test-token",
        )

        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.params["include_drafts"], "true")
            self.assertEqual(request.url.params["currency"], "EUR")
            return httpx.Response(200, json={"expenses": []})

        result = await fetch_transactions(
            settings,
            None,
            None,
            include_drafts=True,
            transport=httpx.MockTransport(handler),
        )
        self.assertEqual(result, {"expenses": []})

    async def test_surfaces_backend_error(self) -> None:
        settings = Settings(
            server_host="127.0.0.1",
            server_port=8003,
            backend_api_base_url="http://backend:8001",
            backend_api_token="test-token",
        )
        transport = httpx.MockTransport(
            lambda request: httpx.Response(
                400,
                json={"error": "Invalid from_date format."},
            )
        )

        with self.assertRaisesRegex(
            RuntimeError, "HTTP 400: Invalid from_date format"
        ):
            await fetch_transactions(
                settings,
                date(2026, 12, 1),
                None,
                transport=transport,
            )


class DummyToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_currency_conversion_tool_forwards_arguments(self) -> None:
        settings = Settings(
            server_host="127.0.0.1",
            server_port=8003,
            backend_api_base_url="http://backend:8001",
            backend_api_token="test-token",
        )
        conversion_mock = AsyncMock(
            return_value={
                "base_code": "USD",
                "target_code": "EUR",
                "conversion_result": 92.0,
            }
        )

        with (
            patch(
                "budgetmanager_mcp.tools.convert_currency.load_settings",
                return_value=settings,
            ),
            patch(
                "budgetmanager_mcp.tools.convert_currency.fetch_currency_conversion",
                conversion_mock,
            ),
        ):
            async with Client(mcp) as client:
                await client.call_tool(
                    "convert_currency",
                    {
                        "amount": 100.5,
                        "from_currency": "USD",
                        "to_currency": "EUR",
                    },
                )

        conversion_mock.assert_awaited_once_with(
            settings,
            Decimal("100.5"),
            "USD",
            "EUR",
        )

    async def test_currency_conversion_tool_exposes_supported_currencies(
        self,
    ) -> None:
        async with Client(mcp) as client:
            tools = await client.list_tools()
            tool = next(
                tool for tool in tools if tool.name == "convert_currency"
            )
            for name in ("from_currency", "to_currency"):
                self.assertCountEqual(
                    tool.inputSchema["properties"][name]["enum"],
                    ["USD", "EUR", "GBP", "BGN", "ALL", "CHF"],
                )

            with self.assertRaisesRegex(ToolError, "Input should be"):
                await client.call_tool(
                    "convert_currency",
                    {
                        "amount": 100,
                        "from_currency": "JPY",
                        "to_currency": "EUR",
                    },
                )

    async def test_get_transactions_exposes_dates_and_drafts(self) -> None:
        settings = Settings(
            server_host="127.0.0.1",
            server_port=8003,
            backend_api_base_url="http://backend:8001",
            backend_api_token="test-token",
        )
        fetch_mock = AsyncMock(return_value={"expenses": []})

        with (
            patch(
                "budgetmanager_mcp.tools.get_transactions.load_settings",
                return_value=settings,
            ),
            patch(
                "budgetmanager_mcp.tools.get_transactions.fetch_transactions",
                fetch_mock,
            ),
        ):
            async with Client(mcp) as client:
                await client.call_tool(
                    "get_transactions",
                    {
                        "from_date": "2026-12-01",
                        "to_date": "2026-12-11",
                        "include_drafts": True,
                        "reporting_currency": "USD",
                    },
                )

        fetch_mock.assert_awaited_once_with(
            settings,
            date(2026, 12, 1),
            date(2026, 12, 11),
            True,
            reporting_currency="USD",
        )

    async def test_get_transactions_currency_defaults_and_is_constrained(
        self,
    ) -> None:
        async with Client(mcp) as client:
            tool = next(
                tool
                for tool in await client.list_tools()
                if tool.name == "get_transactions"
            )
            currency_schema = tool.inputSchema["properties"][
                "reporting_currency"
            ]
            self.assertEqual(currency_schema["default"], "EUR")
            self.assertCountEqual(
                currency_schema["enum"],
                ["USD", "EUR", "GBP", "BGN", "ALL", "CHF"],
            )

            with self.assertRaisesRegex(ToolError, "Input should be"):
                await client.call_tool(
                    "get_transactions",
                    {"reporting_currency": "JPY"},
                )

    async def test_tools_are_registered_and_ping_responds(self) -> None:
        async with Client(mcp) as client:
            tools = await client.list_tools()
            self.assertCountEqual(
                [tool.name for tool in tools],
                [
                    "convert_currency",
                    "get_categories",
                    "get_transactions",
                    "ping",
                ],
            )

            result = await client.call_tool("ping")
            self.assertEqual(
                result.content[0].text,
                "BudgetManager MCP server is running.",
            )


if __name__ == "__main__":
    unittest.main()
