#!/usr/bin/env python3
"""Place a test market order on Alpaca and report the result.

Defaults to a 1-share market BUY of TSLA on the paper endpoint. Submits the
order, waits for it to fill (or fail), and prints a summary plus the resulting
position.

Safety:
  * Paper trading (fake money) is the default.
  * Placing a LIVE order (real money) requires the explicit --confirm flag.

Credentials are loaded from .env / environment (see alpaca_client).

Usage:
    python3 place_order.py                          # paper, 1 share TSLA
    python3 place_order.py --symbol AAPL --qty 2    # paper, 2 shares AAPL
    python3 place_order.py --live --confirm         # live (real money!)
"""

import argparse
import time

from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce

from alpaca_client import build_client, is_paper_endpoint


def main() -> int:
    parser = argparse.ArgumentParser(description="Place a test market order on Alpaca.")
    parser.add_argument("--symbol", default="TSLA", help="Ticker to buy (default: TSLA).")
    parser.add_argument("--qty", type=float, default=1, help="Quantity (default: 1).")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--paper", action="store_true", help="Force paper endpoint.")
    group.add_argument("--live", action="store_true", help="Force live endpoint.")
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Required to place a LIVE (real-money) order.",
    )
    args = parser.parse_args()

    if args.paper:
        paper = True
    elif args.live:
        paper = False
    else:
        paper = is_paper_endpoint()

    env_label = "PAPER" if paper else "LIVE"

    if not paper and not args.confirm:
        print(
            "Refusing to place a LIVE order without --confirm.\n"
            "Re-run with --confirm if you really mean to use real money."
        )
        return 1

    client = build_client(paper=paper)

    print(f"[{env_label}] Submitting market BUY: {args.qty} {args.symbol} ...")

    order_req = MarketOrderRequest(
        symbol=args.symbol,
        qty=args.qty,
        side=OrderSide.BUY,
        time_in_force=TimeInForce.DAY,
    )

    try:
        order = client.submit_order(order_req)
    except Exception as exc:  # noqa: BLE001
        print(f"Order submission failed: {exc}")
        return 1

    # Poll for a terminal/filled state for a short while.
    order_id = order.id
    for _ in range(15):
        order = client.get_order_by_id(order_id)
        if str(order.status) in (
            "OrderStatus.FILLED",
            "OrderStatus.REJECTED",
            "OrderStatus.CANCELED",
        ):
            break
        time.sleep(1)

    print("\n=== Order summary ===")
    print(f"Order id   : {order.id}")
    print(f"Symbol     : {order.symbol}")
    print(f"Side       : {order.side}")
    print(f"Qty        : {order.qty}")
    print(f"Status     : {order.status}")
    print(f"Filled qty : {order.filled_qty}")
    print(f"Avg price  : {order.filled_avg_price}")
    print(f"Submitted  : {order.submitted_at}")

    # Show the resulting position, if any.
    try:
        position = client.get_open_position(args.symbol)
        print("\n=== Position ===")
        print(f"Symbol     : {position.symbol}")
        print(f"Qty        : {position.qty}")
        print(f"Avg entry  : {position.avg_entry_price}")
        print(f"Market val : {position.market_value}")
    except Exception:  # noqa: BLE001 - no position yet (e.g. not filled)
        print("\nNo open position reported yet for", args.symbol)

    filled = str(order.status) == "OrderStatus.FILLED"
    return 0 if filled else 1


if __name__ == "__main__":
    raise SystemExit(main())
