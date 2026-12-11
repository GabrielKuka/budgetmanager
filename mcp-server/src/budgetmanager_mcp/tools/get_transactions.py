from datetime import date
from typing import Any

from ..backend_client import (
    ReportingCurrency,
    fetch_transactions,
    resolve_transaction_dates,
)
from ..config import load_settings


async def get_transactions(
    from_date: date | None = None,
    to_date: date | None = None,
    include_drafts: bool = False,
    reporting_currency: ReportingCurrency = "EUR",
) -> dict[str, Any]:
    """Fetch BudgetManager transactions, optionally filtered by inclusive dates.

    If both dates are omitted, returns transactions from the first of the
    current UTC month through today. A single provided date is used as the
    corresponding inclusive bound. Draft transactions are excluded by default.
    Original amounts and currencies are preserved; converted amounts are also
    returned in the reporting currency, using rates for each transaction date.

    Args:
        from_date: Inclusive start date in YYYY-MM-DD format.
        to_date: Inclusive end date in YYYY-MM-DD format.
        include_drafts: Whether to include draft transactions.
        reporting_currency: Currency for converted amounts. Accepts USD, EUR,
            GBP, BGN, ALL, or CHF; defaults to EUR.
    """
    from_date, to_date = resolve_transaction_dates(from_date, to_date)
    return await fetch_transactions(
        load_settings(),
        from_date,
        to_date,
        include_drafts,
        reporting_currency=reporting_currency,
    )
