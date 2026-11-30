"""Download daily OHLCV for all NIFTY 50 stocks from TejHQ (free / keyless).

Uses:
  GET https://api.tejhq.dev/v1/ohlcv/nse/{symbol}?from=...&to=...

No Dhan account or paid Data API plan is required for this endpoint.
An optional TEJ_API_KEY in .env is supported but not required for OHLCV.
"""

from __future__ import annotations

import os
import sys
import time
import urllib.parse
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

from nifty50 import NIFTY_50_SYMBOLS

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"

# Return window dates (to includes 30 Oct 2026).
START_DATE = "2026-08-03"
END_DATE = "2026-10-31"

BASE_URL = "https://api.tejhq.dev/v1/ohlcv/nse"
EXCHANGE = "nse"

# Keyless limit guidance: about 5 requests / 10 seconds per IP.
REQUEST_PAUSE_SECONDS = 2.2
MAX_RETRIES = 3
REQUEST_TIMEOUT_SECONDS = 60


def load_optional_api_key() -> str | None:
    """Load TEJ_API_KEY from .env if present. Never print the key."""
    load_dotenv(ROOT / ".env")
    key = os.getenv("TEJ_API_KEY", "").strip()
    return key or None


def auth_headers(api_key: str | None) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def safe_filename(symbol: str) -> str:
    return symbol.replace("/", "-").replace("\\", "-")


def fetch_ohlcv(symbol: str, api_key: str | None) -> list[dict] | None:
    """Download daily candles for one NSE symbol from TejHQ."""
    url = f"{BASE_URL}/{urllib.parse.quote(symbol)}"
    params = {"from": START_DATE, "to": END_DATE}

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(
                url,
                params=params,
                headers=auth_headers(api_key),
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            print(f"  Network error (attempt {attempt}/{MAX_RETRIES}): {exc}")
            if attempt == MAX_RETRIES:
                return None
            time.sleep(2 * attempt)
            continue

        if response.status_code == 429:
            wait_seconds = 10 * attempt
            print(f"  Rate limited (HTTP 429). Waiting {wait_seconds}s...")
            time.sleep(wait_seconds)
            continue

        if response.status_code == 404:
            print("  Symbol not found on TejHQ NSE OHLCV.")
            return None

        if response.status_code >= 400:
            message = _safe_error_message(response)
            print(f"  API error HTTP {response.status_code}: {message}")
            if attempt == MAX_RETRIES:
                return None
            time.sleep(2 * attempt)
            continue

        try:
            payload = response.json()
        except ValueError:
            print("  Empty or invalid JSON response.")
            return None

        rows = _extract_rows(payload)
        if not rows:
            print("  Empty response: no daily candles returned for this range.")
            return None

        return rows

    return None


def _extract_rows(payload) -> list[dict]:
    """TejHQ may return a list or {"data": [...], "meta": {...}}."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, list):
            return data
    return []


def _safe_error_message(response: requests.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return "(non-JSON body)"

    if not isinstance(body, dict):
        return "(unexpected body)"

    for key in ("error", "message", "detail", "errorMessage", "error_message"):
        if body.get(key):
            return str(body[key])
    return "(no error details)"


def rows_to_dataframe(rows: list[dict]) -> pd.DataFrame:
    """Keep the columns analyze.py expects: date, open, high, low, close, volume."""
    frame = pd.DataFrame(rows)
    for column in ("date", "open", "high", "low", "close", "volume"):
        if column not in frame.columns:
            raise ValueError(f"TejHQ row is missing required field: {column}")

    frame = frame[["date", "open", "high", "low", "close", "volume"]].copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.date
    return frame.sort_values("date").reset_index(drop=True)


def download_all_stocks(api_key: str | None) -> None:
    total = len(NIFTY_50_SYMBOLS)
    ok_count = 0
    fail_count = 0

    for index, symbol in enumerate(NIFTY_50_SYMBOLS, start=1):
        print(f"Downloading {index}/{total}: {symbol}")

        rows = fetch_ohlcv(symbol, api_key)
        if rows is None:
            fail_count += 1
            time.sleep(REQUEST_PAUSE_SECONDS)
            continue

        try:
            frame = rows_to_dataframe(rows)
        except ValueError as exc:
            print(f"  {exc}")
            fail_count += 1
            time.sleep(REQUEST_PAUSE_SECONDS)
            continue

        out_path = DATA_DIR / f"{safe_filename(symbol)}.csv"
        frame.to_csv(out_path, index=False)
        print(f"  Saved {len(frame)} daily rows to {out_path.name}")
        ok_count += 1
        time.sleep(REQUEST_PAUSE_SECONDS)

    print()
    print(f"Finished. Success: {ok_count}. Failed/skipped: {fail_count}.")
    print(f"CSV files are in: {DATA_DIR}")


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)

    api_key = load_optional_api_key()

    print("Data source: TejHQ free NSE OHLCV API")
    print(f"Endpoint pattern: {BASE_URL}/{{symbol}}")
    print(f"Date range: {START_DATE} to {END_DATE}")
    print(f"Stocks to download: {len(NIFTY_50_SYMBOLS)}")
    print(f"API key loaded: {'yes (optional)' if api_key else 'no (keyless mode)'}")
    print()

    download_all_stocks(api_key)


if __name__ == "__main__":
    main()
