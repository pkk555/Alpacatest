#!/usr/bin/env python3
"""Connect to Alpaca Markets (LIVE) and check the account.

This script is read-only: it authenticates and prints account details.
It does NOT place, modify, or cancel any orders.

Credentials are read from environment variables:
    APCA_API_KEY_ID      your Alpaca API key id
    APCA_API_SECRET_KEY  your Alpaca API secret key

Usage:
    export APCA_API_KEY_ID=...
    export APCA_API_SECRET_KEY=...
    python3 check_account.py
"""

import os
import sys

from alpaca.trading.client import TradingClient


def main() -> int:
    api_key = os.environ.get("APCA_API_KEY_ID")
    api_secret = os.environ.get("APCA_API_SECRET_KEY")

    if not api_key or not api_secret:
        print(
            "Error: set APCA_API_KEY_ID and APCA_API_SECRET_KEY environment "
            "variables before running.",
            file=sys.stderr,
        )
        return 1

    # paper=False -> connect to the LIVE trading endpoint.
    # This call is read-only; no orders are submitted.
    client = TradingClient(api_key, api_secret, paper=False)

    try:
        account = client.get_account()
    except Exception as exc:  # noqa: BLE001 - surface any auth/network error clearly
        print(f"Failed to connect to Alpaca: {exc}", file=sys.stderr)
        return 1

    print("Connected to Alpaca (LIVE) successfully.\n")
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
