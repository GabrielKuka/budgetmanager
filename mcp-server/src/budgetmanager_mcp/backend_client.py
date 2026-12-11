from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Literal

import httpx

from .auth import backend_auth_headers
from .config import Settings

REQUEST_TIMEOUT_SECONDS = 10.0
TRANSACTIONS_PATH = "/transactions/get_transactions"
CurrencyCode = Literal["USD", "EUR", "GBP", "BGN", "ALL", "CHF"]
CURRENCY_CONVERT_PATH = "/currencies/convert"
ACCOUNTS_PATH = "/accounts/"
ACCOUNT_OVERVIEW_PATH = "/accounts"
CATEGORY_PATHS = {
    "income": "/transactions/incomecategories",
    "expense": "/transactions/expensecategories",
}


def resolve_transaction_dates(
    from_date: date | None,
    to_date: date | None,
    *,
    today: date | None = None,
) -> tuple[date | None, date | None]:
    if from_date is None and to_date is None:
        today = today or datetime.now(timezone.utc).date()
        from_date = today.replace(day=1)
        to_date = today

    if from_date and to_date and from_date > to_date:
        raise ValueError("from_date cannot be after to_date.")

    return from_date, to_date


async def fetch_transactions(
    settings: Settings,
    from_date: date | None,
    to_date: date | None,
    include_drafts: bool = False,
    reporting_currency: CurrencyCode = "EUR",
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    params: dict[str, str | bool] = {
        "include_drafts": include_drafts,
        "currency": reporting_currency,
    }
    if from_date is not None:
        params["from_date"] = from_date.isoformat()
    if to_date is not None:
        params["to_date"] = to_date.isoformat()

    payload = await _get_backend_json(
        settings,
        TRANSACTIONS_PATH,
        params=params,
        transport=transport,
    )
    if not isinstance(payload, dict):
        raise RuntimeError(
            "BudgetManager backend returned an unexpected response format."
        )

    return payload


async def fetch_categories(
    settings: Settings,
    transaction_type: Literal["expense", "income"],
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[dict[str, Any]]:
    payload = await _get_backend_json(
        settings,
        CATEGORY_PATHS[transaction_type],
        transport=transport,
    )
    if not isinstance(payload, list) or not all(
        isinstance(category, dict) for category in payload
    ):
        raise RuntimeError(
            "BudgetManager backend returned an unexpected response format."
        )

    return payload


async def fetch_currency_conversion(
    settings: Settings,
    amount: Decimal,
    from_currency: CurrencyCode,
    to_currency: CurrencyCode,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    path = f"{CURRENCY_CONVERT_PATH}/{from_currency}/{to_currency}/{amount}"
    payload = await _get_backend_json(
        settings,
        path,
        transport=transport,
    )
    if not isinstance(payload, dict):
        raise RuntimeError(
            "BudgetManager backend returned an unexpected response format."
        )

    return payload


async def fetch_accounts(
    settings: Settings,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[dict[str, Any]]:
    payload = await _get_backend_json(
        settings,
        ACCOUNTS_PATH,
        transport=transport,
    )
    if not isinstance(payload, list) or not all(
        isinstance(account, dict) for account in payload
    ):
        raise RuntimeError(
            "BudgetManager backend returned an unexpected response format."
        )

    return payload


async def fetch_account_overview(
    settings: Settings,
    account_id: int,
    reporting_currency: CurrencyCode = "EUR",
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    payload = await _get_backend_json(
        settings,
        f"{ACCOUNT_OVERVIEW_PATH}/{account_id}/overview",
        params={"currency": reporting_currency},
        transport=transport,
    )
    if not isinstance(payload, dict):
        raise RuntimeError(
            "BudgetManager backend returned an unexpected response format."
        )

    return payload


async def _get_backend_json(
    settings: Settings,
    path: str,
    *,
    params: dict[str, str | bool] | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Any:
    url = f"{settings.backend_api_base_url}{path}"
    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_SECONDS,
            transport=transport,
        ) as client:
            response = await client.get(
                url,
                headers=backend_auth_headers(settings.backend_api_token),
                params=params,
            )
    except httpx.TimeoutException as error:
        raise RuntimeError(
            "BudgetManager backend request timed out."
        ) from error
    except httpx.RequestError as error:
        raise RuntimeError(
            "Could not reach the BudgetManager backend."
        ) from error

    if response.is_error:
        try:
            error_body = response.json()
        except ValueError:
            error_body = {}
        detail = (
            error_body.get("error") or error_body.get("detail")
            if isinstance(error_body, dict)
            else None
        )
        message = f"BudgetManager backend returned HTTP {response.status_code}"
        if isinstance(detail, str) and detail:
            message = f"{message}: {detail}"
        raise RuntimeError(f"{message}.")

    try:
        payload = response.json()
    except ValueError as error:
        raise RuntimeError(
            "BudgetManager backend returned invalid JSON."
        ) from error

    return payload
