#!/usr/bin/env python3
"""Alpaca MCP server (stdio).

Exposes the Alpaca trading + market-data API to an MCP client (Claude Desktop,
Claude Code, etc.) as a set of tools. Runs locally over stdio, so your API
secrets never leave your machine.

Capabilities:
    * Read-only:  account, positions, orders, market clock, assets, quotes,
                  trades, and historical bars.
    * Trading:    place / replace / cancel orders, close positions.

Credentials & config are read from environment variables:
    APCA_API_KEY_ID      your Alpaca API key id        (required)
    APCA_API_SECRET_KEY  your Alpaca API secret key    (required)
    ALPACA_PAPER         "true" (default) -> paper endpoint (fake money)
                         "false"          -> LIVE endpoint (real money)

SAFETY: This server can place real orders when ALPACA_PAPER=false. Trading
tools also require an explicit `confirm=True` argument so an order is never
submitted by accident. Start with paper trading until you trust the setup.
"""

from __future__ import annotations

import os
from typing import Any, Optional

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import (
    StockBarsRequest,
    StockLatestQuoteRequest,
    StockLatestTradeRequest,
)
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import (
    ClosePositionRequest,
    GetOrdersRequest,
    LimitOrderRequest,
    MarketOrderRequest,
    ReplaceOrderRequest,
    StopOrderRequest,
)
from mcp.server.fastmcp import FastMCP

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

API_KEY = os.environ.get("APCA_API_KEY_ID")
API_SECRET = os.environ.get("APCA_API_SECRET_KEY")
# Default to PAPER for safety; set ALPACA_PAPER=false to trade with real money.
PAPER = os.environ.get("ALPACA_PAPER", "true").strip().lower() not in (
    "false",
    "0",
    "no",
)
ENV_LABEL = "PAPER" if PAPER else "LIVE"

if not API_KEY or not API_SECRET:
    raise SystemExit(
        "Error: set APCA_API_KEY_ID and APCA_API_SECRET_KEY environment "
        "variables before starting the server."
    )

mcp = FastMCP("alpaca")

_trading = TradingClient(API_KEY, API_SECRET, paper=PAPER)
_data = StockHistoricalDataClient(API_KEY, API_SECRET)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _dump(obj: Any) -> Any:
    """Convert Alpaca pydantic models (or lists/dicts of them) to plain JSON."""
    if isinstance(obj, list):
        return [_dump(o) for o in obj]
    if isinstance(obj, dict):
        return {k: _dump(v) for k, v in obj.items()}
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    return obj


def _side(side: str) -> OrderSide:
    s = side.strip().lower()
    if s not in ("buy", "sell"):
        raise ValueError("side must be 'buy' or 'sell'")
    return OrderSide.BUY if s == "buy" else OrderSide.SELL


def _tif(time_in_force: str) -> TimeInForce:
    try:
        return TimeInForce(time_in_force.strip().lower())
    except ValueError as exc:
        valid = ", ".join(t.value for t in TimeInForce)
        raise ValueError(f"invalid time_in_force; choose one of: {valid}") from exc


def _timeframe(tf: str) -> TimeFrame:
    """Parse strings like '1Min', '5Min', '15Min', '1Hour', '1Day'."""
    mapping = {
        "min": TimeFrameUnit.Minute,
        "minute": TimeFrameUnit.Minute,
        "hour": TimeFrameUnit.Hour,
        "day": TimeFrameUnit.Day,
        "week": TimeFrameUnit.Week,
        "month": TimeFrameUnit.Month,
    }
    raw = tf.strip()
    num = "".join(c for c in raw if c.isdigit()) or "1"
    unit = "".join(c for c in raw if c.isalpha()).lower()
    if unit not in mapping:
        raise ValueError(
            "timeframe unit must be one of: Min, Hour, Day, Week, Month"
        )
    return TimeFrame(int(num), mapping[unit])


def _require_live_confirm(confirm: bool) -> Optional[dict]:
    """Guard trading actions behind an explicit confirmation flag."""
    if not confirm:
        return {
            "status": "not_submitted",
            "reason": (
                f"Refused: pass confirm=True to submit this {ENV_LABEL} action. "
                f"(endpoint = {ENV_LABEL})"
            ),
        }
    return None


# --------------------------------------------------------------------------- #
# Read-only tools
# --------------------------------------------------------------------------- #

@mcp.tool()
def get_environment() -> dict:
    """Report which Alpaca endpoint this server is using (PAPER or LIVE)."""
    return {"endpoint": ENV_LABEL, "paper": PAPER}


@mcp.tool()
def get_account() -> dict:
    """Get account summary: cash, buying power, equity, status, flags."""
    return _dump(_trading.get_account())


@mcp.tool()
def get_positions() -> list:
    """List all open positions."""
    return _dump(_trading.get_all_positions())


@mcp.tool()
def get_position(symbol: str) -> dict:
    """Get the open position for a single symbol (e.g. 'AAPL')."""
    return _dump(_trading.get_open_position(symbol.upper()))


@mcp.tool()
def get_orders(status: str = "open", limit: int = 50) -> list:
    """List orders. status is 'open', 'closed', or 'all'. limit caps results."""
    status_map = {
        "open": QueryOrderStatus.OPEN,
        "closed": QueryOrderStatus.CLOSED,
        "all": QueryOrderStatus.ALL,
    }
    key = status.strip().lower()
    if key not in status_map:
        raise ValueError("status must be 'open', 'closed', or 'all'")
    req = GetOrdersRequest(status=status_map[key], limit=limit)
    return _dump(_trading.get_orders(filter=req))


@mcp.tool()
def get_order(order_id: str) -> dict:
    """Get a single order by its id."""
    return _dump(_trading.get_order_by_id(order_id))


@mcp.tool()
def get_clock() -> dict:
    """Get market clock: whether the market is open, next open/close times."""
    return _dump(_trading.get_clock())


@mcp.tool()
def get_asset(symbol: str) -> dict:
    """Get asset details for a symbol: tradability, fractionable, shortable."""
    return _dump(_trading.get_asset(symbol.upper()))


@mcp.tool()
def get_latest_quote(symbol: str) -> dict:
    """Get the latest bid/ask quote for a stock symbol."""
    req = StockLatestQuoteRequest(symbol_or_symbols=symbol.upper())
    return _dump(_data.get_stock_latest_quote(req).get(symbol.upper()))


@mcp.tool()
def get_latest_trade(symbol: str) -> dict:
    """Get the latest trade (last price) for a stock symbol."""
    req = StockLatestTradeRequest(symbol_or_symbols=symbol.upper())
    return _dump(_data.get_stock_latest_trade(req).get(symbol.upper()))


@mcp.tool()
def get_stock_bars(symbol: str, timeframe: str = "1Day", limit: int = 30) -> list:
    """Get recent historical bars (OHLCV).

    timeframe examples: '1Min', '5Min', '15Min', '1Hour', '1Day'.
    limit is the max number of most-recent bars to return.
    """
    req = StockBarsRequest(
        symbol_or_symbols=symbol.upper(),
        timeframe=_timeframe(timeframe),
        limit=limit,
    )
    bars = _data.get_stock_bars(req)
    data = bars.data.get(symbol.upper(), []) if hasattr(bars, "data") else []
    return _dump(list(data))


# --------------------------------------------------------------------------- #
# Trading tools (gated behind confirm=True)
# --------------------------------------------------------------------------- #

@mcp.tool()
def place_market_order(
    symbol: str,
    side: str,
    qty: Optional[float] = None,
    notional: Optional[float] = None,
    time_in_force: str = "day",
    extended_hours: bool = False,
    confirm: bool = False,
) -> dict:
    """Place a market order. Provide either qty (shares) or notional (dollars).

    side is 'buy' or 'sell'. Requires confirm=True to actually submit.
    Submits to the {LIVE/PAPER} endpoint this server is configured for.
    """
    blocked = _require_live_confirm(confirm)
    if blocked:
        return blocked
    if (qty is None) == (notional is None):
        raise ValueError("provide exactly one of qty or notional")
    req = MarketOrderRequest(
        symbol=symbol.upper(),
        side=_side(side),
        qty=qty,
        notional=notional,
        time_in_force=_tif(time_in_force),
        extended_hours=extended_hours,
    )
    return _dump(_trading.submit_order(req))


@mcp.tool()
def place_limit_order(
    symbol: str,
    side: str,
    limit_price: float,
    qty: Optional[float] = None,
    notional: Optional[float] = None,
    time_in_force: str = "day",
    extended_hours: bool = False,
    confirm: bool = False,
) -> dict:
    """Place a limit order at limit_price. Provide either qty or notional.

    side is 'buy' or 'sell'. Requires confirm=True to actually submit.
    """
    blocked = _require_live_confirm(confirm)
    if blocked:
        return blocked
    if (qty is None) == (notional is None):
        raise ValueError("provide exactly one of qty or notional")
    req = LimitOrderRequest(
        symbol=symbol.upper(),
        side=_side(side),
        limit_price=limit_price,
        qty=qty,
        notional=notional,
        time_in_force=_tif(time_in_force),
        extended_hours=extended_hours,
    )
    return _dump(_trading.submit_order(req))


@mcp.tool()
def place_stop_order(
    symbol: str,
    side: str,
    stop_price: float,
    qty: float,
    time_in_force: str = "day",
    confirm: bool = False,
) -> dict:
    """Place a stop order that triggers a market order at stop_price.

    side is 'buy' or 'sell'. Requires confirm=True to actually submit.
    """
    blocked = _require_live_confirm(confirm)
    if blocked:
        return blocked
    req = StopOrderRequest(
        symbol=symbol.upper(),
        side=_side(side),
        stop_price=stop_price,
        qty=qty,
        time_in_force=_tif(time_in_force),
    )
    return _dump(_trading.submit_order(req))


@mcp.tool()
def replace_order(
    order_id: str,
    qty: Optional[float] = None,
    limit_price: Optional[float] = None,
    stop_price: Optional[float] = None,
    time_in_force: Optional[str] = None,
    confirm: bool = False,
) -> dict:
    """Modify an existing open order. Only the provided fields are changed.

    Requires confirm=True to actually submit the change.
    """
    blocked = _require_live_confirm(confirm)
    if blocked:
        return blocked
    req = ReplaceOrderRequest(
        qty=int(qty) if qty is not None else None,
        limit_price=limit_price,
        stop_price=stop_price,
        time_in_force=_tif(time_in_force) if time_in_force else None,
    )
    return _dump(_trading.replace_order_by_id(order_id, req))


@mcp.tool()
def cancel_order(order_id: str, confirm: bool = False) -> dict:
    """Cancel a single open order by id. Requires confirm=True."""
    blocked = _require_live_confirm(confirm)
    if blocked:
        return blocked
    _trading.cancel_order_by_id(order_id)
    return {"status": "canceled", "order_id": order_id}


@mcp.tool()
def cancel_all_orders(confirm: bool = False) -> Any:
    """Cancel ALL open orders. Requires confirm=True."""
    blocked = _require_live_confirm(confirm)
    if blocked:
        return blocked
    return _dump(_trading.cancel_orders())


@mcp.tool()
def close_position(
    symbol: str,
    qty: Optional[float] = None,
    percentage: Optional[float] = None,
    confirm: bool = False,
) -> dict:
    """Close (liquidate) a position. Optionally close part by qty or percentage.

    Requires confirm=True. Provide at most one of qty or percentage.
    """
    blocked = _require_live_confirm(confirm)
    if blocked:
        return blocked
    if qty is not None and percentage is not None:
        raise ValueError("provide at most one of qty or percentage")
    close_req = None
    if qty is not None:
        close_req = ClosePositionRequest(qty=str(qty))
    elif percentage is not None:
        close_req = ClosePositionRequest(percentage=str(percentage))
    return _dump(_trading.close_position(symbol.upper(), close_options=close_req))


@mcp.tool()
def close_all_positions(cancel_orders: bool = True, confirm: bool = False) -> Any:
    """Liquidate ALL open positions. cancel_orders also cancels open orders.

    Requires confirm=True.
    """
    blocked = _require_live_confirm(confirm)
    if blocked:
        return blocked
    return _dump(_trading.close_all_positions(cancel_orders=cancel_orders))


if __name__ == "__main__":
    mcp.run()
