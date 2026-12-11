from typing import Any, Literal

from ..backend_client import fetch_categories
from ..config import load_settings


async def get_categories(
    transaction_type: Literal["expense", "income"] = "expense",
) -> list[dict[str, Any]]:
    """List available transaction categories, including their IDs and names.

    Use this to find a valid category ID when filtering or creating an
    expense or income transaction. Categories are returned alphabetically.

    Args:
        transaction_type: Category type to list: "expense" or "income".
            Defaults to "expense".
    """
    return await fetch_categories(load_settings(), transaction_type)
