"""Shared settings for the 5-stock portfolio data pipeline."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORTFOLIO_DIR = ROOT / "portfolio_data"

# Portfolio formation lookback (optimization sample).
# Evaluation starts 3 August 2026 — do not include that period here.
FROM_DATE = "2025-08-01"
TO_DATE = "2026-07-31"

EXCHANGE = "nse"
BASE_URL = "https://api.tejhq.dev"

# Free / keyless OHLCV endpoint (unadjusted bhavcopy).
OHLCV_URL = f"{BASE_URL}/v1/ohlcv/{{exchange}}/{{symbol}}"

# Free-key adjusted endpoint (split / bonus / dividend adjusted).
ADJUSTED_URL = f"{BASE_URL}/v1/adjusted/{{exchange}}/{{symbol}}"

# Stay under keyless guidance of ~5 requests / 10 seconds.
REQUEST_PAUSE_SECONDS = 2.2
REQUEST_TIMEOUT_SECONDS = 60
MAX_RETRIES = 3

# If a single response returns this many rows, split the date window.
# Community docs mention ~250 rows/call; OpenAPI does not hard-code it.
MAX_ROWS_HINT = 250

PORTFOLIO_STOCKS = [
    {"symbol": "TECHM", "name": "Tech Mahindra Ltd."},
    {"symbol": "KOTAKBANK", "name": "Kotak Mahindra Bank Ltd."},
    {"symbol": "ADANIPORTS", "name": "Adani Ports and Special Economic Zone Ltd."},
    {"symbol": "DRREDDY", "name": "Dr. Reddy's Laboratories Ltd."},
    {"symbol": "BHARTIARTL", "name": "Bharti Airtel Ltd."},
]

SYMBOLS = [row["symbol"] for row in PORTFOLIO_STOCKS]

RAW_CSV = PORTFOLIO_DIR / "nse_daily_prices_raw.csv"
CLEAN_CSV = PORTFOLIO_DIR / "nse_daily_prices_clean.csv"
OHLCV_XLSX = PORTFOLIO_DIR / "nse_daily_ohlcv.xlsx"
RETURNS_CSV = PORTFOLIO_DIR / "portfolio_returns.csv"
CORR_CSV = PORTFOLIO_DIR / "correlation_matrix.csv"
QUALITY_TXT = PORTFOLIO_DIR / "data_quality_report.txt"
