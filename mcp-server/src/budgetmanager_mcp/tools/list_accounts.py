from typing import Any

from ..backend_client import fetch_accounts
from ..config import load_settings


async def list_accounts() -> list[dict[str, Any]]:
    """List the current user's active accounts for selecting an account."""
    accounts = await fetch_accounts(load_settings())
    return [
        {
            "id": account["id"],
            "name": account["name"],
            "type": account["type"],
            "type_display": account["type_display"],
        }
        for account in accounts
        if not account["deleted"]
    ]
