# Alpacatest

Tools for connecting to [Alpaca Markets](https://alpaca.markets/):

1. **`check_account.py`** — a minimal, read-only connectivity/auth check.
2. **`alpaca_mcp.py`** — a local (stdio) **MCP server** that exposes Alpaca
   trading + market data as tools for an MCP client (Claude Desktop, Claude
   Code, etc.).

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in your API keys
```

---

## 1. Connectivity check (`check_account.py`)

Read-only: authenticates and prints your account summary. It does **not**
place, modify, or cancel any orders.

```bash
export APCA_API_KEY_ID=your_key_id
export APCA_API_SECRET_KEY=your_secret_key
python3 check_account.py            # live
python3 check_account.py --paper    # paper trading
```

---

## 2. MCP server (`alpaca_mcp.py`)

A local stdio MCP server. Your API secrets stay on your machine — nothing is
exposed to the network.

### Tools

**Read-only:** `get_environment`, `get_account`, `get_positions`,
`get_position`, `get_orders`, `get_order`, `get_clock`, `get_asset`,
`get_latest_quote`, `get_latest_trade`, `get_stock_bars`.

**Trading:** `place_market_order`, `place_limit_order`, `place_stop_order`,
`replace_order`, `cancel_order`, `cancel_all_orders`, `close_position`,
`close_all_positions`.

### Safety model

- **Endpoint toggle** — `ALPACA_PAPER` controls which endpoint is used:
  - `true` (default) → paper trading (fake money)
  - `false` → **LIVE** trading (real money)
- **Explicit confirmation** — every trading tool requires `confirm=True` to
  actually submit. Without it, the call is refused and nothing happens. This
  prevents an assistant from placing an order by accident.

> ⚠️ **Live trading places real orders with real money.** Keep `ALPACA_PAPER=true`
> until you've tested the setup and trust it. Only set it to `false` when you
> intend to trade for real.

### Run it directly (for testing)

```bash
export APCA_API_KEY_ID=your_key_id
export APCA_API_SECRET_KEY=your_secret_key
export ALPACA_PAPER=true            # paper (safe). set false for LIVE.
python3 alpaca_mcp.py
```

### Connect from Claude Desktop

Add this to your `claude_desktop_config.json`
(macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "alpaca": {
      "command": "python3",
      "args": ["/absolute/path/to/Alpacatest/alpaca_mcp.py"],
      "env": {
        "APCA_API_KEY_ID": "your_key_id",
        "APCA_API_SECRET_KEY": "your_secret_key",
        "ALPACA_PAPER": "true"
      }
    }
  }
}
```

Use an absolute path to the script, and make sure the dependencies are
installed for the `python3` that the client launches. Restart the client after
editing the config.

### Connect from Claude Code

```bash
claude mcp add alpaca \
  -e APCA_API_KEY_ID=your_key_id \
  -e APCA_API_SECRET_KEY=your_secret_key \
  -e ALPACA_PAPER=true \
  -- python3 /absolute/path/to/Alpacatest/alpaca_mcp.py
```

---

## Notes

- Keep your API secret out of version control. `.env` is gitignored.
