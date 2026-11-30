"""Clean TejHQ downloads into aligned close panels and an Excel workbook."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils.dataframe import dataframe_to_rows

from portfolio_config import (
    CLEAN_CSV,
    FROM_DATE,
    OHLCV_XLSX,
    PORTFOLIO_DIR,
    QUALITY_TXT,
    RAW_CSV,
    SYMBOLS,
    TO_DATE,
)


def load_raw() -> pd.DataFrame:
    if not RAW_CSV.exists():
        print(f"Missing {RAW_CSV}. Run: python download_data.py")
        sys.exit(1)
    frame = pd.read_csv(RAW_CSV)
    if frame.empty:
        print("Raw file is empty.")
        sys.exit(1)
    frame["date"] = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
    return frame


def per_symbol_frames(raw: pd.DataFrame) -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    for symbol in SYMBOLS:
        part = raw.loc[raw["symbol"] == symbol].copy()
        part = part.sort_values("date")
        # Drop exact duplicate symbol-date rows if any.
        before = len(part)
        part = part.drop_duplicates(subset=["date"], keep="first")
        part["duplicate_dates_removed"] = before - len(part)
        out[symbol] = part.reset_index(drop=True)
    return out


def build_clean_panel(symbol_frames: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    """Outer-align all trading dates; do not fill missing prices."""
    close_parts = []
    adj_parts = []
    for symbol, frame in symbol_frames.items():
        close_parts.append(
            frame[["date", "close"]].rename(columns={"close": f"{symbol}_Close"})
        )
        if "adj_close" in frame.columns and frame["adj_close"].notna().any():
            adj_parts.append(
                frame[["date", "adj_close"]].rename(
                    columns={"adj_close": f"{symbol}_AdjClose"}
                )
            )

    combined = close_parts[0]
    for part in close_parts[1:]:
        combined = combined.merge(part, on="date", how="outer")

    for part in adj_parts:
        combined = combined.merge(part, on="date", how="outer")

    combined = combined.sort_values("date").reset_index(drop=True)

    # Guard: no evaluation-period leakage and no future beyond lookback end.
    combined = combined[
        (combined["date"] >= FROM_DATE) & (combined["date"] <= TO_DATE)
    ].reset_index(drop=True)

    quality = {
        "requested_from": FROM_DATE,
        "requested_to": TO_DATE,
        "actual_from": combined["date"].min() if not combined.empty else None,
        "actual_to": combined["date"].max() if not combined.empty else None,
        "aligned_trading_days": int(len(combined)),
        "missing_close_counts": {},
        "missing_adj_counts": {},
        "obs_per_symbol": {},
        "duplicate_dates_removed": {},
        "dates_beyond_to_date": int((combined["date"] > TO_DATE).sum()),
        "adjusted_columns_present": any(c.endswith("_AdjClose") for c in combined.columns),
    }

    for symbol in SYMBOLS:
        close_col = f"{symbol}_Close"
        quality["obs_per_symbol"][symbol] = int(combined[close_col].notna().sum())
        quality["missing_close_counts"][symbol] = int(combined[close_col].isna().sum())
        quality["duplicate_dates_removed"][symbol] = int(
            symbol_frames[symbol]["duplicate_dates_removed"].iloc[0]
            if not symbol_frames[symbol].empty
            else 0
        )
        adj_col = f"{symbol}_AdjClose"
        if adj_col in combined.columns:
            quality["missing_adj_counts"][symbol] = int(combined[adj_col].isna().sum())

    # Dates present for some stocks but missing for others.
    missing_date_report = []
    for symbol in SYMBOLS:
        close_col = f"{symbol}_Close"
        missing_dates = combined.loc[combined[close_col].isna(), "date"].tolist()
        if missing_dates:
            missing_date_report.append((symbol, missing_dates))
    quality["missing_date_lists"] = missing_date_report

    return combined, quality


def write_excel(
    symbol_frames: dict[str, pd.DataFrame],
    clean: pd.DataFrame,
    quality: dict,
) -> None:
    workbook = Workbook()
    # First sheet placeholder replaced below.
    default = workbook.active
    workbook.remove(default)

    for symbol in SYMBOLS:
        frame = symbol_frames[symbol].drop(columns=["duplicate_dates_removed"], errors="ignore")
        sheet = workbook.create_sheet(symbol)
        for row in dataframe_to_rows(frame, index=False, header=True):
            sheet.append(row)

    combined_sheet = workbook.create_sheet("Combined Data")
    for row in dataframe_to_rows(clean, index=False, header=True):
        combined_sheet.append(row)

    report = workbook.create_sheet("Data Quality Report")
    lines = _quality_lines(quality, retrieved_note="See data_quality_report.txt for full text.")
    for idx, line in enumerate(lines, start=1):
        cell = report.cell(row=idx, column=1, value=line)
        if line and not line.startswith(" ") and line.endswith(":") is False and idx == 1:
            cell.font = Font(bold=True)
    report.column_dimensions["A"].width = 100

    workbook.save(OHLCV_XLSX)


def _quality_lines(quality: dict, retrieved_note: str = "") -> list[str]:
    lines = [
        "Data Quality Report",
        "",
        "API used: TejHQ NSE OHLCV (GET /v1/ohlcv/nse/{symbol})",
        "Adjusted API: TejHQ NSE adjusted (GET /v1/adjusted/nse/{symbol}) when TEJ_API_KEY is set",
        f"Retrieval note: {retrieved_note}" if retrieved_note else "",
        f"Date range requested: {quality['requested_from']} to {quality['requested_to']}",
        f"Date range actually retrieved (aligned panel): {quality['actual_from']} to {quality['actual_to']}",
        f"Aligned trading days: {quality['aligned_trading_days']}",
        f"Rows with date > {TO_DATE}: {quality['dates_beyond_to_date']}",
        "",
        "Observations per stock (non-missing close):",
    ]
    for symbol, count in quality["obs_per_symbol"].items():
        lines.append(f"  - {symbol}: {count}")

    lines.append("")
    lines.append("Missing close values after date alignment:")
    for symbol, count in quality["missing_close_counts"].items():
        lines.append(f"  - {symbol}: {count}")

    lines.append("")
    lines.append("Duplicate symbol-date rows removed:")
    for symbol, count in quality["duplicate_dates_removed"].items():
        lines.append(f"  - {symbol}: {count}")

    lines.append("")
    if quality["adjusted_columns_present"]:
        lines.append("Price type: unadjusted OHLCV close + adjusted close (adj_close) available")
        lines.append("Missing adjusted-close values after alignment:")
        for symbol, count in quality["missing_adj_counts"].items():
            lines.append(f"  - {symbol}: {count}")
    else:
        lines.append(
            "Price type: unadjusted OHLCV close only "
            "(adj_close not available — set TEJ_API_KEY for /v1/adjusted)"
        )

    lines.append("")
    lines.append("Missing-date detail (dates present in panel but missing for a stock):")
    if not quality["missing_date_lists"]:
        lines.append("  None")
    else:
        for symbol, dates in quality["missing_date_lists"]:
            preview = ", ".join(dates[:10])
            more = f" ... (+{len(dates) - 10} more)" if len(dates) > 10 else ""
            lines.append(f"  - {symbol}: {len(dates)} dates — {preview}{more}")

    lines.append("")
    lines.append("Notes:")
    lines.append("  - Missing prices were NOT filled with zero.")
    lines.append("  - Missing prices were NOT forward-filled.")
    lines.append("  - Lookback ends 31 July 2026 (no evaluation-period data included).")
    return [line for line in lines if line is not None]


def write_quality_txt(quality: dict, raw: pd.DataFrame) -> None:
    retrieved = None
    if "retrieved_at_utc" in raw.columns and raw["retrieved_at_utc"].notna().any():
        retrieved = str(raw["retrieved_at_utc"].iloc[0])
    generated = (
        datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    )

    lines = _quality_lines(
        quality,
        retrieved_note=f"API retrieved_at_utc={retrieved}; report generated_at_utc={generated}",
    )
    lines.extend(
        [
            "",
            "API limitations:",
            "  - Keyless /v1/ohlcv returns unadjusted exchange bhavcopy prices.",
            "  - /v1/adjusted requires a free TEJ_API_KEY and provides adj_close.",
            "  - TejHQ docs recommend adj_close for return calculations across corporate actions.",
            "  - Keyless rate guidance: about 5 requests / 10 seconds per IP; 500 calls/day.",
            "  - Free key: 1,000 calls/day.",
        ]
    )
    QUALITY_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    PORTFOLIO_DIR.mkdir(exist_ok=True)
    raw = load_raw()
    symbol_frames = per_symbol_frames(raw)
    clean, quality = build_clean_panel(symbol_frames)

    # Rename date column for the assignment schema.
    clean_out = clean.rename(columns={"date": "Date"})
    clean_out.to_csv(CLEAN_CSV, index=False)
    write_excel(symbol_frames, clean_out, quality)
    write_quality_txt(quality, raw)

    print(f"Saved clean panel: {CLEAN_CSV}")
    print(f"Saved Excel workbook: {OHLCV_XLSX}")
    print(f"Saved quality report: {QUALITY_TXT}")
    print(f"Aligned trading days: {quality['aligned_trading_days']}")
    print("Missing closes:", quality["missing_close_counts"])


if __name__ == "__main__":
    main()
