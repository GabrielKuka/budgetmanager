from datetime import date, datetime, timezone
from typing import Any

import httpx

from .auth import backend_auth_headers
from .config import Settings

REQUEST_TIMEOUT_SECONDS = 10.0
TRANSACTIONS_PATH = "/transactions/get_transactions"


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
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    params: dict[str, str | bool] = {"include_drafts": include_drafts}
    if from_date is not None:
        params["from_date"] = from_date.isoformat()
    if to_date is not None:
        params["to_date"] = to_date.isoformat()

    url = f"{settings.backend_api_base_url}{TRANSACTIONS_PATH}"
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

    if not isinstance(payload, dict):
        raise RuntimeError(
            "BudgetManager backend returned an unexpected response format."
        )

    return payload
