def backend_auth_headers(token: str | None) -> dict[str, str]:
    """Build the DRF token-authentication header for future API requests."""
    if not token:
        raise RuntimeError("BUDGETMANAGER_API_TOKEN is not configured.")

    return {"Authorization": f"Token {token}"}
