import unittest

from fastmcp import Client

from budgetmanager_mcp.auth import backend_auth_headers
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


class DummyToolTests(unittest.IsolatedAsyncioTestCase):
    async def test_ping_is_the_only_tool_and_responds(self) -> None:
        async with Client(mcp) as client:
            tools = await client.list_tools()
            self.assertEqual([tool.name for tool in tools], ["ping"])

            result = await client.call_tool("ping")
            self.assertEqual(
                result.content[0].text,
                "BudgetManager MCP server is running.",
            )


if __name__ == "__main__":
    unittest.main()
