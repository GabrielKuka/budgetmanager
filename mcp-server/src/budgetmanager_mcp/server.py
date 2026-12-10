from datetime import date
from typing import Any

from fastmcp import FastMCP

from .backend_client import fetch_transactions, resolve_transaction_dates
from .config import load_settings
from .constants import MCP_PATH, SERVER_NAME

mcp = FastMCP(SERVER_NAME)


@mcp.tool
def ping() -> str:
    """Confirm that the BudgetManager MCP server is responding."""
    return "BudgetManager MCP server is running."


@mcp.tool
async def get_transactions(
    from_date: date | None = None,
    to_date: date | None = None,
    include_drafts: bool = False,
) -> dict[str, Any]:
    """Fetch BudgetManager transactions, optionally filtered by inclusive dates.

    If both dates are omitted, returns transactions from the first of the
    current UTC month through today. A single provided date is used as the
    corresponding inclusive bound. Draft transactions are excluded by default.

    Args:
        from_date: Inclusive start date in YYYY-MM-DD format.
        to_date: Inclusive end date in YYYY-MM-DD format.
        include_drafts: Whether to include draft transactions.
    """
    from_date, to_date = resolve_transaction_dates(from_date, to_date)
    return await fetch_transactions(
        load_settings(),
        from_date,
        to_date,
        include_drafts,
    )


def main() -> None:
    settings = load_settings()
    mcp.run(
        transport="http",
        host=settings.server_host,
        port=settings.server_port,
        path=MCP_PATH,
    )
