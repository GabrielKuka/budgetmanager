import os
from dataclasses import dataclass, field

from .constants import (
    BACKEND_API_BASE_URL_ENV,
    BACKEND_API_TOKEN_ENV,
    DEFAULT_BACKEND_API_BASE_URL,
    DEFAULT_SERVER_HOST,
    DEFAULT_SERVER_PORT,
)


@dataclass(frozen=True)
class Settings:
    server_host: str
    server_port: int
    backend_api_base_url: str
    backend_api_token: str | None = field(repr=False)


def load_settings() -> Settings:
    port_value = os.getenv("MCP_SERVER_PORT", str(DEFAULT_SERVER_PORT))
    try:
        port = int(port_value)
    except ValueError as error:
        raise RuntimeError("MCP_SERVER_PORT must be an integer.") from error

    if not 1 <= port <= 65535:
        raise RuntimeError("MCP_SERVER_PORT must be between 1 and 65535.")

    token = os.getenv(BACKEND_API_TOKEN_ENV, "").strip() or None

    return Settings(
        server_host=os.getenv("MCP_SERVER_HOST", DEFAULT_SERVER_HOST),
        server_port=port,
        backend_api_base_url=os.getenv(
            BACKEND_API_BASE_URL_ENV, DEFAULT_BACKEND_API_BASE_URL
        ).rstrip("/"),
        backend_api_token=token,
    )
