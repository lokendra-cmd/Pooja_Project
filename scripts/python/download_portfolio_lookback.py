"""Download NSE daily prices from TejHQ for the portfolio lookback window.

Uses the official free endpoints documented at https://tejhq.dev/docs
and https://api.tejhq.dev/openapi.yaml:

- GET /v1/ohlcv/{exchange}/{symbol}?from=&to=   (keyless, unadjusted)
- GET /v1/adjusted/{exchange}/{symbol}?from=&to= (free key, adj_close)

Never prints API keys. Loads TEJ_API_KEY from .env when present.
"""

from __future__ import annotations

import os
import sys
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

from portfolio_config import (
    ADJUSTED_URL,
    EXCHANGE,
    FROM_DATE,
    MAX_RETRIES,
    MAX_ROWS_HINT,
    OHLCV_URL,
    PORTFOLIO_DIR,
    RAW_CSV,
    REQUEST_PAUSE_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    SYMBOLS,
    TO_DATE,
)


def load_api_key() -> str | None:
    load_dotenv(Path(__file__).resolve().parent / ".env")
    key = os.getenv("TEJ_API_KEY", "").strip()
    return key or None


def auth_headers(api_key: str | None) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _extract_rows(payload) -> list[dict]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("data"), list):
        return payload["data"]
    return []


def _safe_error(response: requests.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return "(non-JSON body)"
    if isinstance(body, dict):
        return str(body.get("message") or body.get("error") or body)
    return "(unexpected body)"


def fetch_endpoint(
    url_template: str,
    symbol: str,
    from_date: str,
    to_date: str,
    api_key: str | None,
) -> list[dict]:
    """Fetch one symbol/date-window; split the window if the row count hits the hint."""
    url = url_template.format(exchange=EXCHANGE, symbol=urllib.parse.quote(symbol))
    params = {"from": from_date, "to": to_date}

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
                return []
            time.sleep(2 * attempt)
            continue

        if response.status_code == 429:
            wait_seconds = 10 * attempt
            print(f"  Rate limited. Waiting {wait_seconds}s...")
            time.sleep(wait_seconds)
            continue

        if response.status_code == 401:
            print(f"  Auth required/failed for {url_template}: {_safe_error(response)}")
            return []

        if response.status_code >= 400:
            print(
                f"  HTTP {response.status_code} for {symbol} "
                f"{from_date}->{to_date}: {_safe_error(response)}"
            )
            if attempt == MAX_RETRIES:
                return []
            time.sleep(2 * attempt)
            continue

        rows = _extract_rows(response.json())
        # Defensive split if the API truncates large windows.
        if len(rows) >= MAX_ROWS_HINT and from_date != to_date:
            mid = _midpoint_date(from_date, to_date)
            if mid is None or mid <= from_date or mid >= to_date:
                return rows
            print(
                f"  {symbol}: got {len(rows)} rows (>= {MAX_ROWS_HINT}); "
                f"splitting {from_date}..{to_date} at {mid}"
            )
            time.sleep(REQUEST_PAUSE_SECONDS)
            left = fetch_endpoint(url_template, symbol, from_date, mid, api_key)
            time.sleep(REQUEST_PAUSE_SECONDS)
            right_start = (
                datetime.strptime(mid, "%Y-%m-%d").date() + timedelta(days=1)
            ).isoformat()
            right = fetch_endpoint(url_template, symbol, right_start, to_date, api_key)
            return left + right

        return rows

    return []


def _midpoint_date(from_date: str, to_date: str) -> str | None:
    start = datetime.strptime(from_date, "%Y-%m-%d").date()
    end = datetime.strptime(to_date, "%Y-%m-%d").date()
    if end <= start:
        return None
    return (start + (end - start) / 2).isoformat()


def download_symbol(symbol: str, api_key: str | None) -> pd.DataFrame:
    print(f"Downloading OHLCV: {symbol}")
    ohlcv_rows = fetch_endpoint(OHLCV_URL, symbol, FROM_DATE, TO_DATE, api_key)
    time.sleep(REQUEST_PAUSE_SECONDS)

    if not ohlcv_rows:
        print(f"  WARNING: no OHLCV rows for {symbol}")
        return pd.DataFrame()

    ohlcv = pd.DataFrame(ohlcv_rows)
    ohlcv["symbol"] = symbol
    ohlcv["source_endpoint"] = "ohlcv"
    ohlcv["price_basis"] = "unadjusted_bhavcopy"

    # Optional adjusted series (recommended by TejHQ for return calculations).
    if api_key:
        print(f"Downloading adjusted: {symbol}")
        adj_rows = fetch_endpoint(ADJUSTED_URL, symbol, FROM_DATE, TO_DATE, api_key)
        time.sleep(REQUEST_PAUSE_SECONDS)
        if adj_rows:
            adj = pd.DataFrame(adj_rows)[["date", "adj_close", "adj_factor_cumulative"]]
            ohlcv = ohlcv.merge(adj, on="date", how="left")
            ohlcv["adjusted_available"] = ohlcv["adj_close"].notna()
        else:
            ohlcv["adj_close"] = pd.NA
            ohlcv["adj_factor_cumulative"] = pd.NA
            ohlcv["adjusted_available"] = False
            print(f"  WARNING: adjusted data missing for {symbol}")
    else:
        ohlcv["adj_close"] = pd.NA
        ohlcv["adj_factor_cumulative"] = pd.NA
        ohlcv["adjusted_available"] = False
        print("  No TEJ_API_KEY — adjusted close not requested.")

    ohlcv["retrieved_at_utc"] = (
        datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    )
    return ohlcv


def main() -> None:
    PORTFOLIO_DIR.mkdir(exist_ok=True)
    api_key = load_api_key()

    print("TejHQ portfolio download")
    print(f"Date range: {FROM_DATE} to {TO_DATE}")
    print(f"Symbols: {', '.join(SYMBOLS)}")
    print(f"API key loaded: {'yes' if api_key else 'no (OHLCV keyless only)'}")
    print()

    frames: list[pd.DataFrame] = []
    for symbol in SYMBOLS:
        frame = download_symbol(symbol, api_key)
        if not frame.empty:
            frames.append(frame)

    if not frames:
        print("No data downloaded. Stopping.")
        sys.exit(1)

    raw = pd.concat(frames, ignore_index=True)

    # Preserve original fields; keep a stable column order when present.
    preferred = [
        "symbol",
        "date",
        "open",
        "high",
        "low",
        "close",
        "last",
        "prev_close",
        "volume",
        "turnover",
        "trades",
        "adj_close",
        "adj_factor_cumulative",
        "adjusted_available",
        "source_endpoint",
        "price_basis",
        "retrieved_at_utc",
    ]
    ordered = [c for c in preferred if c in raw.columns] + [
        c for c in raw.columns if c not in preferred
    ]
    raw = raw[ordered].sort_values(["symbol", "date"]).reset_index(drop=True)
    raw.to_csv(RAW_CSV, index=False)

    print()
    print(f"Saved raw data: {RAW_CSV}")
    print(f"Rows: {len(raw)}")
    print(raw.groupby("symbol").size().to_string())


if __name__ == "__main__":
    main()
