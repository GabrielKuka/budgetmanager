# BudgetManager MCP Server

A FastMCP server for BudgetManager. The initial `ping` tool is a standalone
smoke test; it does not call the backend.

## Run with Docker Compose

From the repository root:

```sh
docker compose up --build -d mcp mcp-openapi-bridge
docker compose logs -f mcp mcp-openapi-bridge
```

The server uses FastMCP's Streamable HTTP transport at `/mcp`. Locally, connect
an MCP client to `http://127.0.0.1:8003/mcp`.

The host port is bound to loopback only. On the current host, Tailscale Serve
proxies HTTPS port `8443` to `http://127.0.0.1:8003`, making the MCP endpoint
available at `https://<device>.<tailnet>.ts.net:8443/mcp`. The Serve route is
tailnet-only and is configured on the host, not by Docker Compose.

To configure the same route on another host, first inspect existing routes with
`tailscale serve status` and preserve them:

```sh
sudo tailscale serve --bg --https=8443 8003
```

The MCP service joins the Compose network as `mcp`; future backend requests can
use `http://backend:8001`. No backend requests are made by the current tool.

## Open WebUI integration

The `mcp-openapi-bridge` service runs MCPO and translates the MCP tool interface
into an OpenAPI tool server. It connects to FastMCP over the private
`budget_network` and is reachable by Open WebUI over its existing
`open_webui_default` Docker network. It does not publish a host port.

In Open WebUI's Tool Servers settings, use this server URL:

```text
http://budgetmanager-mcp-openapi-bridge:8000
```

Open WebUI appends `/openapi.json` when validating a tool server. Do not enter
the FastMCP `/mcp` URL in this OpenAPI-specific setting. The Open WebUI Docker
network must already exist before starting the bridge.

## Backend authentication configuration

From the repository root, copy `mcp-server/.env.example` to `.env` if you want
to configure backend settings for future tools. `BUDGETMANAGER_API_TOKEN` is the
BudgetManager user's DRF token. The existing root `.gitignore` ignores `.env`.
The token is optional until backend integration is added; do not commit it or
log it.

`budgetmanager_mcp.auth.backend_auth_headers` creates the DRF token header and
raises an error if no token is configured. It is not used by the dummy tool.

Inbound MCP access is not separately authenticated in this initial version;
it relies on Tailscale Serve and tailnet access controls.

## Local checks

```sh
uv sync
uv run python -m unittest discover -s tests
```

The tests exercise the dummy tool over an in-memory MCP connection and verify
the future backend authorization header helper.
