"""Calculate daily simple returns and the Pearson correlation matrix."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from portfolio_config import (
    CLEAN_CSV,
    CORR_CSV,
    PORTFOLIO_DIR,
    RETURNS_CSV,
    SYMBOLS,
)


def choose_price_columns(clean: pd.DataFrame) -> tuple[dict[str, str], str]:
    """Prefer adjusted close when available for all symbols."""
    adj_cols = {symbol: f"{symbol}_AdjClose" for symbol in SYMBOLS}
    close_cols = {symbol: f"{symbol}_Close" for symbol in SYMBOLS}

    if all(col in clean.columns for col in adj_cols.values()):
        # Require enough non-null adjusted values to be useful.
        if all(clean[col].notna().sum() > 2 for col in adj_cols.values()):
            return adj_cols, "adj_close (TejHQ /v1/adjusted)"

    if all(col in clean.columns for col in close_cols.values()):
        return close_cols, "close (TejHQ /v1/ohlcv unadjusted bhavcopy)"

    print("Clean file is missing required price columns.")
    sys.exit(1)


def main() -> None:
    PORTFOLIO_DIR.mkdir(exist_ok=True)

    if not CLEAN_CSV.exists():
        print(f"Missing {CLEAN_CSV}. Run: python clean_data.py")
        sys.exit(1)

    clean = pd.read_csv(CLEAN_CSV)
    if "Date" not in clean.columns:
        print("Clean file must contain a Date column.")
        sys.exit(1)

    clean["Date"] = pd.to_datetime(clean["Date"]).dt.strftime("%Y-%m-%d")
    clean = clean.sort_values("Date").reset_index(drop=True)

    price_cols, price_basis = choose_price_columns(clean)
    prices = clean[["Date"] + [price_cols[s] for s in SYMBOLS]].copy()
    prices = prices.rename(columns={price_cols[s]: s for s in SYMBOLS})

    # Daily simple returns: R_t = P_t / P_{t-1} - 1
    # Do not fill missing prices; a missing price yields a missing return.
    returns = prices[["Date"]].copy()
    for symbol in SYMBOLS:
        series = pd.to_numeric(prices[symbol], errors="coerce")
        returns[symbol] = series / series.shift(1) - 1.0

    # Drop the first row (no prior price) and any row that is entirely empty.
    returns = returns.iloc[1:].reset_index(drop=True)
    returns.to_csv(RETURNS_CSV, index=False)

    # Pearson correlation on pairwise complete observations.
    corr = returns[SYMBOLS].corr(method="pearson")
    corr.to_csv(CORR_CSV)

    print(f"Price field used for returns: {price_basis}")
    print(f"Saved returns: {RETURNS_CSV}")
    print(f"Saved correlation matrix: {CORR_CSV}")
    print()
    print("Return coverage (non-null daily returns):")
    for symbol in SYMBOLS:
        print(f"  - {symbol}: {int(returns[symbol].notna().sum())}")
    print()
    print("Correlation matrix:")
    print(corr.round(4).to_string())

    # Basic sanity checks
    assert list(corr.columns) == SYMBOLS
    assert list(corr.index) == SYMBOLS
    assert not np.isinf(returns[SYMBOLS].to_numpy(dtype=float)).any()


if __name__ == "__main__":
    main()
