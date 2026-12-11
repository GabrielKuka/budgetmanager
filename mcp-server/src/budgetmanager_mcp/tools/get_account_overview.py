from typing import Any

from ..backend_client import CurrencyCode, fetch_account_overview
from ..config import load_settings


async def get_account_overview(
    account_id: int,
    reporting_currency: CurrencyCode = "EUR",
) -> dict[str, Any]:
    """Get one of the user's account balances, holdings, and allocations.

    Monetary values are converted to the reporting currency.

    Args:
        account_id: Account ID returned by list_accounts.
        reporting_currency: Currency for monetary values. Defaults to EUR.
    """
    if account_id <= 0:
        raise ValueError("account_id must be a positive integer.")

    return await fetch_account_overview(
        load_settings(),
        account_id,
        reporting_currency,
    )
