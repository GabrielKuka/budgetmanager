from fastmcp import FastMCP

from .config import load_settings
from .constants import MCP_PATH, SERVER_NAME

mcp = FastMCP(SERVER_NAME)


@mcp.tool
def ping() -> str:
    """Confirm that the BudgetManager MCP server is responding."""
    return "BudgetManager MCP server is running."


def main() -> None:
    settings = load_settings()
    mcp.run(
        transport="http",
        host=settings.server_host,
        port=settings.server_port,
        path=MCP_PATH,
    )
