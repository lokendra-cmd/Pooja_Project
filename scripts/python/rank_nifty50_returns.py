"""Rank NIFTY 50 stocks by return between two closing dates.

Reads the per-stock CSV files created by main.py (TejHQ historical data),
calculates percentage returns, and writes a formatted Excel workbook.

Return (%) = ((Close on 30 Oct 2026 / Close on 3 Aug 2026) - 1) * 100

Also adds:
- Period Low = lowest daily low between 3 Aug 2026 and 30 Oct 2026
- Buy-at-Low Return (%) = ((Close on 30 Oct 2026 / Period Low) - 1) * 100

This script does not call any market-data API.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

from nifty50 import NIFTY_50

# ---------------------------------------------------------------------------
# Paths and analysis dates
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
OUTPUT_FILE = OUTPUT_DIR / "NIFTY50_August_October_2026_Ranking.xlsx"
OUTPUT_CSV = OUTPUT_DIR / "NIFTY50_August_October_2026_Ranking.csv"
SECTOR_CSV = OUTPUT_DIR / "NIFTY50_Sector_BuyAtLow_Summary.csv"

# Short Excel sheet titles (max 31 characters).
SECTOR_SHEET_NAMES = {
    "Automobile and Auto Components": "Auto Components",
    "Capital Goods": "Capital Goods",
    "Construction": "Construction",
    "Construction Materials": "Construction Materials",
    "Consumer Durables": "Consumer Durables",
    "Consumer Services": "Consumer Services",
    "Fast Moving Consumer Goods": "FMCG",
    "Financial Services": "Financial Services",
    "Healthcare": "Healthcare",
    "Information Technology": "Information Technology",
    "Metals & Mining": "Metals & Mining",
    "Oil Gas & Consumable Fuels": "Oil Gas Fuels",
    "Power": "Power",
    "Services": "Services",
    "Telecommunication": "Telecommunication",
}

START_DATE = pd.Timestamp("2026-08-03").date()
END_DATE = pd.Timestamp("2026-10-30").date()

# Excel colours for the Return % column.
GREEN_FILL = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
RED_FILL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
GREEN_FONT = Font(color="006100")
RED_FONT = Font(color="9C0006")
HEADER_FONT = Font(bold=True)
HEADER_FILL = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")


# ---------------------------------------------------------------------------
# Data loading helpers
# ---------------------------------------------------------------------------

def safe_filename(symbol: str) -> str:
    """Match the file names created by main.py."""
    return symbol.replace("/", "-").replace("\\", "-")


def load_stock_csv(symbol: str) -> pd.DataFrame | None:
    """Load one stock CSV from data/. Return None if the file is missing."""
    path = DATA_DIR / f"{safe_filename(symbol)}.csv"
    if not path.exists():
        return None

    frame = pd.read_csv(path)
    required = {"date", "close", "low"}
    missing_cols = required - set(frame.columns)
    if missing_cols:
        raise ValueError(
            f"{path.name} is missing required columns: {', '.join(sorted(missing_cols))}"
        )

    frame["date"] = pd.to_datetime(frame["date"]).dt.date
    return frame


def closing_price_on(frame: pd.DataFrame, target_date) -> float | None:
    """Return the close on an exact calendar date, or None if absent.

    Does not invent prices from nearby trading days.
    """
    matches = frame.loc[frame["date"] == target_date, "close"]
    if matches.empty:
        return None
    value = matches.iloc[0]
    if pd.isna(value):
        return None
    return float(value)


def period_low(frame: pd.DataFrame) -> float | None:
    """Lowest daily low between START_DATE and END_DATE (inclusive)."""
    window = frame[(frame["date"] >= START_DATE) & (frame["date"] <= END_DATE)]
    if window.empty or window["low"].isna().all():
        return None
    return float(window["low"].min())


def build_results_table() -> tuple[pd.DataFrame, list[dict]]:
    """Build one row per NIFTY 50 stock and collect incomplete-data notes."""
    rows: list[dict] = []
    incomplete: list[dict] = []

    for meta in NIFTY_50:
        symbol = meta["symbol"]
        company = meta["company"]
        sector = meta["sector"]

        issues: list[str] = []
        start_close = None
        end_close = None
        return_pct = None
        low_price = None
        buy_at_low_return = None

        try:
            frame = load_stock_csv(symbol)
        except ValueError as exc:
            issues.append(str(exc))
            frame = None

        if frame is None:
            issues.append("CSV file not found in data/")
        else:
            start_close = closing_price_on(frame, START_DATE)
            end_close = closing_price_on(frame, END_DATE)
            low_price = period_low(frame)

            if start_close is None:
                issues.append(f"No closing price on {START_DATE}")
            if end_close is None:
                issues.append(f"No closing price on {END_DATE}")
            if low_price is None:
                issues.append("No period low found between the analysis dates")

            # Only calculate when both prices are present and start is non-zero.
            if start_close is not None and end_close is not None:
                if start_close == 0:
                    issues.append("Closing price on 3 August 2026 is zero")
                else:
                    # Round to 6 decimals so Excel does not show float noise.
                    return_pct = round(((end_close / start_close) - 1.0) * 100.0, 6)

            # Return if bought at the period low and held to 30 Oct close.
            if low_price is not None and end_close is not None:
                if low_price == 0:
                    issues.append("Period low is zero")
                else:
                    buy_at_low_return = round(((end_close / low_price) - 1.0) * 100.0, 6)

        rows.append(
            {
                "Symbol": symbol,
                "Company Name": company,
                "Sector": sector,
                "Close on 3 August 2026": start_close,
                "Close on 30 October 2026": end_close,
                "Return %": return_pct,
                "Period Low": low_price,
                "Buy-at-Low Return %": buy_at_low_return,
            }
        )

        if issues:
            incomplete.append(
                {
                    "Symbol": symbol,
                    "Company Name": company,
                    "Issues": "; ".join(issues),
                }
            )

    results = pd.DataFrame(rows)

    # Stocks with a real return first (highest to lowest), incomplete last.
    complete = results[results["Return %"].notna()].sort_values(
        "Return %", ascending=False, kind="mergesort"
    )
    incomplete_rows = results[results["Return %"].isna()]
    ranked = pd.concat([complete, incomplete_rows], ignore_index=True)

    # Rank only stocks that have a calculated return.
    # Use pandas' nullable integer type so missing ranks stay blank (not NaN floats).
    ranks: list[int | None] = list(range(1, len(complete) + 1)) + [None] * len(incomplete_rows)
    ranked.insert(0, "Rank", pd.Series(ranks, dtype="Int64"))

    return ranked, incomplete


def summarize(ranked: pd.DataFrame) -> dict:
    """Compute summary statistics from the ranked table."""
    returns = ranked["Return %"].dropna()
    total = len(ranked)
    complete = len(returns)
    incomplete = total - complete

    summary = {
        "Total stocks in output": total,
        "Stocks with complete data (both closes)": complete,
        "Stocks with missing / incomplete data": incomplete,
        "Positive returns": int((returns > 0).sum()) if complete else 0,
        "Negative returns": int((returns < 0).sum()) if complete else 0,
        "Zero returns": int((returns == 0).sum()) if complete else 0,
        "Highest return (%)": float(returns.max()) if complete else None,
        "Lowest return (%)": float(returns.min()) if complete else None,
        "Average return (%)": float(returns.mean()) if complete else None,
        "Median return (%)": float(returns.median()) if complete else None,
    }
    return summary


def build_sector_summary(ranked: pd.DataFrame) -> pd.DataFrame:
    """Equal-weighted sector averages of Buy-at-Low Return %.

    Method: simple mean across stocks in the sector (equal weight).
    This is the right beginner method when market-cap weights are not used.
    Median is also shown because some sectors have few stocks / outliers.
    """
    usable = ranked.dropna(subset=["Buy-at-Low Return %"]).copy()
    if usable.empty:
        return pd.DataFrame(
            columns=[
                "Sector Rank",
                "Sector",
                "Stocks",
                "Avg Buy-at-Low Return %",
                "Median Buy-at-Low Return %",
                "Best Stock",
                "Best Stock Buy-at-Low %",
                "Worst Stock",
                "Worst Stock Buy-at-Low %",
            ]
        )

    rows: list[dict] = []
    for sector, group in usable.groupby("Sector", sort=False):
        best = group.loc[group["Buy-at-Low Return %"].idxmax()]
        worst = group.loc[group["Buy-at-Low Return %"].idxmin()]
        rows.append(
            {
                "Sector": sector,
                "Stocks": int(len(group)),
                "Avg Buy-at-Low Return %": round(float(group["Buy-at-Low Return %"].mean()), 6),
                "Median Buy-at-Low Return %": round(
                    float(group["Buy-at-Low Return %"].median()), 6
                ),
                "Best Stock": best["Symbol"],
                "Best Stock Buy-at-Low %": round(float(best["Buy-at-Low Return %"]), 6),
                "Worst Stock": worst["Symbol"],
                "Worst Stock Buy-at-Low %": round(float(worst["Buy-at-Low Return %"]), 6),
            }
        )

    summary = pd.DataFrame(rows).sort_values(
        "Avg Buy-at-Low Return %", ascending=False, kind="mergesort"
    )
    summary.insert(0, "Sector Rank", range(1, len(summary) + 1))
    return summary.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Excel writing
# ---------------------------------------------------------------------------

def autosize_columns(worksheet) -> None:
    """Widen columns so headers and values are readable."""
    for column_cells in worksheet.columns:
        max_length = 0
        column_letter = get_column_letter(column_cells[0].column)
        for cell in column_cells:
            value = "" if cell.value is None else str(cell.value)
            max_length = max(max_length, len(value))
        worksheet.column_dimensions[column_letter].width = min(max_length + 2, 45)


def _excel_ready(ranked: pd.DataFrame) -> pd.DataFrame:
    """Replace pandas NA/NaN with None so Excel cells stay truly blank."""
    clean = ranked.copy()
    return clean.astype(object).where(pd.notna(clean), None)


def _style_header(sheet) -> None:
    for cell in sheet[1]:
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def _format_price_and_return_columns(sheet, headers: list[str]) -> None:
    """Apply number formats and green/red colours to known columns."""
    price_names = [
        "Close on 3 August 2026",
        "Close on 30 October 2026",
        "Period Low",
    ]
    return_names = [
        "Return %",
        "Buy-at-Low Return %",
        "Avg Buy-at-Low Return %",
        "Median Buy-at-Low Return %",
        "Best Stock Buy-at-Low %",
        "Worst Stock Buy-at-Low %",
    ]

    price_cols = [headers.index(name) + 1 for name in price_names if name in headers]
    return_cols = [headers.index(name) + 1 for name in return_names if name in headers]

    for row_idx in range(2, sheet.max_row + 1):
        for col in price_cols:
            cell = sheet.cell(row=row_idx, column=col)
            if isinstance(cell.value, (int, float)):
                cell.number_format = "0.00"

        for col in return_cols:
            cell = sheet.cell(row=row_idx, column=col)
            if isinstance(cell.value, (int, float)):
                cell.number_format = '0.00"%"'
                if cell.value > 0:
                    cell.fill = GREEN_FILL
                    cell.font = GREEN_FONT
                elif cell.value < 0:
                    cell.fill = RED_FILL
                    cell.font = RED_FONT


def _write_table_sheet(workbook: Workbook, title: str, frame: pd.DataFrame, active: bool = False):
    """Write a formatted table to a new worksheet."""
    if active:
        sheet = workbook.active
        sheet.title = title
    else:
        sheet = workbook.create_sheet(title)

    for row in dataframe_to_rows(_excel_ready(frame), index=False, header=True):
        sheet.append(row)

    _style_header(sheet)
    _format_price_and_return_columns(sheet, list(frame.columns))
    sheet.freeze_panes = "A2"
    if sheet.max_row >= 1 and sheet.max_column >= 1:
        sheet.auto_filter.ref = sheet.dimensions
    autosize_columns(sheet)
    return sheet


def write_ranking_sheet(workbook: Workbook, ranked: pd.DataFrame) -> None:
    """Create the main Ranking worksheet with coloured returns."""
    _write_table_sheet(workbook, "Ranking", ranked, active=True)


def write_sector_summary_sheet(workbook: Workbook, sector_summary: pd.DataFrame) -> None:
    """Create Sector Summary sheet sorted by avg buy-at-low return."""
    _write_table_sheet(workbook, "Sector Summary", sector_summary)


def write_sector_detail_sheets(workbook: Workbook, ranked: pd.DataFrame) -> None:
    """Create one sheet per sector with stocks sorted by buy-at-low return."""
    # Order sector sheets the same way as the Sector Summary ranking.
    sector_order = (
        ranked.dropna(subset=["Buy-at-Low Return %"])
        .groupby("Sector")["Buy-at-Low Return %"]
        .mean()
        .sort_values(ascending=False)
        .index.tolist()
    )

    used_titles: set[str] = set()
    for sector in sector_order:
        group = ranked[ranked["Sector"] == sector].sort_values(
            "Buy-at-Low Return %", ascending=False, kind="mergesort"
        )
        detail = group[
            [
                "Symbol",
                "Company Name",
                "Close on 3 August 2026",
                "Close on 30 October 2026",
                "Return %",
                "Period Low",
                "Buy-at-Low Return %",
            ]
        ].reset_index(drop=True)
        detail.insert(0, "Rank in Sector", range(1, len(detail) + 1))

        title = SECTOR_SHEET_NAMES.get(sector, sector)[:31]
        # Avoid duplicate sheet names if shortening collides.
        base = title
        suffix = 2
        while title in used_titles:
            title = f"{base[:28]}_{suffix}"
            suffix += 1
        used_titles.add(title)

        _write_table_sheet(workbook, title, detail)


def write_notes_sheet(
    workbook: Workbook,
    summary: dict,
    incomplete: list[dict],
    ranked: pd.DataFrame,
    sector_summary: pd.DataFrame,
) -> None:
    """Create the Notes worksheet with method, summary, and data gaps."""
    sheet = workbook.create_sheet("Notes")

    top_sector = None
    top_avg = None
    if not sector_summary.empty:
        top_sector = sector_summary.iloc[0]["Sector"]
        top_avg = sector_summary.iloc[0]["Avg Buy-at-Low Return %"]

    lines = [
        ("Source / Data Notes", True),
        ("", False),
        ("Project", False),
        ("NIFTY 50 return ranking for Financial Analytics assignment", False),
        ("", False),
        ("Price source", False),
        ("TejHQ free NSE OHLCV API (GET /v1/ohlcv/nse/{symbol})", False),
        ("Docs: https://tejhq.dev/docs  |  Base URL: https://api.tejhq.dev", False),
        ("Local files", False),
        (f"Per-stock CSVs in: {DATA_DIR}", False),
        ("", False),
        ("Analysis dates", False),
        ("Start close date: 3 August 2026", False),
        ("End close date: 30 October 2026", False),
        ("", False),
        ("Return formula", False),
        ("Return (%) = ((Close on 30 Oct 2026 / Close on 3 Aug 2026) - 1) * 100", False),
        ("Period Low = minimum daily low price from 3 Aug 2026 through 30 Oct 2026", False),
        ("Buy-at-Low Return (%) = ((Close on 30 Oct 2026 / Period Low) - 1) * 100", False),
        ("Prices used are TejHQ raw OHLCV (exchange bhavcopy, not split-adjusted).", False),
        ("", False),
        ("Sector method", False),
        ("Sector return uses an equal-weighted average of Buy-at-Low Return %.", False),
        ("Equal-weighted mean = sum(stock buy-at-low returns) / number of stocks in sector.", False),
        ("This is appropriate when each stock is treated equally (no market-cap weights).", False),
        ("Median is also shown as a check against outlier stocks in small sectors.", False),
        ("Sectors are ranked by Avg Buy-at-Low Return % (highest first).", False),
        (
            f"Highest sector (buy-at-low): {top_sector} ({top_avg:.4f}%)"
            if top_sector is not None
            else "Highest sector (buy-at-low): n/a",
            False,
        ),
        ("", False),
        ("Workbook sheets", False),
        ("Ranking = all 50 stocks sorted by Aug->Oct Return %", False),
        ("Sector Summary = sectors sorted by Avg Buy-at-Low Return %", False),
        ("One sheet per sector = stocks in that sector sorted by Buy-at-Low Return %", False),
        ("", False),
        ("Ranking rule", False),
        ("Stocks with complete data are sorted by Return % descending (highest first).", False),
        ("Stocks missing either close are kept in the Ranking sheet with blank Rank/Return.", False),
        ("Missing prices are never filled from nearby trading days.", False),
        ("", False),
        ("Constituent list", False),
        ("NSE NIFTY 50 constituents as of 28 October 2026 (see nifty50.py)", False),
        ("Company Name and Sector come from that NSE constituent list.", False),
        ("", False),
        ("Workbook stock count check", False),
        (f"Expected NIFTY 50 count: 50", False),
        (f"Rows written to Ranking sheet: {len(ranked)}", False),
    ]

    if len(ranked) == 50:
        lines.append(("Check result: Ranking sheet contains all 50 stocks.", False))
    else:
        lines.append(
            (
                f"Check result: Ranking sheet has {len(ranked)} stocks, not 50. "
                "Update nifty50.py if the index membership changed.",
                False,
            )
        )

    lines.extend(
        [
            ("", False),
            ("Summary statistics (complete stocks only)", True),
            ("", False),
        ]
    )

    for key, value in summary.items():
        if isinstance(value, float):
            display = f"{value:.4f}"
        else:
            display = str(value)
        lines.append((f"{key}: {display}", False))

    lines.extend(
        [
            ("", False),
            ("Stocks with missing or incomplete data", True),
            ("", False),
        ]
    )

    if not incomplete:
        lines.append(("None. Every stock had closes on both analysis dates.", False))
    else:
        lines.append(("Symbol | Company Name | Issues", False))
        for item in incomplete:
            lines.append(
                (f"{item['Symbol']} | {item['Company Name']} | {item['Issues']}", False)
            )

    lines.extend(
        [
            ("", False),
            ("Reproducibility", True),
            ("1. Run: python main.py   (downloads CSVs into data/)", False),
            ("2. Run: python analyze.py   (builds this workbook in output/)", False),
            ("Generated file name: NIFTY50_August_October_2026_Ranking.xlsx", False),
        ]
    )

    for row_idx, (text, is_header) in enumerate(lines, start=1):
        cell = sheet.cell(row=row_idx, column=1, value=text)
        if is_header:
            cell.font = Font(bold=True, size=12)
        sheet.column_dimensions["A"].width = 110


def save_workbook(
    ranked: pd.DataFrame,
    summary: dict,
    incomplete: list[dict],
    sector_summary: pd.DataFrame,
) -> Path:
    """Write the Excel file under output/."""
    OUTPUT_DIR.mkdir(exist_ok=True)

    workbook = Workbook()
    write_ranking_sheet(workbook, ranked)
    write_sector_summary_sheet(workbook, sector_summary)
    write_sector_detail_sheets(workbook, ranked)
    write_notes_sheet(workbook, summary, incomplete, ranked, sector_summary)
    workbook.save(OUTPUT_FILE)

    # CSV copies are easy to open inside Cursor.
    ranked.to_csv(OUTPUT_CSV, index=False)
    sector_summary.to_csv(SECTOR_CSV, index=False)
    return OUTPUT_FILE


# ---------------------------------------------------------------------------
# Console reporting
# ---------------------------------------------------------------------------

def print_console_summary(
    ranked: pd.DataFrame,
    summary: dict,
    incomplete: list[dict],
    sector_summary: pd.DataFrame,
) -> None:
    """Print a short beginner-friendly summary in the terminal."""
    print()
    print("=== Ranking summary ===")
    print(f"Stocks in Ranking sheet: {summary['Total stocks in output']}")
    if summary["Total stocks in output"] != 50:
        print(
            "WARNING: Expected 50 stocks. "
            f"Found {summary['Total stocks in output']}. Check nifty50.py."
        )
    else:
        print("Stock count check: 50 / 50 rows present.")

    print(f"Complete data: {summary['Stocks with complete data (both closes)']}")
    print(f"Incomplete data: {summary['Stocks with missing / incomplete data']}")
    print(f"Positive returns: {summary['Positive returns']}")
    print(f"Negative returns: {summary['Negative returns']}")

    if summary["Highest return (%)"] is not None:
        print(f"Highest return: {summary['Highest return (%)']:.4f}%")
        print(f"Lowest return:  {summary['Lowest return (%)']:.4f}%")
        print(f"Average return: {summary['Average return (%)']:.4f}%")
        print(f"Median return:  {summary['Median return (%)']:.4f}%")
    else:
        print("No complete returns available yet. Download data with: python main.py")

    if incomplete:
        print()
        print("Stocks with missing data:")
        for item in incomplete:
            print(f"  - {item['Symbol']}: {item['Issues']}")

    print()
    print("=== Sector ranking by Avg Buy-at-Low Return % ===")
    print("Method: equal-weighted average of stocks in each sector")
    if sector_summary.empty:
        print("No sector summary available.")
    else:
        top = sector_summary.iloc[0]
        print(
            f"Highest sector: {top['Sector']} "
            f"({top['Avg Buy-at-Low Return %']:.4f}% avg, {int(top['Stocks'])} stocks)"
        )
        print()
        show = sector_summary[
            ["Sector Rank", "Sector", "Stocks", "Avg Buy-at-Low Return %", "Median Buy-at-Low Return %"]
        ]
        print(show.to_string(index=False))


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)

    if len(NIFTY_50) != 50:
        print(f"nifty50.py lists {len(NIFTY_50)} stocks, expected 50.")
        sys.exit(1)

    print(f"Reading CSV files from: {DATA_DIR}")
    print(f"Comparing closes on {START_DATE} and {END_DATE}")

    ranked, incomplete = build_results_table()
    summary = summarize(ranked)
    sector_summary = build_sector_summary(ranked)
    output_path = save_workbook(ranked, summary, incomplete, sector_summary)

    print_console_summary(ranked, summary, incomplete, sector_summary)
    print()
    print(f"Excel workbook saved to: {output_path}")
    print(f"CSV copy saved to:       {OUTPUT_CSV}")
    print(f"Sector CSV saved to:     {SECTOR_CSV}")


if __name__ == "__main__":
    main()
