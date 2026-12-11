from decimal import Decimal
from typing import Any

from ..backend_client import CurrencyCode, fetch_currency_conversion
from ..config import load_settings


async def convert_currency(
    amount: Decimal,
    from_currency: CurrencyCode,
    to_currency: CurrencyCode,
) -> dict[str, Any]:
    """Convert one amount using the latest available exchange rate.

    This tool is for current, one-off conversions. It does not accept a
    historical date; use get_transactions for transaction-date conversions.

    Args:
        amount: Amount to convert.
        from_currency: Source currency code.
        to_currency: Target currency code.
    """
    if not amount.is_finite():
        raise ValueError("amount must be finite.")

    return await fetch_currency_conversion(
        load_settings(),
        amount,
        from_currency,
        to_currency,
    )
