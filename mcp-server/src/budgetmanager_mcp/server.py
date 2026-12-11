from fastmcp import FastMCP

from .config import load_settings
from .constants import MCP_PATH, SERVER_NAME
from .tools.convert_currency import convert_currency
from .tools.get_account_overview import get_account_overview
from .tools.get_categories import get_categories
from .tools.get_transactions import get_transactions
from .tools.list_accounts import list_accounts
from .tools.ping import ping

mcp = FastMCP(SERVER_NAME)
mcp.tool(ping)
mcp.tool(convert_currency)
mcp.tool(list_accounts)
mcp.tool(get_account_overview)
mcp.tool(get_categories)
mcp.tool(get_transactions)


def main() -> None:
    settings = load_settings()
    mcp.run(
        transport="http",
        host=settings.server_host,
        port=settings.server_port,
        path=MCP_PATH,
    )
