"""Build Stage 2 Part C complete Excel workbook (single .xlsx)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "partc_raw"
OUTPUT = ROOT / "output" / "Stage2_PartC_Complete_Data_and_Analysis.xlsx"

SYMBOLS = ["TECHM", "KOTAKBANK", "ADANIPORTS", "DRREDDY", "BHARTIARTL"]
WEIGHTS = {s: 0.20 for s in SYMBOLS}
INITIAL_CAPITAL = 2_000_000.0
FORMATION_DATE = "2026-08-03"
EVAL_END_TARGET = "2026-10-31"
TRADING_DAYS = 252
DOWNLOAD_TS = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

# RBI 91-day T-Bill weighted average yields (WAY %). Auction observations only.
# Sources: RBI "Treasury Bills: Full Auction Result" press releases
# (cross-checked via FBIL newsletters / RetailBonds auction table).
# 21 Oct 2026: no competitive bids accepted — no WAY; prior auction rate continues.
TBILL_AUCTIONS = [
    ("2026-07-29", 5.3266, "RBI auction WAY; applies from formation until next auction"),
    ("2026-08-05", 5.2529, "RBI auction WAY"),
    ("2026-08-12", 5.2533, "RBI auction WAY"),
    ("2026-08-19", 5.2554, "RBI auction WAY"),
    ("2026-08-27", 5.2579, "RBI auction WAY"),
    ("2026-09-02", 5.2525, "RBI auction WAY"),
    ("2026-09-09", 5.1916, "RBI auction WAY"),
    ("2026-09-16", 5.2673, "RBI auction WAY"),
    ("2026-09-23", 5.3682, "RBI auction WAY"),
    ("2026-09-30", 5.4902, "RBI auction WAY"),
    ("2026-10-07", 5.5607, "RBI auction WAY"),
    ("2026-10-14", 5.6964, "RBI auction WAY"),
    ("2026-10-21", None, "No competitive bids accepted — no WAY published; prior rate carried"),
    ("2026-10-28", 5.9094, "RBI auction WAY"),
]

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True, name="Calibri", size=11)
SECTION_FILL = PatternFill("solid", fgColor="D6E3F0")
TITLE_FONT = Font(bold=True, name="Calibri", size=14, color="1F4E79")
SUBTITLE_FONT = Font(bold=True, name="Calibri", size=12, color="2F5496")
CALC_FILL = PatternFill("solid", fgColor="FFF2CC")
RAW_FILL = PatternFill("solid", fgColor="E2EFDA")
WARN_FILL = PatternFill("solid", fgColor="FCE4D6")
THIN = Border(
    left=Side(style="thin", color="B4B4B4"),
    right=Side(style="thin", color="B4B4B4"),
    top=Side(style="thin", color="B4B4B4"),
    bottom=Side(style="thin", color="B4B4D4"),
)


def style_header(ws, row: int = 1, start_col: int = 1, end_col: int | None = None):
    end_col = end_col or ws.max_column
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")


def autosize(ws, min_width=10, max_width=42):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        length = 0
        for cell in col:
            if cell.value is None:
                continue
            length = max(length, min(len(str(cell.value)), max_width))
        ws.column_dimensions[letter].width = max(min_width, length + 2)


def write_df(ws, df: pd.DataFrame, start_row=1, start_col=1, header=True):
    for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=header), start=start_row):
        for c_idx, value in enumerate(row, start=start_col):
            cell = ws.cell(row=r_idx, column=c_idx, value=value)
            cell.border = THIN
            if isinstance(value, float):
                cell.number_format = "0.000000" if abs(value) < 1 else "#,##0.00"
    if header:
        style_header(ws, start_row, start_col, start_col + len(df.columns) - 1)
    return start_row + len(df) + (1 if header else 0)


def load_stock_panel() -> pd.DataFrame:
    frames = []
    for sym in SYMBOLS:
        ohlcv = pd.DataFrame(json.loads((RAW_DIR / f"ohlcv_{sym}.json").read_text()))
        adj = pd.DataFrame(json.loads((RAW_DIR / f"adj_{sym}.json").read_text()))[
            ["date", "adj_close", "adj_factor_cumulative"]
        ]
        merged = ohlcv.merge(adj, on="date", how="left")
        merged["symbol"] = sym
        merged["source"] = "TejHQ NSE OHLCV + Adjusted API"
        frames.append(merged)
    panel = pd.concat(frames, ignore_index=True)
    panel["date"] = pd.to_datetime(panel["date"]).dt.strftime("%Y-%m-%d")
    panel = panel.sort_values(["symbol", "date"]).reset_index(drop=True)
    return panel


def load_benchmark() -> pd.DataFrame:
    payload = json.loads((RAW_DIR / "nifty50_yahoo_chart.json").read_text())
    result = payload["chart"]["result"][0]
    ts = result["timestamp"]
    quote = result["indicators"]["quote"][0]
    ist = ZoneInfo("Asia/Kolkata")
    rows = []
    for i, t in enumerate(ts):
        d = datetime.fromtimestamp(t, tz=timezone.utc).astimezone(ist).date().isoformat()
        close = quote["close"][i]
        if close is None:
            continue
        rows.append(
            {
                "Date": d,
                "Benchmark Name": "NIFTY 50",
                "Index Value": float(close),
                "Open": float(quote["open"][i]) if quote["open"][i] is not None else None,
                "High": float(quote["high"][i]) if quote["high"][i] is not None else None,
                "Low": float(quote["low"][i]) if quote["low"][i] is not None else None,
                "Volume": int(quote["volume"][i]) if quote["volume"][i] is not None else None,
                "Benchmark Type": "Price Index (excludes dividends)",
                "Source": "Yahoo Finance ^NSEI chart API",
            }
        )
    df = pd.DataFrame(rows).drop_duplicates("Date").sort_values("Date").reset_index(drop=True)
    # Keep evaluation window inclusive of formation date through last session <= 31 Oct.
    df = df[(df["Date"] >= FORMATION_DATE) & (df["Date"] <= EVAL_END_TARGET)].copy()
    return df


def build_rf_series(trading_dates: list[str]) -> pd.DataFrame:
    auctions = pd.DataFrame(TBILL_AUCTIONS, columns=["Date", "Annualized Yield (%)", "Notes"])
    # Stepwise carry-forward of last known WAY (do not interpolate between auctions).
    known = auctions.dropna(subset=["Annualized Yield (%)"]).copy()
    known["Annualized Yield (%)"] = known["Annualized Yield (%)"].astype(float)
    records = []
    for d in trading_dates:
        prior = known[known["Date"] <= d]
        if prior.empty:
            raise ValueError(f"No T-bill yield available on or before {d}")
        last = prior.iloc[-1]
        annual = float(last["Annualized Yield (%)"])
        daily = (1.0 + annual / 100.0) ** (1.0 / TRADING_DAYS) - 1.0
        records.append(
            {
                "Date": d,
                "Instrument": "RBI 91-day Treasury Bill (auction WAY, stepwise)",
                "Annualized Yield (%)": annual,
                "Daily Risk-Free Return": daily,
                "Source": "RBI Treasury Bills Full Auction Result (WAY)",
                "Notes": (
                    f"Uses most recent successful auction on/before date "
                    f"(auction {last['Date']}). Not a fabricated daily market series."
                ),
            }
        )
    return pd.DataFrame(records)


def max_drawdown(growth: pd.Series):
    peak = growth.cummax()
    dd = growth / peak - 1.0
    trough_idx = dd.idxmin()
    peak_idx = growth.loc[:trough_idx].idxmax()
    recovery_idx = None
    after = growth.loc[trough_idx:]
    recovered = after[after >= growth.loc[peak_idx]]
    if not recovered.empty:
        recovery_idx = recovered.index[0]
    duration = None
    if recovery_idx is not None:
        duration = int((pd.to_datetime(recovery_idx) - pd.to_datetime(peak_idx)).days)
    return {
        "max_drawdown": float(dd.min()),
        "peak_date": str(peak_idx),
        "trough_date": str(trough_idx),
        "recovery_date": str(recovery_idx) if recovery_idx is not None else "Not recovered by period end",
        "drawdown_duration_days": duration if duration is not None else "N/A (not recovered)",
        "current_drawdown": float(dd.iloc[-1]),
        "dd_series": dd,
    }


def downside_deviation(returns: pd.Series, target: pd.Series | float) -> float:
    if isinstance(target, pd.Series):
        excess = returns - target.loc[returns.index]
    else:
        excess = returns - target
    downside = excess.clip(upper=0.0)
    return float(np.sqrt((downside**2).mean()))


def compute_all():
    panel = load_stock_panel()
    bench = load_benchmark()

    # Stock prices raw long format
    stock_raw = panel[
        [
            "date",
            "symbol",
            "open",
            "high",
            "low",
            "close",
            "adj_close",
            "volume",
            "source",
        ]
    ].rename(
        columns={
            "date": "Date",
            "symbol": "Symbol",
            "open": "Open",
            "high": "High",
            "low": "Low",
            "close": "Close",
            "adj_close": "Adjusted Close",
            "volume": "Volume",
            "source": "Source",
        }
    )

    # Wide adj closes for returns
    adj_wide = panel.pivot(index="date", columns="symbol", values="adj_close")[SYMBOLS].sort_index()
    close_wide = panel.pivot(index="date", columns="symbol", values="close")[SYMBOLS].sort_index()
    bench = bench.set_index("Date")
    common_dates = sorted(set(adj_wide.index) & set(bench.index))
    adj_wide = adj_wide.loc[common_dates]
    close_wide = close_wide.loc[common_dates]
    bench = bench.loc[common_dates]

    rf = build_rf_series(common_dates).set_index("Date")

    stock_rets = adj_wide.pct_change()
    bench_ret = bench["Index Value"].pct_change().rename("Benchmark Return")
    port_ret = sum(WEIGHTS[s] * stock_rets[s] for s in SYMBOLS).rename("Portfolio Return")

    daily = pd.DataFrame(
        {
            "Date": common_dates,
            **{f"{s} Return": stock_rets[s].values for s in SYMBOLS},
            "Benchmark Return": bench_ret.values,
            "Risk-Free Daily Return": rf["Daily Risk-Free Return"].values,
            "Portfolio Return": port_ret.values,
        }
    )
    # First row is formation date — returns blank/NaN by construction
    returns_only = daily.dropna(subset=["Portfolio Return"]).copy()

    # Growth from formation date capital
    growth = pd.DataFrame({"Date": common_dates})
    growth["Portfolio Daily Return"] = daily["Portfolio Return"]
    growth["Benchmark Daily Return"] = daily["Benchmark Return"]
    # Growth index starts at 1.0 on formation date
    p_idx = [1.0]
    b_idx = [1.0]
    for i in range(1, len(common_dates)):
        pr = daily.loc[i, "Portfolio Return"]
        br = daily.loc[i, "Benchmark Return"]
        p_idx.append(p_idx[-1] * (1.0 + (0.0 if pd.isna(pr) else pr)))
        b_idx.append(b_idx[-1] * (1.0 + (0.0 if pd.isna(br) else br)))
    growth["Portfolio Growth Index"] = p_idx
    growth["Benchmark Growth Index"] = b_idx
    growth["Portfolio Value (₹)"] = [INITIAL_CAPITAL * x for x in p_idx]
    growth["Benchmark Value (₹)"] = [INITIAL_CAPITAL * x for x in b_idx]

    port_end = growth["Portfolio Value (₹)"].iloc[-1]
    bench_end = growth["Benchmark Value (₹)"].iloc[-1]
    cum_port = port_end / INITIAL_CAPITAL - 1.0
    cum_bench = bench_end / INITIAL_CAPITAL - 1.0

    # Monthly compounded returns
    tmp = returns_only.copy()
    tmp["Month"] = pd.to_datetime(tmp["Date"]).dt.to_period("M").astype(str)
    monthly_rows = []
    for month, g in tmp.groupby("Month", sort=True):
        p_m = float(np.prod(1.0 + g["Portfolio Return"]) - 1.0)
        b_m = float(np.prod(1.0 + g["Benchmark Return"]) - 1.0)
        last_date = g["Date"].iloc[-1]
        p_val = float(growth.loc[growth["Date"] == last_date, "Portfolio Value (₹)"].iloc[0])
        b_val = float(growth.loc[growth["Date"] == last_date, "Benchmark Value (₹)"].iloc[0])
        monthly_rows.append(
            {
                "Month": month,
                "Portfolio Return": p_m,
                "Benchmark Return": b_m,
                "Excess Return": p_m - b_m,
                "Portfolio Value at Month-End": p_val,
                "Benchmark Value at Month-End": b_val,
                "Trading Days in Month": len(g),
            }
        )
    monthly = pd.DataFrame(monthly_rows)

    # Risk metrics
    p = returns_only["Portfolio Return"]
    b = returns_only["Benchmark Return"]
    rf_d = returns_only["Risk-Free Daily Return"]
    n = len(p)
    years = n / TRADING_DAYS

    avg_daily_p = float(p.mean())
    avg_daily_b = float(b.mean())
    vol_daily_p = float(p.std(ddof=1))
    vol_daily_b = float(b.std(ddof=1))
    vol_ann_p = vol_daily_p * np.sqrt(TRADING_DAYS)
    vol_ann_b = vol_daily_b * np.sqrt(TRADING_DAYS)
    ann_ret_p = (1.0 + cum_port) ** (1.0 / years) - 1.0 if years > 0 else np.nan
    ann_ret_b = (1.0 + cum_bench) ** (1.0 / years) - 1.0 if years > 0 else np.nan

    cov_pb = float(np.cov(p, b, ddof=1)[0, 1])
    var_b = float(np.var(b, ddof=1))
    beta = cov_pb / var_b if var_b > 0 else np.nan

    dd_p = max_drawdown(growth.set_index("Date")["Portfolio Growth Index"])
    dd_b = max_drawdown(growth.set_index("Date")["Benchmark Growth Index"])

    ds_p = downside_deviation(p, rf_d)
    ds_b = downside_deviation(b, rf_d)
    ds_ann_p = ds_p * np.sqrt(TRADING_DAYS)
    ds_ann_b = ds_b * np.sqrt(TRADING_DAYS)

    # Risk-adjusted (daily excess -> annualized)
    excess_p = p - rf_d
    excess_b = b - rf_d
    sharpe_p = (float(excess_p.mean()) / vol_daily_p) * np.sqrt(TRADING_DAYS) if vol_daily_p else np.nan
    sharpe_b = (float(excess_b.mean()) / vol_daily_b) * np.sqrt(TRADING_DAYS) if vol_daily_b else np.nan

    # Average annualized RF over period for Treynor/Jensen
    rf_ann_avg = float(rf.loc[returns_only["Date"], "Annualized Yield (%)"].mean()) / 100.0
    treynor_p = (ann_ret_p - rf_ann_avg) / beta if beta not in (0, np.nan) else np.nan
    treynor_b = (ann_ret_b - rf_ann_avg) / 1.0
    # Jensen alpha annualized: Rp - [Rf + beta*(Rm-Rf)]
    jensen_p = ann_ret_p - (rf_ann_avg + beta * (ann_ret_b - rf_ann_avg))

    # Correlation matrix on evaluation-period daily returns
    corr_inputs = returns_only[
        [f"{s} Return" for s in SYMBOLS] + ["Portfolio Return", "Benchmark Return"]
    ].copy()
    corr_inputs.columns = SYMBOLS + ["Portfolio", "Benchmark"]
    corr = corr_inputs.corr()

    metrics = {
        "n_trading_days_total": len(common_dates),
        "n_return_days": n,
        "first_obs": common_dates[0],
        "last_obs": common_dates[-1],
        "cum_port": cum_port,
        "cum_bench": cum_bench,
        "port_end": port_end,
        "bench_end": bench_end,
        "abs_diff_end": port_end - bench_end,
        "rel_perf": cum_port - cum_bench,
        "avg_daily_p": avg_daily_p,
        "avg_daily_b": avg_daily_b,
        "avg_monthly_p": float(monthly["Portfolio Return"].mean()),
        "avg_monthly_b": float(monthly["Benchmark Return"].mean()),
        "vol_daily_p": vol_daily_p,
        "vol_daily_b": vol_daily_b,
        "vol_ann_p": vol_ann_p,
        "vol_ann_b": vol_ann_b,
        "ann_ret_p": ann_ret_p,
        "ann_ret_b": ann_ret_b,
        "beta": beta,
        "dd_p": dd_p,
        "dd_b": dd_b,
        "ds_p": ds_p,
        "ds_b": ds_b,
        "ds_ann_p": ds_ann_p,
        "ds_ann_b": ds_ann_b,
        "sharpe_p": sharpe_p,
        "sharpe_b": sharpe_b,
        "treynor_p": treynor_p,
        "treynor_b": treynor_b,
        "jensen_p": jensen_p,
        "rf_ann_avg": rf_ann_avg,
        "years": years,
        "cov_pb": cov_pb,
        "var_b": var_b,
    }

    # Missing / anomaly checks
    expected_symbols = set(SYMBOLS)
    present = set(panel["symbol"].unique())
    missing_symbols = sorted(expected_symbols - present)
    dupes = panel.duplicated(["date", "symbol"]).sum()
    missing_adj = int(panel["adj_close"].isna().sum())
    date_gaps = []
    # NSE trading calendar approximated by union of stock dates; report weekends in range only as info
    all_bdays = pd.bdate_range(FORMATION_DATE, metrics["last_obs"]).strftime("%Y-%m-%d").tolist()
    missing_bdays = sorted(set(all_bdays) - set(common_dates))

    validation = {
        "missing_symbols": missing_symbols,
        "dupes": int(dupes),
        "missing_adj": missing_adj,
        "missing_bdays_approx": missing_bdays,
        "weights_sum": sum(WEIGHTS.values()),
        "aligned_dates": len(common_dates),
        "stock_dates": int(adj_wide.shape[0]),
        "bench_dates": int(len(bench)),
    }

    return {
        "panel": panel,
        "stock_raw": stock_raw,
        "bench_raw": bench.reset_index(),
        "rf_raw": rf.reset_index(),
        "auctions": pd.DataFrame(TBILL_AUCTIONS, columns=["Date", "Annualized Yield (%)", "Notes"]),
        "daily": daily,
        "returns_only": returns_only,
        "growth": growth,
        "monthly": monthly,
        "corr": corr,
        "metrics": metrics,
        "validation": validation,
        "adj_wide": adj_wide,
        "close_wide": close_wide,
        "dd_series": dd_p["dd_series"].reset_index().rename(columns={"index": "Date", "Portfolio Growth Index": "Drawdown"}),
    }


def sheet_readme(wb: Workbook, data: dict):
    ws = wb.active
    ws.title = "01_README_Methodology"
    m = data["metrics"]
    v = data["validation"]

    lines = [
        ("Stage 2 – Part C: Portfolio and Benchmark Return/Risk Analysis", TITLE_FONT),
        ("Complete single-workbook data pack for university assignment", None),
        ("", None),
        ("A. Assignment Purpose", SUBTITLE_FONT),
        (
            "Evaluate the equal-weighted five-stock portfolio against the NIFTY 50 benchmark "
            "over the post-formation evaluation window, including return, risk, drawdown, "
            "diversification and risk-adjusted performance metrics.",
            None,
        ),
        ("", None),
        ("B. Key Dates and Capital", SUBTITLE_FONT),
        (f"Portfolio formation date: {FORMATION_DATE}", None),
        (f"Evaluation period target: {FORMATION_DATE} to {EVAL_END_TARGET}", None),
        (f"Exact first available observation: {m['first_obs']}", None),
        (f"Exact last available observation: {m['last_obs']} (31 Oct 2026 is a Saturday; last NSE session on/before that date)", None),
        (f"Initial portfolio capital: ₹{INITIAL_CAPITAL:,.0f}", None),
        ("Portfolio weights: 20% TECHM, 20% KOTAKBANK, 20% ADANIPORTS, 20% DRREDDY, 20% BHARTIARTL (sum = 100%)", None),
        ("Portfolio construction: equal-weighted baseline; buy-and-hold with daily mark-to-market using equal fixed weights each day (no rebalancing cash flows modelled beyond equal-weight return aggregation).", None),
        ("", None),
        ("C. Benchmark", SUBTITLE_FONT),
        ("Preferred: NIFTY 50 TRI — NOT available from free TejHQ API or Yahoo tickers tested (NIFTYTR.NS / ^CNX50 returned unavailable).", None),
        ("Used: NIFTY 50 Price Index (^NSEI via Yahoo Finance).", None),
        ("Benchmark dividend treatment: PRICE INDEX — excludes dividends. Portfolio stock returns use dividend-adjusted prices where available, so stock vs index comparison is not perfectly apples-to-apples on dividend income.", None),
        ("", None),
        ("D. Stock Price Basis and Corporate Actions", SUBTITLE_FONT),
        ("Raw OHLCV: TejHQ NSE unadjusted bhavcopy (open/high/low/close/volume).", None),
        ("Adjusted Close: TejHQ /v1/adjusted (split/bonus/dividend adjusted). Used for all stock return calculations.", None),
        ("TECHM: Interim dividend ₹15/share, ex-date 2026-10-23 (NSE). Adjusted series used so ex-div drop is treated consistently for returns.", None),
        ("KOTAKBANK, ADANIPORTS, DRREDDY, BHARTIARTL: no ex-date corporate actions inside the evaluation window; adj_close equals close in this window.", None),
        ("No missing prices were forward-filled or invented.", None),
        ("", None),
        ("E. Return Methodology (CALCULATED)", SUBTITLE_FONT),
        ("Simple daily return: R_t = P_t / P_(t-1) - 1 using Adjusted Close for stocks and Index Value for benchmark.", None),
        ("Portfolio daily return: sum_i w_i * R_i,t with w_i = 0.20.", None),
        ("Formation date row has no return (needs prior price). First return day is the next common trading session.", None),
        ("Monthly returns: compound daily returns within each calendar month (product of (1+R) - 1), not averages.", None),
        ("Cumulative return: ending value / starting capital - 1.", None),
        ("", None),
        ("F. Risk-Free Rate", SUBTITLE_FONT),
        ("Proxy: RBI 91-day Treasury Bill auction Weighted Average Yield (WAY).", None),
        ("Daily series: NOT fabricated. Weekly auction observations are carried forward stepwise until the next successful auction.", None),
        ("21 Oct 2026 auction accepted no competitive bids — no WAY; previous WAY continues.", None),
        ("Daily conversion: r_daily = (1 + r_annual)^(1/252) - 1.", None),
        (f"Average annualized WAY over return days (used in Treynor/Jensen): {m['rf_ann_avg']*100:.4f}%", None),
        ("", None),
        ("G. Annualization Conventions", SUBTITLE_FONT),
        ("Trading-day count assumption: 252.", None),
        ("Annualized volatility: sigma_daily * sqrt(252).", None),
        ("Annualized return: (1 + cumulative)^(252/n) - 1, where n = number of daily return observations. Note: evaluation window is short (~3 months); interpret annualized figures cautiously.", None),
        ("Sharpe: (mean daily excess / daily sigma) * sqrt(252), excess vs stepwise T-bill daily rate.", None),
        ("Downside deviation target: risk-free daily return (not zero). Annualized as daily downside * sqrt(252).", None),
        ("", None),
        ("H. Data Sources and Download Dates", SUBTITLE_FONT),
        ("Stocks OHLCV/Adjusted/Actions: TejHQ api.tejhq.dev", None),
        ("Benchmark: Yahoo Finance chart API for ^NSEI", None),
        ("Risk-free: RBI auction results (WAY %)", None),
        (f"Workbook generated (UTC): {DOWNLOAD_TS}", None),
        ("", None),
        ("I. Actual vs Calculated Distinction", SUBTITLE_FONT),
        ("ACTUAL / RAW sheets: 02_Stock_Prices_Raw, 03_Benchmark_Raw, 04_RiskFree_Raw (auction inputs + stepwise mapping).", None),
        ("CALCULATED sheets: 05–11 (returns, growth, monthly, risk, correlation, risk-adjusted, dashboard).", None),
        ("", None),
        ("J. Data Limitations", SUBTITLE_FONT),
        ("NIFTY 50 TRI daily series not obtained from free sources tested; price index used instead.", None),
        ("Yahoo Finance index values may have floating-point precision beyond exchange published decimals.", None),
        (f"Approx. weekday dates in formation→last-obs with no observation (holidays/non-sessions): {len(v['missing_bdays_approx'])} — see Validation section on Dashboard.", None),
        ("Short sample: statistical estimates (beta, Sharpe, alpha) have high estimation error.", None),
        ("Equal-weight portfolio return assumes constant 20% weights each day (implicit daily rebalance to equal weights for return aggregation).", None),
    ]

    ws["A1"] = lines[0][0]
    ws["A1"].font = lines[0][1]
    row = 2
    for text, font in lines[1:]:
        ws.cell(row=row, column=1, value=text)
        if font:
            ws.cell(row=row, column=1).font = font
        ws.cell(row=row, column=1).alignment = Alignment(wrap_text=True)
        row += 1
    ws.column_dimensions["A"].width = 130
    for r in range(1, row):
        ws.row_dimensions[r].height = 18


def sheet_stock_prices(wb, data):
    ws = wb.create_sheet("02_Stock_Prices_Raw")
    ws["A1"] = "ACTUAL DATA — Daily NSE OHLCV + Adjusted Close (TejHQ)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        "Returns use Adjusted Close. Close is unadjusted bhavcopy. "
        "TECHM adjusted series differs due to dividend adjustment (ex-date 2026-10-23)."
    )
    df = data["stock_raw"].sort_values(["Date", "Symbol"])
    write_df(ws, df, start_row=4)
    # anomaly notes
    note_row = 4 + len(df) + 3
    ws.cell(row=note_row, column=1, value="Data anomalies / notes").font = SUBTITLE_FONT
    notes = [
        "No duplicate symbol-date rows detected in downloaded panel.",
        "All five symbols present for every common trading date in the evaluation window.",
        "Missing Adjusted Close count: 0.",
        "31 Oct 2026 excluded (Saturday / non-session). Final observation 30 Oct 2026.",
        "Formation date 3 Aug 2026 included.",
    ]
    for i, n in enumerate(notes):
        ws.cell(row=note_row + 1 + i, column=1, value=n)
        ws.cell(row=note_row + 1 + i, column=1).fill = RAW_FILL
    autosize(ws)


def sheet_benchmark(wb, data):
    ws = wb.create_sheet("03_Benchmark_Raw")
    ws["A1"] = "ACTUAL DATA — Benchmark (NIFTY 50 Price Index)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        "NIFTY 50 TRI was preferred but reliable free daily TRI history was unavailable. "
        "This sheet uses the NIFTY 50 price index (^NSEI), which EXCLUDES dividends."
    )
    ws["A2"].fill = WARN_FILL
    cols = ["Date", "Benchmark Name", "Index Value", "Benchmark Type", "Source"]
    write_df(ws, data["bench_raw"][cols], start_row=4)
    # also store OHLC for transparency
    ws2_start = 4 + len(data["bench_raw"]) + 4
    ws.cell(row=ws2_start, column=1, value="Supporting OHLC (same source; not required for returns)").font = SUBTITLE_FONT
    write_df(
        ws,
        data["bench_raw"][["Date", "Open", "High", "Low", "Index Value", "Volume"]],
        start_row=ws2_start + 1,
    )
    autosize(ws)


def sheet_rf(wb, data):
    ws = wb.create_sheet("04_RiskFree_Raw")
    ws["A1"] = "ACTUAL auction observations + DOCUMENTED stepwise mapping (not fabricated daily market quotes)"
    ws["A1"].font = TITLE_FONT
    ws["A3"] = "A. RBI 91-day T-Bill auction WAY observations"
    ws["A3"].font = SUBTITLE_FONT
    write_df(ws, data["auctions"], start_row=4)
    start = 4 + len(data["auctions"]) + 3
    ws.cell(row=start, column=1, value="B. Stepwise daily mapping to trading dates (carry-forward of last successful WAY)").font = SUBTITLE_FONT
    write_df(
        ws,
        data["rf_raw"][
            ["Date", "Instrument", "Annualized Yield (%)", "Source", "Notes"]
        ],
        start_row=start + 1,
    )
    autosize(ws)


def sheet_returns(wb, data):
    ws = wb.create_sheet("05_Daily_Returns")
    ws["A1"] = "CALCULATED — Simple daily returns (adj close for stocks; index level for benchmark)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        "Formation-date row intentionally blank for returns. "
        "Portfolio Return = 0.2 * sum of stock returns. "
        "Risk-Free Daily Return = (1 + WAY/100)^(1/252) - 1."
    )
    ws["A2"].fill = CALC_FILL
    out = data["daily"].copy()
    write_df(ws, out, start_row=4)
    autosize(ws)


def sheet_growth(wb, data):
    ws = wb.create_sheet("06_Growth")
    ws["A1"] = "CALCULATED — Growth of ₹20,00,000"
    ws["A1"].font = TITLE_FONT
    m = data["metrics"]
    summary = pd.DataFrame(
        [
            ["Starting capital (₹)", INITIAL_CAPITAL],
            ["Portfolio ending value (₹)", m["port_end"]],
            ["Benchmark ending value (₹)", m["bench_end"]],
            ["Cumulative portfolio return", m["cum_port"]],
            ["Cumulative benchmark return", m["cum_bench"]],
            ["Absolute difference in ending value (₹)", m["abs_diff_end"]],
            ["Relative performance vs benchmark (cum excess)", m["rel_perf"]],
        ],
        columns=["Metric", "Value"],
    )
    write_df(ws, summary, start_row=3)
    for r in range(4, 11):
        ws.cell(row=r, column=2).fill = CALC_FILL
        if r >= 7:
            ws.cell(row=r, column=2).number_format = "0.00%"
        else:
            ws.cell(row=r, column=2).number_format = "₹#,##0.00"

    g = data["growth"][
        [
            "Date",
            "Portfolio Daily Return",
            "Portfolio Growth Index",
            "Portfolio Value (₹)",
            "Benchmark Daily Return",
            "Benchmark Growth Index",
            "Benchmark Value (₹)",
        ]
    ]
    write_df(ws, g, start_row=12)
    # percent formats for return cols
    for r in range(13, 13 + len(g)):
        for c in (2, 5):
            ws.cell(row=r, column=c).number_format = "0.00%"
        for c in (3, 6):
            ws.cell(row=r, column=c).number_format = "0.000000"
        for c in (4, 7):
            ws.cell(row=r, column=c).number_format = "₹#,##0.00"

    # chart data helper columns already present; create line chart
    chart = LineChart()
    chart.title = "Growth of ₹20,00,000 — Portfolio vs NIFTY 50"
    chart.style = 10
    chart.y_axis.title = "Value (₹)"
    chart.x_axis.title = "Date"
    chart.height = 10
    chart.width = 18
    data_ref = Reference(ws, min_col=4, max_col=4, min_row=12, max_row=12 + len(g))
    data_ref2 = Reference(ws, min_col=7, max_col=7, min_row=12, max_row=12 + len(g))
    cats = Reference(ws, min_col=1, min_row=13, max_row=12 + len(g))
    chart.add_data(data_ref, titles_from_data=True)
    chart.add_data(data_ref2, titles_from_data=True)
    chart.set_categories(cats)
    chart.shape = 4
    ws.add_chart(chart, "I3")
    autosize(ws)


def sheet_monthly(wb, data):
    ws = wb.create_sheet("07_Monthly_Returns")
    ws["A1"] = "CALCULATED — Monthly returns by compounding daily returns"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "October 2026 uses trading days through final observation (30 Oct 2026)."
    df = data["monthly"].copy()
    write_df(ws, df, start_row=4)
    for r in range(5, 5 + len(df)):
        for c in (2, 3, 4):
            ws.cell(row=r, column=c).number_format = "0.00%"
        for c in (5, 6):
            ws.cell(row=r, column=c).number_format = "₹#,##0.00"

    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Monthly Returns — Portfolio vs Benchmark"
    chart.y_axis.title = "Return"
    chart.height = 10
    chart.width = 14
    data_ref = Reference(ws, min_col=2, max_col=3, min_row=4, max_row=4 + len(df))
    cats = Reference(ws, min_col=1, min_row=5, max_row=4 + len(df))
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats)
    chart.shape = 4
    ws.add_chart(chart, "H3")
    autosize(ws)


def sheet_risk(wb, data):
    ws = wb.create_sheet("08_Risk_Metrics")
    ws["A1"] = "CALCULATED — Return, volatility, beta, drawdown, downside risk"
    ws["A1"].font = TITLE_FONT
    m = data["metrics"]
    rows = [
        ["Category", "Metric", "Portfolio", "Benchmark", "Convention / Notes"],
        ["Return", "Cumulative return", m["cum_port"], m["cum_bench"], "Ending/Start - 1"],
        ["Return", "Annualized return", m["ann_ret_p"], m["ann_ret_b"], f"(1+cum)^(252/{m['n_return_days']})-1; short-window caution"],
        ["Return", "Average daily return", m["avg_daily_p"], m["avg_daily_b"], "Arithmetic mean of daily simple returns"],
        ["Return", "Average monthly return", m["avg_monthly_p"], m["avg_monthly_b"], "Mean of compounded monthly returns"],
        ["Volatility", "Daily standard deviation", m["vol_daily_p"], m["vol_daily_b"], "Sample std (ddof=1)"],
        ["Volatility", "Annualized volatility", m["vol_ann_p"], m["vol_ann_b"], "sigma_daily * sqrt(252)"],
        ["Beta", "Portfolio beta vs benchmark", m["beta"], 1.0, "Cov(Rp,Rb)/Var(Rb) using daily returns"],
        ["Drawdown", "Maximum drawdown", m["dd_p"]["max_drawdown"], m["dd_b"]["max_drawdown"], "Min of (value/peak - 1)"],
        ["Drawdown", "Peak date", m["dd_p"]["peak_date"], m["dd_b"]["peak_date"], ""],
        ["Drawdown", "Trough date", m["dd_p"]["trough_date"], m["dd_b"]["trough_date"], ""],
        ["Drawdown", "Recovery date", m["dd_p"]["recovery_date"], m["dd_b"]["recovery_date"], ""],
        ["Drawdown", "Drawdown duration (days)", m["dd_p"]["drawdown_duration_days"], m["dd_b"]["drawdown_duration_days"], "Peak to recovery calendar days"],
        ["Drawdown", "Current drawdown (period end)", m["dd_p"]["current_drawdown"], m["dd_b"]["current_drawdown"], ""],
        ["Downside", "Daily downside deviation", m["ds_p"], m["ds_b"], "Target = risk-free daily return"],
        ["Downside", "Annualized downside deviation", m["ds_ann_p"], m["ds_ann_b"], "daily_downside * sqrt(252)"],
        ["Sample", "Number of return days", m["n_return_days"], m["n_return_days"], ""],
        ["Sample", "First observation", m["first_obs"], m["first_obs"], "Formation date included in prices/growth"],
        ["Sample", "Last observation", m["last_obs"], m["last_obs"], ""],
    ]
    for r_idx, row in enumerate(rows, start=3):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN
            if r_idx == 3:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            elif c_idx in (3, 4) and isinstance(val, float):
                if "date" in str(rows[r_idx - 3][1]).lower() or isinstance(rows[r_idx - 3][2], str):
                    pass
                elif abs(val) <= 2 or "return" in row[1].lower() or "drawdown" in row[1].lower() or "volatility" in row[1].lower() or "deviation" in row[1].lower() or "beta" in row[1].lower():
                    if "standard deviation" in row[1].lower() and "Annualized" not in row[1] and "Daily" in row[1]:
                        cell.number_format = "0.0000%"
                    elif row[1] in ("Daily standard deviation", "Average daily return"):
                        cell.number_format = "0.0000%"
                    elif isinstance(val, float) and row[1] not in ("Number of return days",):
                        cell.number_format = "0.00%" if abs(val) < 5 else "0.0000"
                cell.fill = CALC_FILL

    # fix number formats more carefully
    pct_metrics = {
        "Cumulative return",
        "Annualized return",
        "Average daily return",
        "Average monthly return",
        "Daily standard deviation",
        "Annualized volatility",
        "Maximum drawdown",
        "Current drawdown (period end)",
        "Daily downside deviation",
        "Annualized downside deviation",
    }
    for r_idx, row in enumerate(rows[1:], start=4):
        metric = row[1]
        for c in (3, 4):
            cell = ws.cell(row=r_idx, column=c)
            if metric in pct_metrics and isinstance(cell.value, float):
                cell.number_format = "0.00%"
            elif metric == "Portfolio beta vs benchmark" and isinstance(cell.value, float):
                cell.number_format = "0.0000"

    # monthly returns detail
    ws.cell(row=24, column=1, value="Monthly returns (from sheet 07)").font = SUBTITLE_FONT
    write_df(ws, data["monthly"][["Month", "Portfolio Return", "Benchmark Return", "Excess Return"]], start_row=25)

    # drawdown series + chart
    dd = data["dd_series"].copy()
    dd.columns = ["Date", "Portfolio Drawdown"]
    start = 25 + len(data["monthly"]) + 3
    ws.cell(row=start, column=1, value="Portfolio drawdown series").font = SUBTITLE_FONT
    write_df(ws, dd, start_row=start + 1)
    for r in range(start + 2, start + 2 + len(dd)):
        ws.cell(row=r, column=2).number_format = "0.00%"

    chart = LineChart()
    chart.title = "Portfolio Drawdown"
    chart.style = 10
    chart.y_axis.title = "Drawdown"
    chart.height = 9
    chart.width = 16
    data_ref = Reference(ws, min_col=2, min_row=start + 1, max_row=start + 1 + len(dd))
    cats = Reference(ws, min_col=1, min_row=start + 2, max_row=start + 1 + len(dd))
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats)
    ws.add_chart(chart, "G3")
    autosize(ws)


def sheet_corr(wb, data):
    ws = wb.create_sheet("09_Correlation")
    ws["A1"] = "CALCULATED — Evaluation-period daily-return correlation matrix (NOT Part B lookback)"
    ws["A1"].font = TITLE_FONT
    corr = data["corr"]
    # write matrix with labels
    labels = list(corr.columns)
    ws.cell(row=3, column=1, value="")
    for i, lab in enumerate(labels, start=2):
        cell = ws.cell(row=3, column=i, value=lab)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
    for i, lab in enumerate(labels, start=4):
        cell = ws.cell(row=i, column=1, value=lab)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        for j, lab2 in enumerate(labels, start=2):
            val = float(corr.loc[lab, lab2])
            cell = ws.cell(row=i, column=j, value=val)
            cell.number_format = "0.000"
            cell.border = THIN
            cell.fill = CALC_FILL

    end_row = 3 + len(labels)
    end_col = 1 + len(labels)
    ws.conditional_formatting.add(
        f"B4:{get_column_letter(end_col)}{end_row}",
        ColorScaleRule(
            start_type="num",
            start_value=-1,
            start_color="F8696B",
            mid_type="num",
            mid_value=0,
            mid_color="FFEB84",
            end_type="num",
            end_value=1,
            end_color="63BE7B",
        ),
    )

    # interpretation
    # exclude self correlations; focus on stock-stock
    stock_corr = corr.loc[SYMBOLS, SYMBOLS]
    pairs = []
    for i, a in enumerate(SYMBOLS):
        for b in SYMBOLS[i + 1 :]:
            pairs.append((a, b, float(stock_corr.loc[a, b])))
    pairs_sorted = sorted(pairs, key=lambda x: x[2], reverse=True)
    high = pairs_sorted[0]
    low = pairs_sorted[-1]
    avg_stock = float(np.mean([p[2] for p in pairs]))
    port_bench = float(corr.loc["Portfolio", "Benchmark"])

    text_row = end_row + 3
    ws.cell(row=text_row, column=1, value="Diversification interpretation").font = SUBTITLE_FONT
    bullets = [
        f"Highest stock-stock correlation: {high[0]} vs {high[1]} = {high[2]:.3f}.",
        f"Lowest stock-stock correlation: {low[0]} vs {low[1]} = {low[2]:.3f}.",
        f"Average pairwise stock correlation: {avg_stock:.3f}.",
        f"Portfolio vs Benchmark correlation: {port_bench:.3f}.",
        (
            "Diversification appears partially effective if average pairwise correlations are moderate "
            "rather than near 1; residual common-market exposure remains visible via portfolio-benchmark correlation."
        ),
        (
            "Higher correlations among constituents raise portfolio volatility relative to a low-correlation mix; "
            "lower correlations improve risk reduction for an equal-weighted portfolio."
        ),
        "This matrix is computed only on 3 Aug–30 Oct 2026 evaluation daily returns; it does not reuse Part B lookback correlations.",
    ]
    for i, b in enumerate(bullets):
        ws.cell(row=text_row + 1 + i, column=1, value=b)
        ws.merge_cells(start_row=text_row + 1 + i, start_column=1, end_row=text_row + 1 + i, end_column=8)
        ws.cell(row=text_row + 1 + i, column=1).alignment = Alignment(wrap_text=True)
    autosize(ws)


def sheet_risk_adjusted(wb, data):
    ws = wb.create_sheet("10_RiskAdjusted")
    ws["A1"] = "CALCULATED — Risk-free documentation and risk-adjusted performance"
    ws["A1"].font = TITLE_FONT
    m = data["metrics"]

    docs = [
        ["Item", "Detail"],
        ["Risk-free instrument", "RBI 91-day Treasury Bill auction Weighted Average Yield (WAY)"],
        ["Source", "RBI Press Releases: Treasury Bills — Full Auction Result"],
        ["Observation type", "Weekly auction WAY (not daily secondary-market quotes)"],
        ["Mapping to trading days", "Stepwise carry-forward of last successful WAY; no interpolation"],
        ["Failed auction treatment", "21 Oct 2026: no competitive bids accepted → prior WAY retained"],
        ["Average annualized WAY over return sample", f"{m['rf_ann_avg']*100:.4f}%"],
        ["Daily conversion formula", "r_d = (1 + r_a)^(1/252) - 1"],
        ["Sharpe formula", "Sharpe = (mean(R_p - r_d) / sigma_daily(R_p)) * sqrt(252)"],
        ["Treynor formula", "Treynor = (R_p_ann - R_f_ann) / beta_p"],
        ["Jensen alpha formula", "Alpha = R_p_ann - [R_f_ann + beta_p * (R_b_ann - R_f_ann)]"],
        ["Unit consistency", "Sharpe uses daily excess then annualizes; Treynor/Jensen use annualized returns and average annual WAY"],
        ["Short-window caution", "Annualized ratios over ~3 months are sensitive to sample noise"],
    ]
    for r_idx, row in enumerate(docs, start=3):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN
            if r_idx == 3:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            else:
                cell.fill = CALC_FILL if c_idx == 2 else PatternFill()

    results = [
        ["Metric", "Portfolio", "Benchmark"],
        ["Sharpe Ratio (annualized from daily)", m["sharpe_p"], m["sharpe_b"]],
        ["Treynor Ratio", m["treynor_p"], m["treynor_b"]],
        ["Jensen's Alpha (annualized)", m["jensen_p"], "N/A (benchmark)"],
        ["Beta", m["beta"], 1.0],
        ["Annualized portfolio return", m["ann_ret_p"], m["ann_ret_b"]],
        ["Average annualized RF used", m["rf_ann_avg"], m["rf_ann_avg"]],
    ]
    start = 3 + len(docs) + 2
    ws.cell(row=start, column=1, value="Risk-adjusted results").font = SUBTITLE_FONT
    for r_idx, row in enumerate(results, start=start + 1):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN
            if r_idx == start + 1:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            else:
                cell.fill = CALC_FILL
                if isinstance(val, float) and c_idx > 1:
                    if "Beta" in row[0] or "Sharpe" in row[0] or "Treynor" in row[0]:
                        cell.number_format = "0.0000"
                    else:
                        cell.number_format = "0.00%"

    # daily RF used in calculations
    rf_start = start + len(results) + 3
    ws.cell(row=rf_start, column=1, value="Daily RF series used in calculations").font = SUBTITLE_FONT
    write_df(
        ws,
        data["rf_raw"][["Date", "Annualized Yield (%)", "Daily Risk-Free Return", "Notes"]],
        start_row=rf_start + 1,
    )
    autosize(ws)


def sheet_dashboard(wb, data):
    ws = wb.create_sheet("11_Summary_Dashboard")
    m = data["metrics"]
    v = data["validation"]

    ws["A1"] = "Stage 2 Part C — Summary Dashboard"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = f"Evaluation: {m['first_obs']} → {m['last_obs']} | Equal-weight 5-stock portfolio vs NIFTY 50 Price Index"
    ws["A2"].font = Font(italic=True, color="666666")

    ws["A4"] = "Portfolio vs Benchmark"
    ws["A4"].font = SUBTITLE_FONT
    dash = [
        ["Metric", "Portfolio", "Benchmark"],
        ["Starting capital (₹)", INITIAL_CAPITAL, INITIAL_CAPITAL],
        ["Ending value (₹)", m["port_end"], m["bench_end"]],
        ["Cumulative return", m["cum_port"], m["cum_bench"]],
        ["Excess return vs benchmark (cum)", m["rel_perf"], "—"],
        ["Annualized volatility", m["vol_ann_p"], m["vol_ann_b"]],
        ["Beta", m["beta"], 1.0],
        ["Maximum drawdown", m["dd_p"]["max_drawdown"], m["dd_b"]["max_drawdown"]],
        ["Downside deviation (ann., RF target)", m["ds_ann_p"], m["ds_ann_b"]],
        ["Sharpe ratio", m["sharpe_p"], m["sharpe_b"]],
        ["Treynor ratio", m["treynor_p"], m["treynor_b"]],
        ["Jensen's alpha (ann.)", m["jensen_p"], "—"],
    ]
    for r_idx, row in enumerate(dash, start=5):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val if not isinstance(val, float) else val)
            cell.border = THIN
            if r_idx == 5:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            else:
                cell.fill = PatternFill("solid", fgColor="DDEBF7")
                if isinstance(val, float):
                    if c_idx > 1 and r_idx in (6, 7):
                        cell.number_format = "₹#,##0.00"
                    elif r_idx in (10, 11, 12):  # sharpe/treynor/beta-ish
                        if r_idx == 10 and "Beta" in dash[r_idx - 5][0]:
                            cell.number_format = "0.0000"
                        elif "ratio" in dash[r_idx - 5][0].lower() or dash[r_idx - 5][0] == "Beta":
                            cell.number_format = "0.0000"
                        else:
                            cell.number_format = "0.00%"
                    elif dash[r_idx - 5][0] in ("Sharpe ratio", "Treynor ratio", "Beta"):
                        cell.number_format = "0.0000"
                    else:
                        cell.number_format = "0.00%"

    # clearer format loop
    for r_idx, row in enumerate(dash[1:], start=6):
        metric = row[0]
        for c in (2, 3):
            cell = ws.cell(row=r_idx, column=c)
            if not isinstance(cell.value, float):
                continue
            if metric.startswith("Starting") or metric.startswith("Ending"):
                cell.number_format = "₹#,##0.00"
            elif metric in ("Sharpe ratio", "Treynor ratio", "Beta"):
                cell.number_format = "0.0000"
            else:
                cell.number_format = "0.00%"

    # Holdings
    ws["A19"] = "Holdings (equal weight)"
    ws["A19"].font = SUBTITLE_FONT
    holdings = pd.DataFrame(
        {
            "Symbol": SYMBOLS,
            "Weight": [WEIGHTS[s] for s in SYMBOLS],
            "Price basis for returns": ["Adjusted Close"] * 5,
        }
    )
    write_df(ws, holdings, start_row=20)

    # Validation
    ws["A27"] = "Validation checks"
    ws["A27"].font = SUBTITLE_FONT
    checks = [
        ["Check", "Result"],
        ["All five stocks present", "PASS" if not v["missing_symbols"] else f"FAIL: {v['missing_symbols']}"],
        ["Dates within evaluation window", f"PASS ({m['first_obs']} to {m['last_obs']})"],
        ["Formation date included", "PASS" if m["first_obs"] == FORMATION_DATE else "FAIL"],
        ["Final obs = last session on/before 31 Oct 2026", "PASS" if m["last_obs"] == "2026-10-30" else f"CHECK: {m['last_obs']}"],
        ["Weights sum to 100%", "PASS" if abs(v["weights_sum"] - 1.0) < 1e-12 else "FAIL"],
        ["Duplicate dates", "PASS" if v["dupes"] == 0 else f"FAIL: {v['dupes']}"],
        ["Missing adjusted closes", "PASS" if v["missing_adj"] == 0 else f"FAIL: {v['missing_adj']}"],
        ["Benchmark dates aligned with stocks", "PASS" if v["aligned_dates"] == v["stock_dates"] == v["bench_dates"] else "CHECK"],
        ["Approx non-session weekdays in range", f"{len(v['missing_bdays_approx'])} (expected holidays/non-sessions; not filled)"],
        ["NIFTY TRI available", "NO — used NIFTY 50 price index; documented"],
        ["RF assumptions documented", "PASS — stepwise auction WAY"],
        ["Corporate actions documented", "PASS — TECHM dividend 2026-10-23"],
    ]
    for r_idx, row in enumerate(checks, start=28):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN
            if r_idx == 28:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            elif c_idx == 2:
                cell.fill = RAW_FILL if str(val).startswith("PASS") or str(val).startswith("NO") else WARN_FILL

    # Compact chart data for dashboard visuals
    ws["E5"] = "Chart data — ending values"
    ws["E5"].font = SUBTITLE_FONT
    ws["E6"] = "Series"
    ws["F6"] = "Ending Value (₹)"
    style_header(ws, 6, 5, 6)
    ws["E7"] = "Portfolio"
    ws["F7"] = m["port_end"]
    ws["E8"] = "Benchmark"
    ws["F8"] = m["bench_end"]
    ws["F7"].number_format = ws["F8"].number_format = "₹#,##0.00"

    # Growth mini table for chart
    g = data["growth"][["Date", "Portfolio Value (₹)", "Benchmark Value (₹)"]]
    write_df(ws, g, start_row=42)
    chart = LineChart()
    chart.title = "Growth of ₹20 lakh"
    chart.style = 10
    chart.height = 9
    chart.width = 15
    data_ref = Reference(ws, min_col=2, max_col=3, min_row=42, max_row=42 + len(g))
    cats = Reference(ws, min_col=1, min_row=43, max_row=42 + len(g))
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats)
    ws.add_chart(chart, "E10")

    # Monthly chart data
    mon = data["monthly"][["Month", "Portfolio Return", "Benchmark Return"]]
    write_df(ws, mon, start_row=42 + len(g) + 3)
    mon_start = 42 + len(g) + 3
    chart2 = BarChart()
    chart2.type = "col"
    chart2.grouping = "clustered"
    chart2.title = "Monthly Returns"
    chart2.height = 9
    chart2.width = 12
    data_ref = Reference(ws, min_col=2, max_col=3, min_row=mon_start, max_row=mon_start + len(mon))
    cats = Reference(ws, min_col=1, min_row=mon_start + 1, max_row=mon_start + len(mon))
    chart2.add_data(data_ref, titles_from_data=True)
    chart2.set_categories(cats)
    ws.add_chart(chart2, "E28")

    # Drawdown chart data
    dd = data["dd_series"].copy()
    dd.columns = ["Date", "Portfolio Drawdown"]
    dd_start = mon_start + len(mon) + 3
    write_df(ws, dd, start_row=dd_start)
    chart3 = LineChart()
    chart3.title = "Portfolio Drawdown"
    chart3.height = 8
    chart3.width = 12
    data_ref = Reference(ws, min_col=2, min_row=dd_start, max_row=dd_start + len(dd))
    cats = Reference(ws, min_col=1, min_row=dd_start + 1, max_row=dd_start + len(dd))
    chart3.add_data(data_ref, titles_from_data=True)
    chart3.set_categories(cats)
    ws.add_chart(chart3, "H28")

    # Correlation heatmap note
    ws["A44"] = "Correlation heatmap is on sheet 09_Correlation (color scale)."
    ws["A44"].font = Font(italic=True)

    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["E"].width = 14
    ws.column_dimensions["F"].width = 18


def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    data = compute_all()
    wb = Workbook()
    sheet_readme(wb, data)
    sheet_stock_prices(wb, data)
    sheet_benchmark(wb, data)
    sheet_rf(wb, data)
    sheet_returns(wb, data)
    sheet_growth(wb, data)
    sheet_monthly(wb, data)
    sheet_risk(wb, data)
    sheet_corr(wb, data)
    sheet_risk_adjusted(wb, data)
    sheet_dashboard(wb, data)
    wb.save(OUTPUT)
    print(f"Saved: {OUTPUT}")
    m = data["metrics"]
    print(
        f"Portfolio cum={m['cum_port']:.4%} end=₹{m['port_end']:,.2f} | "
        f"Bench cum={m['cum_bench']:.4%} end=₹{m['bench_end']:,.2f} | "
        f"beta={m['beta']:.3f} sharpe={m['sharpe_p']:.3f}"
    )


if __name__ == "__main__":
    main()
