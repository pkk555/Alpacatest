#!/usr/bin/env python3
"""Connect to Alpaca Markets and check the account (read-only).

Authenticates and prints account details. Does NOT place, modify, or cancel
any orders. Credentials are loaded from .env / environment (see alpaca_client).

By default it uses the paper endpoint when APCA_API_BASE_URL points at paper,
otherwise live. Use --paper / --live to force one.

Usage:
    python3 check_account.py
    python3 check_account.py --paper
    python3 check_account.py --live
"""

import argparse

from alpaca_client import build_client, is_paper_endpoint


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only Alpaca account connectivity check."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--paper", action="store_true", help="Force the paper-trading endpoint."
    )
    group.add_argument(
        "--live", action="store_true", help="Force the live trading endpoint."
    )
    args = parser.parse_args()

    if args.paper:
        paper = True
    elif args.live:
        paper = False
    else:
        paper = is_paper_endpoint()

    env_label = "PAPER" if paper else "LIVE"
    client = build_client(paper=paper)

    try:
        account = client.get_account()
    except Exception as exc:  # noqa: BLE001 - surface any auth/network error clearly
        print(f"Failed to connect to Alpaca: {exc}")
        return 1

    print(f"Connected to Alpaca ({env_label}) successfully.\n")
    print(f"Account number : {account.account_number}")
    print(f"Status         : {account.status}")
    print(f"Currency       : {account.currency}")
    print(f"Cash           : {account.cash}")
    print(f"Buying power   : {account.buying_power}")
    print(f"Portfolio value: {account.portfolio_value}")
    print(f"Equity         : {account.equity}")
    print(f"Trading blocked: {account.trading_blocked}")
    print(f"Account blocked: {account.account_blocked}")
    print(f"Pattern day trader: {account.pattern_day_trader}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
