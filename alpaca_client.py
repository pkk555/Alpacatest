"""Shared helper for building an authenticated Alpaca TradingClient.

Loads credentials from a .env file (if present) and the environment:
    APCA_API_KEY_ID      Alpaca API key id
    APCA_API_SECRET_KEY  Alpaca API secret key
    APCA_API_BASE_URL    (optional) endpoint; used only to detect paper vs live

Credentials live in .env, which is gitignored and must never be committed.
"""

import os
import sys

from dotenv import load_dotenv
from alpaca.trading.client import TradingClient

# Load .env from the project directory into the environment (does not override
# variables that are already set in the real environment).
load_dotenv()


def is_paper_endpoint() -> bool:
    """True if the configured base URL points at the paper endpoint."""
    base_url = os.environ.get("APCA_API_BASE_URL", "")
    return "paper" in base_url.lower()


def build_client(paper: bool) -> TradingClient:
    """Return an authenticated TradingClient, or exit with a clear error."""
    api_key = os.environ.get("APCA_API_KEY_ID")
    api_secret = os.environ.get("APCA_API_SECRET_KEY")

    if not api_key or not api_secret:
        print(
            "Error: APCA_API_KEY_ID and APCA_API_SECRET_KEY are not set.\n"
            "Copy .env.example to .env and fill in your paper credentials.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    return TradingClient(api_key, api_secret, paper=paper)
