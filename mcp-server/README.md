# BudgetManager MCP Server

A FastMCP server for read-only access to BudgetManager. The `ping` tool is a
standalone smoke test; `get_categories` and `get_transactions` fetch data from
the BudgetManager backend.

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

The MCP service joins the Compose network as `mcp` and reaches the backend at
`http://backend:8001` by default.

## Transactions tool

`get_transactions` calls the backend's `GET /transactions/get_transactions`
endpoint. It accepts optional inclusive `from_date` and `to_date` values in
`YYYY-MM-DD` format, `include_drafts` (default `false`), and
`reporting_currency` (default `EUR`; allowed values: `USD`, `EUR`, `GBP`, `BGN`,
`ALL`, and `CHF`). If both dates are omitted, it requests the current UTC
month-to-date. If one date is supplied, the other bound remains open, matching
the backend endpoint's behavior.

The tool returns the backend response grouped into incomes, expenses,
transfers, buys, and sells. Original transaction amounts and currencies are
preserved, and each transaction includes an amount converted to the reporting
currency using rates for its transaction date. The tool does not add
transaction-type, category, or column filters, and the endpoint returns all
matching transactions without pagination.

## Categories tool

`get_categories` retrieves available transaction categories from the backend.
Its `transaction_type` parameter accepts `expense` or `income` and defaults to
`expense`. The response contains each category's ID, name (`category`), and
type, ordered alphabetically. Use a returned ID when specifying a category in
a transaction workflow.

## Currency conversion tool

`convert_currency` converts a one-off amount between supported currencies
using the latest available exchange rate. It accepts `amount`, `from_currency`,
and `to_currency`; currency codes are limited to `USD`, `EUR`, `GBP`, `BGN`,
`ALL`, and `CHF`. It does not accept a historical date. For transaction-date
conversions, use `get_transactions` with `reporting_currency`.

## Account tools

`list_accounts` lists the authenticated user's active accounts with their IDs,
names, and types. Soft-deleted accounts are excluded. Use an account ID with
`get_account_overview` to retrieve its balances, holdings, and allocations.
The overview accepts `reporting_currency` (default `EUR`) and converts its
monetary values to that currency.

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

From the repository root, copy `mcp-server/.env.example` to `.env` and set
`BUDGETMANAGER_API_TOKEN` to the BudgetManager user's DRF token. The existing
root `.gitignore` ignores `.env`. The token is required for backend-backed
tools such as `get_transactions`, `get_categories`, `convert_currency`,
`list_accounts`, and `get_account_overview`; do not commit it or log it.

`budgetmanager_mcp.auth.backend_auth_headers` creates the DRF token header and
raises an error if no token is configured. The `ping` tool does not require the
backend token.

Inbound MCP access is not separately authenticated in this initial version;
it relies on Tailscale Serve and tailnet access controls.

## Local checks

```sh
uv sync
uv run python -m unittest discover -s tests
```

The tests exercise the MCP tool catalog, date-range defaults, backend request,
and authorization-header behavior.
