# Alpacatest

A minimal, read-only connectivity test for [Alpaca Markets](https://alpaca.markets/).

`check_account.py` authenticates against the Alpaca trading API and prints your
account summary. It does **not** place, modify, or cancel any orders — it is
purely a connection/auth check.

By default it uses the **live** endpoint; pass `--paper` to test against
paper trading (fake money) instead.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in your live API keys
```

## Run

Provide credentials via environment variables (or your `.env`):

```bash
export APCA_API_KEY_ID=your_key_id
export APCA_API_SECRET_KEY=your_secret_key
python3 check_account.py            # live
python3 check_account.py --paper    # paper trading
```

Expected output on success:

```
Connected to Alpaca (LIVE) successfully.

Account number : ...
Status         : ACTIVE
...
```

## Notes

- This connects to the **live** endpoint (`paper=False`). Even so, this script
  only reads account data and never submits orders.
- Keep your API secret out of version control. `.env` is gitignored.
