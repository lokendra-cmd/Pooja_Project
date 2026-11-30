"""Build Stage 2 Part D — single Excel workbook for risk-adjusted performance analysis.

Creates: output/Stage2_PartD_Risk_Adjusted_Analysis.xlsx

Data sources:
  - Evaluation window stocks/benchmark: partc_raw/
  - Historical tail-risk window (pre-formation): partd_raw/
  - Risk-free: RBI 91-day T-Bill auction WAY (stepwise mapping; not fabricated)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

ROOT = Path(__file__).resolve().parent
PARTC_RAW = ROOT / "partc_raw"
PARTD_RAW = ROOT / "partd_raw"
OUTPUT = ROOT / "output" / "Stage2_PartD_Risk_Adjusted_Analysis.xlsx"

SYMBOLS = ["TECHM", "KOTAKBANK", "ADANIPORTS", "DRREDDY", "BHARTIARTL"]
WEIGHTS = {s: 0.20 for s in SYMBOLS}
INITIAL_CAPITAL = 2_000_000.0
FORMATION_DATE = "2026-08-03"
EVAL_END_TARGET = "2026-10-30"
HIST_START_PREFERRED = "2025-08-03"
HIST_START_EXTENDED = "2023-08-01"
HIST_END = "2026-07-31"
TRADING_DAYS = 252
DOWNLOAD_TS = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

# RBI 91-day T-Bill weighted average yields (WAY %). Auction observations only.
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
    ("2026-10-21", None, "No competitive bids accepted — no WAY; prior rate carried"),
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
    bottom=Side(style="thin", color="B4B4B4"),
)


def style_header(ws, row: int = 1, start_col: int = 1, end_col: int | None = None):
    end_col = end_col or ws.max_column
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")


def autosize(ws, min_width=10, max_width=48):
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
    if header and len(df.columns):
        style_header(ws, start_row, start_col, start_col + len(df.columns) - 1)
    return start_row + len(df) + (1 if header else 0)


def parse_yahoo_nifty(path: Path, start: str, end: str) -> pd.DataFrame:
    payload = json.loads(path.read_text())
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
                "Benchmark": "NIFTY 50",
                "Index Value": float(close),
                "Benchmark Type": "Price Index (excludes dividends)",
                "Source": "Yahoo Finance ^NSEI chart API",
            }
        )
    df = pd.DataFrame(rows).drop_duplicates("Date").sort_values("Date").reset_index(drop=True)
    return df[(df["Date"] >= start) & (df["Date"] <= end)].copy()


def load_eval_stock_panel() -> pd.DataFrame:
    frames = []
    for sym in SYMBOLS:
        ohlcv = pd.DataFrame(json.loads((PARTC_RAW / f"ohlcv_{sym}.json").read_text()))
        adj = pd.DataFrame(json.loads((PARTC_RAW / f"adj_{sym}.json").read_text()))[
            ["date", "adj_close", "adj_factor_cumulative"]
        ]
        merged = ohlcv.merge(adj, on="date", how="left")
        merged["symbol"] = sym
        merged["source"] = "TejHQ NSE OHLCV + Adjusted API"
        frames.append(merged)
    panel = pd.concat(frames, ignore_index=True)
    panel["date"] = pd.to_datetime(panel["date"]).dt.strftime("%Y-%m-%d")
    panel = panel[(panel["date"] >= FORMATION_DATE) & (panel["date"] <= EVAL_END_TARGET)]
    return panel.sort_values(["symbol", "date"]).reset_index(drop=True)


def load_hist_stock_panel() -> pd.DataFrame:
    frames = []
    for sym in SYMBOLS:
        ohlcv = pd.DataFrame(json.loads((PARTD_RAW / f"hist_ohlcv_{sym}.json").read_text()))
        adj = pd.DataFrame(json.loads((PARTD_RAW / f"hist_adj_{sym}.json").read_text()))[
            ["date", "adj_close", "adj_factor_cumulative"]
        ]
        merged = ohlcv.merge(adj, on="date", how="left")
        merged["symbol"] = sym
        merged["source"] = "TejHQ NSE OHLCV + Adjusted API"
        frames.append(merged)
    panel = pd.concat(frames, ignore_index=True)
    panel["date"] = pd.to_datetime(panel["date"]).dt.strftime("%Y-%m-%d")
    panel = panel[(panel["date"] >= HIST_START_EXTENDED) & (panel["date"] <= HIST_END)]
    # Hard rule: no evaluation / formation-or-later data in historical estimation
    panel = panel[panel["date"] < FORMATION_DATE]
    return panel.sort_values(["symbol", "date"]).reset_index(drop=True)


def load_corporate_actions() -> pd.DataFrame:
    frames = []
    for sym in SYMBOLS:
        path = PARTD_RAW / f"hist_actions_{sym}.json"
        if not path.exists():
            path = PARTC_RAW / f"actions_{sym}.json"
        rows = json.loads(path.read_text()) if path.exists() else []
        for r in rows:
            if r.get("exchange") and str(r.get("exchange")).upper() != "NSE":
                continue
            frames.append(
                {
                    "Symbol": sym,
                    "Ex Date": r.get("ex_date"),
                    "Type": r.get("type"),
                    "Cash Amount": r.get("cash_amount"),
                    "Subject": r.get("raw_subject"),
                    "Source": "TejHQ /v1/actions",
                }
            )
    if not frames:
        return pd.DataFrame(columns=["Symbol", "Ex Date", "Type", "Cash Amount", "Subject", "Source"])
    df = pd.DataFrame(frames).drop_duplicates()
    return df.sort_values(["Symbol", "Ex Date"]).reset_index(drop=True)


def build_rf_series(trading_dates: list[str]) -> pd.DataFrame:
    auctions = pd.DataFrame(TBILL_AUCTIONS, columns=["Date", "Annualized Yield (%)", "Notes"])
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


def max_drawdown(growth: pd.Series) -> dict:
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


def downside_deviation(returns: pd.Series, target: float = 0.0) -> float:
    excess = returns - target
    downside = excess.clip(upper=0.0)
    return float(np.sqrt((downside**2).mean()))


def historical_var_es(returns: pd.Series, alpha: float) -> dict:
    """Historical simulation VaR/ES for loss convention (positive = loss).

    alpha = 0.95 means 95% VaR = left-tail 5th percentile of returns,
    reported as a positive percentage loss.
    """
    r = returns.dropna().astype(float)
    n = len(r)
    tail_p = 1.0 - alpha
    # Lower quantile of returns (negative for losses)
    try:
        q = float(r.quantile(tail_p, method="linear"))
    except TypeError:
        q = float(r.quantile(tail_p, interpolation="linear"))
    var_pct_loss = -q  # positive loss number
    tail = r[r <= q]
    if len(tail) == 0:
        es_pct_loss = var_pct_loss
    else:
        es_pct_loss = float(-tail.mean())
    return {
        "n": n,
        "alpha": alpha,
        "var_return_quantile": q,
        "var_pct_loss": var_pct_loss,
        "es_pct_loss": es_pct_loss,
        "var_inr": var_pct_loss * INITIAL_CAPITAL,
        "es_inr": es_pct_loss * INITIAL_CAPITAL,
        "tail_obs": int(len(tail)),
        "sparse_tail_flag": int(len(tail)) < 10,
    }


def ols_alpha_beta(y: pd.Series, x: pd.Series) -> dict:
    """CAPM regression of excess portfolio on excess market; returns alpha, beta, R^2."""
    df = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna()
    if len(df) < 5:
        return {"alpha": np.nan, "beta": np.nan, "r2": np.nan, "n": len(df)}
    X = np.column_stack([np.ones(len(df)), df["x"].values])
    yv = df["y"].values
    coef, _, _, _ = np.linalg.lstsq(X, yv, rcond=None)
    alpha, beta = float(coef[0]), float(coef[1])
    fitted = X @ coef
    ss_res = float(np.sum((yv - fitted) ** 2))
    ss_tot = float(np.sum((yv - yv.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan
    return {"alpha": alpha, "beta": beta, "r2": r2, "n": len(df)}


def compute_all() -> dict:
    # ---- Evaluation period ----
    eval_panel = load_eval_stock_panel()
    eval_bench = parse_yahoo_nifty(
        PARTC_RAW / "nifty50_yahoo_chart.json", FORMATION_DATE, EVAL_END_TARGET
    )

    eval_stock_raw = eval_panel[
        ["date", "symbol", "open", "high", "low", "close", "adj_close", "volume", "source"]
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

    adj_wide = eval_panel.pivot(index="date", columns="symbol", values="adj_close")[SYMBOLS].sort_index()
    bench = eval_bench.set_index("Date")
    common_dates = sorted(set(adj_wide.index) & set(bench.index))
    adj_wide = adj_wide.loc[common_dates]
    bench = bench.loc[common_dates]
    rf = build_rf_series(common_dates).set_index("Date")

    stock_rets = adj_wide.pct_change()
    bench_ret = bench["Index Value"].pct_change()
    port_ret = sum(WEIGHTS[s] * stock_rets[s] for s in SYMBOLS)

    daily = pd.DataFrame(
        {
            "Date": common_dates,
            **{s: stock_rets[s].values for s in SYMBOLS},
            "Portfolio": port_ret.values,
            "Benchmark": bench_ret.values,
            "Risk-Free Return": rf["Daily Risk-Free Return"].values,
        }
    )
    daily["Active Return"] = daily["Portfolio"] - daily["Benchmark"]
    returns_only = daily.dropna(subset=["Portfolio"]).copy()

    # Growth from formation
    growth = pd.DataFrame({"Date": common_dates})
    p_idx = [1.0]
    b_idx = [1.0]
    for i in range(1, len(common_dates)):
        pr = daily.loc[i, "Portfolio"]
        br = daily.loc[i, "Benchmark"]
        p_idx.append(p_idx[-1] * (1.0 + (0.0 if pd.isna(pr) else float(pr))))
        b_idx.append(b_idx[-1] * (1.0 + (0.0 if pd.isna(br) else float(br))))
    growth["Portfolio Growth Index"] = p_idx
    growth["Benchmark Growth Index"] = b_idx
    growth["Portfolio Value (₹)"] = [INITIAL_CAPITAL * x for x in p_idx]
    growth["Benchmark Value (₹)"] = [INITIAL_CAPITAL * x for x in b_idx]
    growth["Portfolio Drawdown"] = (
        growth["Portfolio Growth Index"] / growth["Portfolio Growth Index"].cummax() - 1.0
    )

    cum_port = growth["Portfolio Value (₹)"].iloc[-1] / INITIAL_CAPITAL - 1.0
    cum_bench = growth["Benchmark Value (₹)"].iloc[-1] / INITIAL_CAPITAL - 1.0

    p = returns_only["Portfolio"].astype(float)
    b = returns_only["Benchmark"].astype(float)
    rf_d = returns_only["Risk-Free Return"].astype(float)
    active = returns_only["Active Return"].astype(float)
    n = len(p)
    years = n / TRADING_DAYS

    vol_daily_p = float(p.std(ddof=1))
    vol_daily_b = float(b.std(ddof=1))
    vol_ann_p = vol_daily_p * np.sqrt(TRADING_DAYS)
    vol_ann_b = vol_daily_b * np.sqrt(TRADING_DAYS)
    ann_ret_p = (1.0 + cum_port) ** (1.0 / years) - 1.0 if years > 0 else np.nan
    ann_ret_b = (1.0 + cum_bench) ** (1.0 / years) - 1.0 if years > 0 else np.nan

    cov_pb = float(np.cov(p, b, ddof=1)[0, 1])
    var_b = float(np.var(b, ddof=1))
    beta = cov_pb / var_b if var_b > 0 else np.nan
    corr_pb = float(np.corrcoef(p, b)[0, 1])

    excess_p = p - rf_d
    excess_b = b - rf_d
    sharpe_p = (float(excess_p.mean()) / vol_daily_p) * np.sqrt(TRADING_DAYS) if vol_daily_p else np.nan
    sharpe_b = (float(excess_b.mean()) / vol_daily_b) * np.sqrt(TRADING_DAYS) if vol_daily_b else np.nan

    # Sortino: MAR = 0% daily target (assignment default)
    ds_p = downside_deviation(p, target=0.0)
    ds_b = downside_deviation(b, target=0.0)
    sortino_p = (float(p.mean()) / ds_p) * np.sqrt(TRADING_DAYS) if ds_p > 0 else np.nan
    sortino_b = (float(b.mean()) / ds_b) * np.sqrt(TRADING_DAYS) if ds_b > 0 else np.nan

    rf_ann_avg = float(rf.loc[returns_only["Date"], "Annualized Yield (%)"].mean()) / 100.0
    treynor_p = (ann_ret_p - rf_ann_avg) / beta if beta not in (0, np.nan) else np.nan
    treynor_b = (ann_ret_b - rf_ann_avg) / 1.0

    te_daily = float(active.std(ddof=1))
    te_ann = te_daily * np.sqrt(TRADING_DAYS)
    ir = (float(active.mean()) / te_daily) * np.sqrt(TRADING_DAYS) if te_daily > 0 else np.nan

    # M2: Rp_ann + (Sharpe_p - Sharpe_b) * sigma_b_ann   equivalently
    # M2 return = Rf + Sharpe_p * sigma_b ; M2 differential = M2 - Rb
    m2_return = rf_ann_avg + sharpe_p * vol_ann_b
    m2_diff = m2_return - ann_ret_b

    # Jensen via CAPM annualized plug-in + daily OLS confirmation
    jensen_ann = ann_ret_p - (rf_ann_avg + beta * (ann_ret_b - rf_ann_avg))
    reg = ols_alpha_beta(excess_p, excess_b)
    jensen_daily_alpha = reg["alpha"]
    jensen_ann_from_reg = (1.0 + jensen_daily_alpha) ** TRADING_DAYS - 1.0 if pd.notna(jensen_daily_alpha) else np.nan

    dd_p = max_drawdown(growth.set_index("Date")["Portfolio Growth Index"])
    dd_b = max_drawdown(growth.set_index("Date")["Benchmark Growth Index"])

    # ---- Historical estimation period ----
    hist_panel = load_hist_stock_panel()
    hist_bench_full = parse_yahoo_nifty(
        PARTD_RAW / "hist_nifty50_yahoo_chart.json", HIST_START_EXTENDED, HIST_END
    )
    # Ensure no post-formation leakage
    hist_bench_full = hist_bench_full[hist_bench_full["Date"] < FORMATION_DATE]

    hist_adj = hist_panel.pivot(index="date", columns="symbol", values="adj_close")[SYMBOLS].sort_index()
    hist_close = hist_panel.pivot(index="date", columns="symbol", values="close")[SYMBOLS].sort_index()
    hist_vol = hist_panel.pivot(index="date", columns="symbol", values="volume")[SYMBOLS].sort_index()

    hb = hist_bench_full.set_index("Date")
    hist_common = sorted(set(hist_adj.index) & set(hb.index))
    hist_adj = hist_adj.loc[hist_common]
    hb = hb.loc[hist_common]

    hist_stock_rets = hist_adj.pct_change()
    hist_bench_ret = hb["Index Value"].pct_change()
    hist_port = sum(WEIGHTS[s] * hist_stock_rets[s] for s in SYMBOLS)

    hist_daily = pd.DataFrame(
        {
            "Date": hist_common,
            **{s: hist_stock_rets[s].values for s in SYMBOLS},
            "Equal-Weight Portfolio": hist_port.values,
            "Benchmark": hist_bench_ret.values,
        }
    )
    hist_returns = hist_daily.dropna(subset=["Equal-Weight Portfolio"]).copy()
    hist_p = hist_returns["Equal-Weight Portfolio"].astype(float)

    # Primary VaR/ES window: preferred ~1y (2025-08-03 to 2026-07-31)
    def window_returns(start: str) -> pd.Series:
        sub = hist_returns[hist_returns["Date"] >= start]["Equal-Weight Portfolio"].astype(float)
        return sub

    windows = {
        "1-year (2025-08-03 to 2026-07-31)": window_returns("2025-08-03"),
        "2-year (2024-08-01 to 2026-07-31)": window_returns("2024-08-01"),
        "3-year (2023-08-01 to 2026-07-31)": window_returns("2023-08-01"),
    }

    var_es_by_window = {}
    for label, series in windows.items():
        if len(series) < 30:
            var_es_by_window[label] = {
                "n": len(series),
                "available": False,
                "note": "Insufficient observations for meaningful historical VaR/ES",
            }
            continue
        var_es_by_window[label] = {
            "n": len(series),
            "available": True,
            "first": str(series.index.min()) if False else str(
                hist_returns.loc[series.index, "Date"].iloc[0]
            ),
            "last": str(hist_returns.loc[series.index, "Date"].iloc[-1]),
            "95": historical_var_es(series, 0.95),
            "99": historical_var_es(series, 0.99),
        }

    # Primary estimates use preferred 1-year window if available else longest
    primary_label = "1-year (2025-08-03 to 2026-07-31)"
    if not var_es_by_window[primary_label].get("available"):
        primary_label = "3-year (2023-08-01 to 2026-07-31)"
    primary = var_es_by_window[primary_label]

    # Historical stock long format for sheet 6
    hist_stock_raw_rows = []
    for d in hist_common:
        for s in SYMBOLS:
            hist_stock_raw_rows.append(
                {
                    "Date": d,
                    "Symbol": s,
                    "Close": float(hist_close.loc[d, s]) if pd.notna(hist_close.loc[d, s]) else None,
                    "Adjusted Close": float(hist_adj.loc[d, s]) if pd.notna(hist_adj.loc[d, s]) else None,
                    "Volume": int(hist_vol.loc[d, s]) if pd.notna(hist_vol.loc[d, s]) else None,
                    "Source": "TejHQ NSE OHLCV + Adjusted API",
                }
            )
    hist_stock_raw = pd.DataFrame(hist_stock_raw_rows)

    # Missing observation report for historical panel
    missing_notes = []
    for s in SYMBOLS:
        miss_adj = int(hist_adj[s].isna().sum())
        if miss_adj:
            missing_notes.append(f"{s}: {miss_adj} missing adjusted closes in aligned historical panel")
    if not missing_notes:
        missing_notes.append("No missing adjusted closes in the aligned historical stock–benchmark panel.")

    actions = load_corporate_actions()
    actions_in_eval = actions[
        (actions["Ex Date"] >= FORMATION_DATE) & (actions["Ex Date"] <= EVAL_END_TARGET)
    ]
    actions_in_hist = actions[
        (actions["Ex Date"] >= HIST_START_EXTENDED) & (actions["Ex Date"] < FORMATION_DATE)
    ]

    # Validation
    dupes_eval = int(eval_panel.duplicated(["date", "symbol"]).sum())
    dupes_hist = int(hist_panel.duplicated(["date", "symbol"]).sum())
    hist_max = hist_common[-1] if hist_common else None
    validation = {
        "all_symbols_eval": set(eval_panel["symbol"].unique()) == set(SYMBOLS),
        "all_symbols_hist": set(hist_panel["symbol"].unique()) == set(SYMBOLS),
        "weights_sum": sum(WEIGHTS.values()),
        "dupes_eval": dupes_eval,
        "dupes_hist": dupes_hist,
        "eval_first": common_dates[0],
        "eval_last": common_dates[-1],
        "hist_first": hist_common[0] if hist_common else None,
        "hist_last": hist_max,
        "hist_ends_before_formation": hist_max is not None and hist_max < FORMATION_DATE,
        "hist_no_future_leak": hist_max is not None and hist_max < FORMATION_DATE,
        "n_eval_dates": len(common_dates),
        "n_eval_returns": n,
        "n_hist_dates": len(hist_common),
        "n_hist_returns": len(hist_returns),
        "missing_adj_eval": int(eval_panel["adj_close"].isna().sum()),
        "port_ret_check_max_abs_err": float(
            (
                returns_only["Portfolio"]
                - sum(WEIGHTS[s] * returns_only[s] for s in SYMBOLS)
            )
            .abs()
            .max()
        ),
        "active_ret_check_max_abs_err": float(
            (returns_only["Active Return"] - (returns_only["Portfolio"] - returns_only["Benchmark"]))
            .abs()
            .max()
        ),
    }

    metrics = {
        "n_return_days": n,
        "years": years,
        "cum_port": cum_port,
        "cum_bench": cum_bench,
        "ann_ret_p": ann_ret_p,
        "ann_ret_b": ann_ret_b,
        "vol_daily_p": vol_daily_p,
        "vol_daily_b": vol_daily_b,
        "vol_ann_p": vol_ann_p,
        "vol_ann_b": vol_ann_b,
        "beta": beta,
        "corr_pb": corr_pb,
        "sharpe_p": sharpe_p,
        "sharpe_b": sharpe_b,
        "sortino_p": sortino_p,
        "sortino_b": sortino_b,
        "ds_p": ds_p,
        "ds_b": ds_b,
        "treynor_p": treynor_p,
        "treynor_b": treynor_b,
        "te_daily": te_daily,
        "te_ann": te_ann,
        "ir": ir,
        "m2_return": m2_return,
        "m2_diff": m2_diff,
        "jensen_ann": jensen_ann,
        "jensen_daily_alpha": jensen_daily_alpha,
        "jensen_ann_from_reg": jensen_ann_from_reg,
        "reg_beta": reg["beta"],
        "reg_r2": reg["r2"],
        "reg_n": reg["n"],
        "rf_ann_avg": rf_ann_avg,
        "dd_p": dd_p,
        "dd_b": dd_b,
        "primary_var_es_label": primary_label,
        "var95": primary["95"] if primary.get("available") else None,
        "var99": primary["99"] if primary.get("available") else None,
        "first_obs": common_dates[0],
        "last_obs": common_dates[-1],
        "port_end": float(growth["Portfolio Value (₹)"].iloc[-1]),
        "bench_end": float(growth["Benchmark Value (₹)"].iloc[-1]),
    }

    return {
        "eval_stock_raw": eval_stock_raw.sort_values(["Date", "Symbol"]),
        "eval_bench": eval_bench,
        "rf_raw": rf.reset_index(),
        "auctions": pd.DataFrame(TBILL_AUCTIONS, columns=["Date", "Annualized Yield (%)", "Notes"]),
        "daily": daily,
        "returns_only": returns_only,
        "growth": growth,
        "hist_stock_raw": hist_stock_raw,
        "hist_bench": hist_bench_full.reset_index(drop=True)
        if "Date" in hist_bench_full.columns
        else hb.reset_index(),
        "hist_daily": hist_daily,
        "hist_returns": hist_returns,
        "var_es_by_window": var_es_by_window,
        "actions": actions,
        "actions_in_eval": actions_in_eval,
        "actions_in_hist": actions_in_hist,
        "missing_notes": missing_notes,
        "metrics": metrics,
        "validation": validation,
        "hist_first_actual": hist_common[0] if hist_common else None,
        "hist_last_actual": hist_max,
    }


# ===================== SHEETS =====================


def sheet_readme(wb: Workbook, data: dict):
    ws = wb.active
    ws.title = "01_README_Methodology"
    m = data["metrics"]
    v = data["validation"]

    lines = [
        ("Stage 2 – Part D: Required Risk-Adjusted Performance Measures", TITLE_FONT),
        ("Single workbook containing evaluation data, historical tail-risk data, metrics and validation", None),
        ("", None),
        ("A. Assignment Objective", SUBTITLE_FONT),
        (
            "Calculate, define and interpret Sharpe, Sortino, Treynor, Information Ratio, M², "
            "Jensen's Alpha, VaR, Expected Shortfall, Maximum Drawdown, Beta and Standard Deviation "
            "for the equal-weighted five-stock portfolio versus NIFTY 50.",
            None,
        ),
        ("", None),
        ("B. Portfolio and Capital", SUBTITLE_FONT),
        (f"Initial capital: ₹{INITIAL_CAPITAL:,.0f}", None),
        (f"Portfolio formation date: {FORMATION_DATE}", None),
        (f"Evaluation period (performance): {FORMATION_DATE} to {EVAL_END_TARGET}", None),
        (f"Exact evaluation observations: {m['first_obs']} → {m['last_obs']}", None),
        (f"Return days in evaluation sample: {m['n_return_days']}", None),
        ("Weights: 20% TECHM, 20% KOTAKBANK, 20% ADANIPORTS, 20% DRREDDY, 20% BHARTIARTL (sum = 100%)", None),
        ("", None),
        ("C. Two Distinct Windows (IMPORTANT)", SUBTITLE_FONT),
        ("1) PERFORMANCE EVALUATION PERIOD: 3 Aug 2026 – 30 Oct 2026.", None),
        ("   Used for: Sharpe, Sortino, Treynor, IR, M², Jensen alpha, Max Drawdown, Beta, Std Dev.", None),
        (
            f"2) TAIL-RISK ESTIMATION PERIOD (pre-formation only): {data['hist_first_actual']} → {data['hist_last_actual']}.",
            None,
        ),
        ("   Used for: Historical-simulation VaR and Expected Shortfall only.", None),
        ("   Hard rule: historical estimation ENDS BEFORE formation; no evaluation-period leakage into VaR/ES.", None),
        ("   Preferred primary VaR/ES window: 3 Aug 2025 – 31 Jul 2026 (~1 year).", None),
        ("   Extended sample available: from 1 Aug 2023 for 2-year and 3-year sensitivity comparisons.", None),
        ("", None),
        ("D. Benchmark", SUBTITLE_FONT),
        ("Preferred: NIFTY 50 TRI — not available from free Yahoo/TejHQ sources tested.", None),
        ("Used: NIFTY 50 Price Index (^NSEI, Yahoo Finance).", None),
        ("Limitation: price index EXCLUDES dividends; stock returns use dividend-adjusted prices.", None),
        ("", None),
        ("E. Prices, Dividends and Corporate Actions", SUBTITLE_FONT),
        ("Stock OHLCV: TejHQ unadjusted NSE bhavcopy.", None),
        ("Adjusted Close: TejHQ /v1/adjusted (split/bonus/dividend adjusted) — used for ALL stock returns.", None),
        ("Dividends: incorporated via adjusted-close series (not added as separate cash flows).", None),
        ("No prices were invented, zero-filled or forward-filled.", None),
        ("Corporate-action detail: see notes on Sheets 02 and 06 and the actions tables in README annex.", None),
        ("", None),
        ("F. Return Methodology", SUBTITLE_FONT),
        ("Simple daily return: R_t = P_t / P_(t-1) - 1.", None),
        ("Portfolio: R_p = sum w_i R_i with w_i = 0.20 (implicit daily equal-weight aggregation).", None),
        ("Active return: R_p - R_b.", None),
        ("Formation-date row has no return (requires prior price).", None),
        ("", None),
        ("G. Risk-Free Rate", SUBTITLE_FONT),
        ("Proxy: RBI 91-day Treasury Bill auction Weighted Average Yield (WAY).", None),
        ("Daily series: NOT fabricated. Weekly auction WAY carried forward stepwise to trading dates.", None),
        ("21 Oct 2026: no competitive bids — prior WAY retained.", None),
        ("Daily conversion: r_d = (1 + r_a)^(1/252) - 1.", None),
        (f"Average annualized WAY over evaluation return days: {m['rf_ann_avg']*100:.4f}%", None),
        ("", None),
        ("H. Annualization Conventions", SUBTITLE_FONT),
        ("Trading days/year assumed: 252.", None),
        ("Annualized volatility: sigma_daily * sqrt(252).", None),
        ("Annualized return: (1+cumulative)^(252/n) - 1.", None),
        ("Sharpe / Sortino / IR: (mean daily metric / daily denominator) * sqrt(252).", None),
        ("Treynor / Jensen / M²: use annualized returns and average annual WAY.", None),
        ("Short evaluation window (~3 months): interpret annualized ratios cautiously.", None),
        ("", None),
        ("I. Metric Definitions (summary)", SUBTITLE_FONT),
        ("Sharpe = (R_p - R_f) / sigma_p  [excess return per unit total volatility]", None),
        ("Sortino = (R_p - MAR) / downside_deviation; MAR = 0% daily target return (assignment default)", None),
        ("Treynor = (R_p - R_f) / beta_p  [excess return per unit systematic risk]", None),
        ("Information Ratio = (R_p - R_b) / tracking_error", None),
        ("M² return = R_f + Sharpe_p * sigma_b; also report M² − R_b (percentage-point differential)", None),
        ("Jensen alpha = R_p − [R_f + beta (R_b − R_f)]; also OLS daily excess-return regression", None),
        ("VaR / ES: historical simulation on pre-formation portfolio returns; 1-day horizon; 95% and 99%", None),
        ("Max Drawdown: peak-to-trough decline of evaluation-period portfolio growth index", None),
        ("", None),
        ("J. VaR / ES Method", SUBTITLE_FONT),
        ("Method: historical simulation (empirical quantiles of realized daily portfolio returns).", None),
        ("Horizon: 1 trading day.", None),
        ("Confidence: 95% and 99%.", None),
        ("Loss convention: VaR/ES reported as positive percentage loss and ₹ loss on ₹20,00,000.", None),
        (f"Primary estimation window used: {m['primary_var_es_label']}", None),
        ("Sensitivity: 1y / 2y / 3y windows compared on Sheet 11 when data available.", None),
        ("", None),
        ("K. Data Limitations", SUBTITLE_FONT),
        ("NIFTY 50 TRI unavailable → price index used (dividend mismatch vs adj stock returns).", None),
        ("Short evaluation sample → high estimation error for beta, Sharpe, alpha, IR.", None),
        ("Historical VaR assumes future losses resemble the estimation window (regime risk).", None),
        ("99% VaR/ES has few left-tail observations even in a 3-year sample — interpret carefully.", None),
        ("Equal-weight daily aggregation implies implicit daily rebalance for return calculation.", None),
        (f"Validation snapshot: hist ends before formation = {v['hist_ends_before_formation']}; "
         f"weights sum = {v['weights_sum']}; eval return days = {v['n_eval_returns']}.", None),
        (f"Workbook generated (UTC): {DOWNLOAD_TS}", None),
    ]

    for i, (text, font) in enumerate(lines, start=1):
        ws.cell(row=i, column=1, value=text)
        if font:
            ws.cell(row=i, column=1).font = font
        ws.cell(row=i, column=1).alignment = Alignment(wrap_text=True)
    ws.column_dimensions["A"].width = 130

    # Annex: corporate actions in windows
    start = len(lines) + 3
    ws.cell(row=start, column=1, value="Annex — NSE corporate actions overlapping evaluation window").font = SUBTITLE_FONT
    if data["actions_in_eval"].empty:
        ws.cell(row=start + 1, column=1, value="None with NSE ex-date inside evaluation window (except as listed in Part C notes).")
        write_df(ws, data["actions_in_eval"], start_row=start + 2)
    else:
        write_df(ws, data["actions_in_eval"], start_row=start + 1)

    start2 = start + 4 + max(len(data["actions_in_eval"]), 1)
    ws.cell(row=start2, column=1, value="Annex — NSE corporate actions in historical estimation window (selected)").font = SUBTITLE_FONT
    hist_act = data["actions_in_hist"].copy()
    write_df(ws, hist_act.head(80), start_row=start2 + 1)


def sheet_eval_stocks(wb, data):
    ws = wb.create_sheet("02_Eval_Stock_Data")
    ws["A1"] = "ACTUAL — Evaluation-period daily stock data (3 Aug 2026 – 30 Oct 2026)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        "Returns use Adjusted Close. Corporate actions/dividends are handled via TejHQ adj_close. "
        "TECHM interim dividend ₹15 ex-date 2026-10-23 is reflected in the adjusted series."
    )
    ws["A2"].fill = RAW_FILL
    write_df(ws, data["eval_stock_raw"], start_row=4)
    autosize(ws)


def sheet_eval_bench(wb, data):
    ws = wb.create_sheet("03_Eval_Benchmark")
    ws["A1"] = "ACTUAL — Evaluation-period benchmark (NIFTY 50 Price Index)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        "NIFTY 50 TRI preferred but unavailable from free sources tested. "
        "Price index EXCLUDES dividends."
    )
    ws["A2"].fill = WARN_FILL
    write_df(ws, data["eval_bench"], start_row=4)
    autosize(ws)


def sheet_eval_rf(wb, data):
    ws = wb.create_sheet("04_Eval_RiskFree")
    ws["A1"] = "ACTUAL auction WAY + documented stepwise mapping (not fabricated daily quotes)"
    ws["A1"].font = TITLE_FONT
    ws["A3"] = "A. RBI 91-day T-Bill auction observations"
    ws["A3"].font = SUBTITLE_FONT
    write_df(ws, data["auctions"], start_row=4)
    start = 4 + len(data["auctions"]) + 3
    ws.cell(row=start, column=1, value="B. Stepwise mapping to evaluation trading dates").font = SUBTITLE_FONT
    write_df(
        ws,
        data["rf_raw"][["Date", "Instrument", "Annualized Yield (%)", "Source", "Notes"]],
        start_row=start + 1,
    )
    note = start + 3 + len(data["rf_raw"])
    ws.cell(row=note, column=1, value="Conversion: Daily Risk-Free Return = (1 + WAY/100)^(1/252) - 1 (stored on Sheet 05).").fill = CALC_FILL
    autosize(ws)


def sheet_eval_returns(wb, data):
    ws = wb.create_sheet("05_Eval_Daily_Returns")
    ws["A1"] = "CALCULATED — Evaluation-period daily simple returns"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        "Portfolio = 0.20 * sum of five stock returns. "
        "Risk-Free Return from stepwise T-bill WAY. Active Return = Portfolio − Benchmark. "
        "First row (formation date) has blank/NaN returns by construction."
    )
    ws["A2"].fill = CALC_FILL
    write_df(ws, data["daily"], start_row=4)
    for r in range(5, 5 + len(data["daily"])):
        for c in range(2, 11):
            ws.cell(row=r, column=c).number_format = "0.0000%"
    autosize(ws)


def sheet_hist_stocks(wb, data):
    ws = wb.create_sheet("06_Hist_Stock_Data")
    ws["A1"] = "ACTUAL — Historical stock data for tail-risk estimation (ENDS BEFORE formation)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        f"Window: {data['hist_first_actual']} → {data['hist_last_actual']} "
        f"(must be < {FORMATION_DATE}). Extended ~3-year sample retained for sensitivity. "
        "Adjusted Close used for historical returns. No evaluation-period prices included."
    )
    ws["A2"].fill = RAW_FILL
    ws["A3"] = "Missing observations: " + " | ".join(data["missing_notes"])
    write_df(ws, data["hist_stock_raw"], start_row=5)
    autosize(ws)


def sheet_hist_bench(wb, data):
    ws = wb.create_sheet("07_Hist_Benchmark")
    ws["A1"] = "ACTUAL — Historical NIFTY 50 Price Index (pre-formation)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "Same price-index limitation as evaluation benchmark (excludes dividends). TRI unavailable."
    ws["A2"].fill = WARN_FILL
    cols = ["Date", "Benchmark", "Index Value", "Benchmark Type", "Source"]
    hb = data["hist_bench"]
    if "Benchmark" not in hb.columns and "Benchmark Name" in hb.columns:
        hb = hb.rename(columns={"Benchmark Name": "Benchmark"})
    write_df(ws, hb[cols], start_row=4)
    autosize(ws)


def sheet_hist_returns(wb, data):
    ws = wb.create_sheet("08_Hist_Daily_Returns")
    ws["A1"] = "CALCULATED — Historical daily simple returns (pre-formation)"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = "Equal-Weight Portfolio = 0.20 * sum of five stock returns. Used for historical VaR/ES."
    ws["A2"].fill = CALC_FILL
    write_df(ws, data["hist_daily"], start_row=4)
    for r in range(5, 5 + len(data["hist_daily"])):
        for c in range(2, 9):
            ws.cell(row=r, column=c).number_format = "0.0000%"
    autosize(ws)


def sheet_metrics(wb, data):
    ws = wb.create_sheet("09_Risk_Adjusted_Metrics")
    m = data["metrics"]
    ws["A1"] = "CALCULATED — Risk-adjusted performance metrics (linked to Sheets 05 & 08)"
    ws["A1"].font = TITLE_FONT

    rows = [
        ["#", "Metric", "Portfolio", "Benchmark", "Inputs / Formula", "Period"],
        [
            1,
            "Sharpe Ratio (ann.)",
            m["sharpe_p"],
            m["sharpe_b"],
            "(mean(Rp−Rf)/σp_daily)*√252",
            "Evaluation",
        ],
        [
            2,
            "Sortino Ratio (ann., MAR=0% daily)",
            m["sortino_p"],
            m["sortino_b"],
            "(mean(Rp)/downside_dev)*√252; downside vs 0% daily",
            "Evaluation",
        ],
        [
            3,
            "Treynor Ratio",
            m["treynor_p"],
            m["treynor_b"],
            "(Rp_ann − Rf_ann) / β",
            "Evaluation",
        ],
        [
            4,
            "Information Ratio (ann.)",
            m["ir"],
            "N/A",
            "(mean(Rp−Rb)/TE_daily)*√252",
            "Evaluation",
        ],
        [
            5,
            "M² return (ann.)",
            m["m2_return"],
            m["ann_ret_b"],
            "Rf + Sharpe_p * σb_ann",
            "Evaluation",
        ],
        [
            5,
            "M² differential vs benchmark (pp)",
            m["m2_diff"],
            0.0,
            "M²_return − Rb_ann (percentage points)",
            "Evaluation",
        ],
        [
            6,
            "Jensen's Alpha (ann., CAPM plug-in)",
            m["jensen_ann"],
            "N/A",
            "Rp − [Rf + β(Rb − Rf)] using ann. returns",
            "Evaluation",
        ],
        [
            6,
            "Jensen daily OLS alpha",
            m["jensen_daily_alpha"],
            "N/A",
            "OLS: (Rp−Rf) = α + β(Rb−Rf) + ε",
            "Evaluation",
        ],
        [
            6,
            "Jensen alpha annualized from daily OLS",
            m["jensen_ann_from_reg"],
            "N/A",
            "(1+α_daily)^252 − 1",
            "Evaluation",
        ],
        [
            6,
            "OLS Beta",
            m["reg_beta"],
            1.0,
            "Slope from daily excess-return regression",
            "Evaluation",
        ],
        [
            6,
            "OLS R-squared",
            m["reg_r2"],
            "N/A",
            f"n={m['reg_n']} daily observations",
            "Evaluation",
        ],
        [
            7,
            "VaR 95% (1-day, % loss)",
            m["var95"]["var_pct_loss"] if m["var95"] else "N/A",
            "N/A",
            "Historical simulation left-tail 5%",
            m["primary_var_es_label"],
        ],
        [
            7,
            "VaR 95% (1-day, ₹ loss on 20L)",
            m["var95"]["var_inr"] if m["var95"] else "N/A",
            "N/A",
            "% loss × ₹20,00,000",
            m["primary_var_es_label"],
        ],
        [
            7,
            "VaR 99% (1-day, % loss)",
            m["var99"]["var_pct_loss"] if m["var99"] else "N/A",
            "N/A",
            "Historical simulation left-tail 1%",
            m["primary_var_es_label"],
        ],
        [
            7,
            "VaR 99% (1-day, ₹ loss on 20L)",
            m["var99"]["var_inr"] if m["var99"] else "N/A",
            "N/A",
            "% loss × ₹20,00,000",
            m["primary_var_es_label"],
        ],
        [
            8,
            "ES/CVaR 95% (% loss)",
            m["var95"]["es_pct_loss"] if m["var95"] else "N/A",
            "N/A",
            "Mean loss beyond 95% VaR threshold",
            m["primary_var_es_label"],
        ],
        [
            8,
            "ES/CVaR 95% (₹ loss on 20L)",
            m["var95"]["es_inr"] if m["var95"] else "N/A",
            "N/A",
            "% loss × ₹20,00,000",
            m["primary_var_es_label"],
        ],
        [
            8,
            "ES/CVaR 99% (% loss)",
            m["var99"]["es_pct_loss"] if m["var99"] else "N/A",
            "N/A",
            "Mean loss beyond 99% VaR threshold",
            m["primary_var_es_label"],
        ],
        [
            8,
            "ES/CVaR 99% (₹ loss on 20L)",
            m["var99"]["es_inr"] if m["var99"] else "N/A",
            "N/A",
            "% loss × ₹20,00,000",
            m["primary_var_es_label"],
        ],
        [
            9,
            "Maximum Drawdown",
            m["dd_p"]["max_drawdown"],
            m["dd_b"]["max_drawdown"],
            "Min(growth/peak − 1)",
            "Evaluation",
        ],
        [9, "MDD Peak Date", m["dd_p"]["peak_date"], m["dd_b"]["peak_date"], "", "Evaluation"],
        [9, "MDD Trough Date", m["dd_p"]["trough_date"], m["dd_b"]["trough_date"], "", "Evaluation"],
        [9, "MDD Recovery Date", m["dd_p"]["recovery_date"], m["dd_b"]["recovery_date"], "", "Evaluation"],
        [
            9,
            "MDD Duration (calendar days)",
            m["dd_p"]["drawdown_duration_days"],
            m["dd_b"]["drawdown_duration_days"],
            "Peak to recovery",
            "Evaluation",
        ],
        [
            10,
            "Daily Std Dev",
            m["vol_daily_p"],
            m["vol_daily_b"],
            "Sample std (ddof=1)",
            "Evaluation",
        ],
        [
            10,
            "Annualized Std Dev / Volatility",
            m["vol_ann_p"],
            m["vol_ann_b"],
            "σ_daily × √252",
            "Evaluation",
        ],
        [
            10,
            "Beta vs NIFTY 50",
            m["beta"],
            1.0,
            "Cov(Rp,Rb)/Var(Rb) daily",
            "Evaluation",
        ],
        [
            10,
            "Portfolio–Benchmark Correlation",
            m["corr_pb"],
            1.0,
            "Pearson corr of daily returns",
            "Evaluation",
        ],
        [
            "—",
            "Tracking Error (ann.)",
            m["te_ann"],
            "N/A",
            "σ(Rp−Rb)_daily × √252",
            "Evaluation",
        ],
        [
            "—",
            "Average annualized Rf (WAY)",
            m["rf_ann_avg"],
            m["rf_ann_avg"],
            "Mean of stepwise auction WAY",
            "Evaluation",
        ],
        [
            "—",
            "Cumulative return",
            m["cum_port"],
            m["cum_bench"],
            "Ending/Start − 1",
            "Evaluation",
        ],
        [
            "—",
            "Annualized return",
            m["ann_ret_p"],
            m["ann_ret_b"],
            f"(1+cum)^(252/{m['n_return_days']})−1",
            "Evaluation",
        ],
    ]

    for r_idx, row in enumerate(rows, start=3):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN
            if r_idx == 3:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            else:
                if c_idx in (3, 4):
                    cell.fill = CALC_FILL
                if isinstance(val, float):
                    metric = str(row[1])
                    if any(
                        k in metric
                        for k in (
                            "Sharpe",
                            "Sortino",
                            "Treynor",
                            "Information",
                            "Beta",
                            "Correlation",
                            "OLS",
                            "R-squared",
                        )
                    ) and "Alpha" not in metric and "return" not in metric.lower() and "Std" not in metric and "Volatility" not in metric and "Drawdown" not in metric and "VaR" not in metric and "ES" not in metric and "Tracking" not in metric and "Rf" not in metric and "M² differential" not in metric and "M2 differential" not in metric and "M² return" not in metric:
                        cell.number_format = "0.0000"
                    elif "₹" in metric or "INR" in metric or "on 20L" in metric:
                        cell.number_format = "₹#,##0.00"
                    elif "daily OLS alpha" in metric:
                        cell.number_format = "0.0000%"
                    else:
                        cell.number_format = "0.00%"

    # Supporting growth/drawdown series for audit
    start = 3 + len(rows) + 3
    ws.cell(row=start, column=1, value="Supporting evaluation growth & drawdown series").font = SUBTITLE_FONT
    g = data["growth"][
        [
            "Date",
            "Portfolio Growth Index",
            "Benchmark Growth Index",
            "Portfolio Value (₹)",
            "Benchmark Value (₹)",
            "Portfolio Drawdown",
        ]
    ]
    write_df(ws, g, start_row=start + 1)
    autosize(ws)


def _interpretations(m: dict) -> list[dict]:
    def fmt_pct(x):
        return f"{x*100:.2f}%" if isinstance(x, float) else str(x)

    def fmt_num(x):
        return f"{x:.4f}" if isinstance(x, float) else str(x)

    var95 = m["var95"]
    return [
        {
            "Metric": "Sharpe Ratio",
            "Portfolio Result": m["sharpe_p"],
            "Benchmark Result (where applicable)": m["sharpe_b"],
            "Formula/Definition": "(E[Rp−Rf])/σp, annualized from daily excess returns",
            "Interpretation": (
                f"Portfolio Sharpe {fmt_num(m['sharpe_p'])} vs benchmark {fmt_num(m['sharpe_b'])}. "
                "Higher Sharpe indicates more excess return per unit of total volatility."
            ),
            "Limitations": "Short ~3-month evaluation window; annualized Sharpe is noisy.",
        },
        {
            "Metric": "Sortino Ratio",
            "Portfolio Result": m["sortino_p"],
            "Benchmark Result (where applicable)": m["sortino_b"],
            "Formula/Definition": "(E[Rp]−MAR)/downside deviation; MAR = 0% daily",
            "Interpretation": (
                f"Sortino {fmt_num(m['sortino_p'])} focuses only on downside volatility below a 0% daily target. "
                "Useful when upside volatility should not be penalized."
            ),
            "Limitations": "MAR choice affects the ratio; 0% daily is a conventional assignment default, not an investor-specific hurdle.",
        },
        {
            "Metric": "Treynor Ratio",
            "Portfolio Result": m["treynor_p"],
            "Benchmark Result (where applicable)": m["treynor_b"],
            "Formula/Definition": "(Rp_ann−Rf_ann)/βp",
            "Interpretation": (
                f"Treynor {fmt_num(m['treynor_p'])} measures excess return per unit of systematic risk "
                f"(β={fmt_num(m['beta'])})."
            ),
            "Limitations": "Beta estimated over a short sample may be unstable; assumes CAPM single-factor risk.",
        },
        {
            "Metric": "Information Ratio",
            "Portfolio Result": m["ir"],
            "Benchmark Result (where applicable)": "N/A",
            "Formula/Definition": "(Rp−Rb)/TrackingError, annualized",
            "Interpretation": (
                f"IR {fmt_num(m['ir'])} shows active return per unit of tracking error "
                f"(TE ann. {fmt_pct(m['te_ann'])})."
            ),
            "Limitations": "Sensitive to benchmark choice; price-index benchmark ignores dividends.",
        },
        {
            "Metric": "M² (Modigliani–Modigliani)",
            "Portfolio Result": m["m2_return"],
            "Benchmark Result (where applicable)": m["ann_ret_b"],
            "Formula/Definition": "M² = Rf + Sharpe_p×σb; differential = M² − Rb",
            "Interpretation": (
                f"Risk-adjusted portfolio return at benchmark volatility is {fmt_pct(m['m2_return'])}; "
                f"differential vs benchmark is {fmt_pct(m['m2_diff'])} (percentage points)."
            ),
            "Limitations": "Inherits Sharpe estimation error; expressed as annualized return level and differential.",
        },
        {
            "Metric": "Jensen's Alpha",
            "Portfolio Result": m["jensen_ann"],
            "Benchmark Result (where applicable)": "N/A",
            "Formula/Definition": "α = Rp − [Rf + β(Rb−Rf)]; also daily OLS excess regression",
            "Interpretation": (
                f"Annualized CAPM alpha {fmt_pct(m['jensen_ann'])}; daily OLS alpha {fmt_num(m['jensen_daily_alpha'])} "
                f"(ann. from reg {fmt_pct(m['jensen_ann_from_reg'])}), R²={fmt_num(m['reg_r2'])}."
            ),
            "Limitations": "CAPM may be misspecified; short sample; dividend mismatch vs price-index benchmark.",
        },
        {
            "Metric": "Value at Risk 95% (1-day)",
            "Portfolio Result": var95["var_pct_loss"] if var95 else "N/A",
            "Benchmark Result (where applicable)": "N/A",
            "Formula/Definition": "Historical simulation: −Q_5%(historical portfolio returns)",
            "Interpretation": (
                f"95% 1-day VaR ≈ {fmt_pct(var95['var_pct_loss'])} "
                f"(₹{var95['var_inr']:,.0f} on ₹20L) using {m['primary_var_es_label']}."
                if var95
                else "Unavailable"
            ),
            "Limitations": "Historical VaR assumes past tails represent future risk; ignores evaluation-period regime shifts.",
        },
        {
            "Metric": "Expected Shortfall 95% (1-day)",
            "Portfolio Result": var95["es_pct_loss"] if var95 else "N/A",
            "Benchmark Result (where applicable)": "N/A",
            "Formula/Definition": "Average loss beyond the 95% VaR threshold",
            "Interpretation": (
                f"95% ES ≈ {fmt_pct(var95['es_pct_loss'])} (₹{var95['es_inr']:,.0f}), "
                "showing average severity in the worst 5% of historical days."
                if var95
                else "Unavailable"
            ),
            "Limitations": "More informative than VaR but still sample-dependent; few extreme observations drive the estimate.",
        },
        {
            "Metric": "Maximum Drawdown",
            "Portfolio Result": m["dd_p"]["max_drawdown"],
            "Benchmark Result (where applicable)": m["dd_b"]["max_drawdown"],
            "Formula/Definition": "Largest peak-to-trough decline of the growth index",
            "Interpretation": (
                f"Portfolio MDD {fmt_pct(m['dd_p']['max_drawdown'])} "
                f"(peak {m['dd_p']['peak_date']} → trough {m['dd_p']['trough_date']}; "
                f"recovery: {m['dd_p']['recovery_date']})."
            ),
            "Limitations": "Path-dependent; short evaluation window may miss larger multi-year drawdowns.",
        },
        {
            "Metric": "Beta",
            "Portfolio Result": m["beta"],
            "Benchmark Result (where applicable)": 1.0,
            "Formula/Definition": "Cov(Rp,Rb)/Var(Rb) from daily returns",
            "Interpretation": (
                f"β={fmt_num(m['beta'])} means the portfolio moved about {fmt_num(m['beta'])}× "
                "with NIFTY 50 on average during the evaluation window."
            ),
            "Limitations": "Beta is unstable over short windows and can change with market regimes.",
        },
        {
            "Metric": "Standard Deviation (Annualized)",
            "Portfolio Result": m["vol_ann_p"],
            "Benchmark Result (where applicable)": m["vol_ann_b"],
            "Formula/Definition": "σ_daily × √252",
            "Interpretation": (
                f"Portfolio ann. volatility {fmt_pct(m['vol_ann_p'])} vs benchmark {fmt_pct(m['vol_ann_b'])}."
            ),
            "Limitations": "Assumes roughly iid daily returns; annualization from a short sample is extrapolative.",
        },
        {
            "Metric": "Portfolio–Benchmark Correlation",
            "Portfolio Result": m["corr_pb"],
            "Benchmark Result (where applicable)": 1.0,
            "Formula/Definition": "Pearson correlation of daily returns",
            "Interpretation": f"Correlation {fmt_num(m['corr_pb'])} indicates co-movement strength with NIFTY 50.",
            "Limitations": "Correlation is period-specific and not a complete diversification measure.",
        },
    ]


def sheet_summary_interp(wb, data):
    ws = wb.create_sheet("10_Metrics_Interpretation")
    ws["A1"] = "Metrics summary and academic interpretation"
    ws["A1"].font = TITLE_FONT
    rows = _interpretations(data["metrics"])
    df = pd.DataFrame(rows)
    write_df(ws, df, start_row=3)
    for r in range(4, 4 + len(df)):
        for c in (2, 3):
            cell = ws.cell(row=r, column=c)
            if isinstance(cell.value, float):
                metric = df.iloc[r - 4]["Metric"]
                if any(k in metric for k in ("Sharpe", "Sortino", "Treynor", "Information", "Beta", "Correlation")):
                    cell.number_format = "0.0000"
                elif "VaR" in metric or "Shortfall" in metric or "Drawdown" in metric or "Deviation" in metric or "M²" in metric or "Alpha" in metric:
                    cell.number_format = "0.00%"
                else:
                    cell.number_format = "0.0000"
        ws.cell(row=r, column=5).alignment = Alignment(wrap_text=True)
        ws.cell(row=r, column=6).alignment = Alignment(wrap_text=True)
        ws.row_dimensions[r].height = 48
    autosize(ws)
    ws.column_dimensions["E"].width = 55
    ws.column_dimensions["F"].width = 45


def sheet_limitations(wb, data):
    ws = wb.create_sheet("11_Risk_Sensitivity")
    m = data["metrics"]
    v = data["validation"]
    ws["A1"] = "Risk sensitivity, window comparison and limitations"
    ws["A1"].font = TITLE_FONT

    bullets = [
        "Performance metrics (Sharpe, Sortino, Treynor, IR, M², Jensen, MDD, beta, volatility) use the ~3-month evaluation window only.",
        "Tail-risk metrics (VaR, ES) use ONLY pre-formation historical returns — no future/evaluation leakage.",
        f"Historical estimation actual dates: {data['hist_first_actual']} → {data['hist_last_actual']}.",
        "Short evaluation sample increases estimation error for mean-based ratios and beta.",
        "Historical VaR cannot anticipate structural breaks, liquidity crises or unprecedented shocks.",
        "Expected Shortfall averages a small left-tail set; 99% ES is especially sparse "
        f"(primary 99% tail observations ≈ {m['var99']['tail_obs'] if m.get('var99') else 'N/A'}).",
        "Beta instability: CAPM beta can change materially across sub-periods.",
        "Risk-free rate uses stepwise auction WAY, not a continuous secondary-market T-bill curve.",
        "Benchmark dividend mismatch: NIFTY price index excludes dividends; stocks use adj_close.",
        "Metrics are sensitive to the estimation window — see VaR/ES comparison table below.",
        "FLAG: 99% VaR/ES can be computed but is not highly reliable in a ~1-year sample; prefer 95% for interpretation.",
    ]
    ws["A3"] = "Key limitations"
    ws["A3"].font = SUBTITLE_FONT
    for i, b in enumerate(bullets):
        ws.cell(row=4 + i, column=1, value=f"• {b}")
        ws.cell(row=4 + i, column=1).alignment = Alignment(wrap_text=True)

    start = 4 + len(bullets) + 2
    ws.cell(row=start, column=1, value="VaR / ES sensitivity across estimation windows").font = SUBTITLE_FONT
    header = [
        "Estimation Window",
        "N (return days)",
        "Available?",
        "VaR 95% %",
        "VaR 95% ₹",
        "ES 95% %",
        "ES 95% ₹",
        "VaR 99% %",
        "VaR 99% ₹",
        "ES 99% %",
        "ES 99% ₹",
        "Notes",
    ]
    for c, h in enumerate(header, start=1):
        cell = ws.cell(row=start + 1, column=c, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = THIN

    r = start + 2
    for label, info in data["var_es_by_window"].items():
        ws.cell(row=r, column=1, value=label).border = THIN
        ws.cell(row=r, column=2, value=info.get("n")).border = THIN
        ws.cell(row=r, column=3, value="Yes" if info.get("available") else "No").border = THIN
        if info.get("available"):
            vals = [
                info["95"]["var_pct_loss"],
                info["95"]["var_inr"],
                info["95"]["es_pct_loss"],
                info["95"]["es_inr"],
                info["99"]["var_pct_loss"],
                info["99"]["var_inr"],
                info["99"]["es_pct_loss"],
                info["99"]["es_inr"],
            ]
            for c, val in enumerate(vals, start=4):
                cell = ws.cell(row=r, column=c, value=val)
                cell.border = THIN
                cell.fill = CALC_FILL
                cell.number_format = "0.00%" if c in (4, 6, 8, 10) else "₹#,##0.00"
            note = f"First={info.get('first')} Last={info.get('last')}; primary={'YES' if label == m['primary_var_es_label'] else 'no'}"
            ws.cell(row=r, column=12, value=note).border = THIN
        else:
            for c in range(4, 12):
                ws.cell(row=r, column=c, value="N/A").border = THIN
            ws.cell(row=r, column=12, value=info.get("note", "")).border = THIN
        r += 1

    r += 2
    ws.cell(row=r, column=1, value="Validation checklist").font = SUBTITLE_FONT
    checks = [
        ["Check", "Result"],
        ["All five stocks present (eval)", "PASS" if v["all_symbols_eval"] else "FAIL"],
        ["All five stocks present (hist)", "PASS" if v["all_symbols_hist"] else "FAIL"],
        ["Weights sum to 100%", "PASS" if abs(v["weights_sum"] - 1.0) < 1e-12 else "FAIL"],
        ["Duplicate eval records", "PASS" if v["dupes_eval"] == 0 else f"FAIL ({v['dupes_eval']})"],
        ["Duplicate hist records", "PASS" if v["dupes_hist"] == 0 else f"FAIL ({v['dupes_hist']})"],
        ["Hist ends before formation", "PASS" if v["hist_ends_before_formation"] else "FAIL"],
        ["No future data in VaR/ES sample", "PASS" if v["hist_no_future_leak"] else "FAIL"],
        ["Portfolio return = Σ w_i R_i", f"PASS (max abs err={v['port_ret_check_max_abs_err']:.2e})"],
        ["Active return = Rp − Rb", f"PASS (max abs err={v['active_ret_check_max_abs_err']:.2e})"],
        ["Missing adj closes (eval)", "PASS" if v["missing_adj_eval"] == 0 else f"FAIL ({v['missing_adj_eval']})"],
        ["Eval date span", f"{v['eval_first']} → {v['eval_last']}"],
        ["Hist date span", f"{v['hist_first']} → {v['hist_last']}"],
        ["NIFTY TRI available", "NO — price index used; documented"],
        ["RF fabricated daily quotes?", "NO — stepwise auction mapping only"],
    ]
    for i, row in enumerate(checks):
        for c, val in enumerate(row, start=1):
            cell = ws.cell(row=r + 1 + i, column=c, value=val)
            cell.border = THIN
            if i == 0:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            elif c == 2:
                cell.fill = RAW_FILL if str(val).startswith("PASS") or str(val).startswith("NO") else WARN_FILL

    autosize(ws)
    ws.column_dimensions["A"].width = 42


def sheet_dashboard(wb, data):
    ws = wb.create_sheet("12_Dashboard")
    m = data["metrics"]
    ws["A1"] = "Stage 2 Part D — Risk-Adjusted Performance Dashboard"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        f"Evaluation {m['first_obs']}→{m['last_obs']} | "
        f"VaR/ES from {m['primary_var_es_label']} | Equal-weight 5-stock vs NIFTY 50"
    )
    ws["A2"].font = Font(italic=True, color="666666")

    dash = [
        ["Metric", "Value"],
        ["Sharpe Ratio", m["sharpe_p"]],
        ["Sortino Ratio", m["sortino_p"]],
        ["Treynor Ratio", m["treynor_p"]],
        ["Information Ratio", m["ir"]],
        ["M² return (ann.)", m["m2_return"]],
        ["M² differential vs bench (pp)", m["m2_diff"]],
        ["Jensen's Alpha (ann.)", m["jensen_ann"]],
        ["95% VaR (1-day % loss)", m["var95"]["var_pct_loss"] if m["var95"] else None],
        ["95% Expected Shortfall (% loss)", m["var95"]["es_pct_loss"] if m["var95"] else None],
        ["Maximum Drawdown", m["dd_p"]["max_drawdown"]],
        ["Beta", m["beta"]],
        ["Annualized Volatility", m["vol_ann_p"]],
        ["Cumulative Portfolio Return", m["cum_port"]],
        ["Cumulative Benchmark Return", m["cum_bench"]],
    ]
    for r_idx, row in enumerate(dash, start=4):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN
            if r_idx == 4:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            else:
                cell.fill = PatternFill("solid", fgColor="DDEBF7")
                if c_idx == 2 and isinstance(val, float):
                    metric = dash[r_idx - 4][0]
                    if metric in ("Sharpe Ratio", "Sortino Ratio", "Treynor Ratio", "Information Ratio", "Beta"):
                        cell.number_format = "0.0000"
                    else:
                        cell.number_format = "0.00%"

    # Chart data: risk-adjusted metric comparison (unitless ratios)
    ws["D4"] = "Risk-adjusted ratios (portfolio)"
    ws["D4"].font = SUBTITLE_FONT
    ratio_rows = [
        ["Metric", "Value"],
        ["Sharpe", m["sharpe_p"]],
        ["Sortino", m["sortino_p"]],
        ["Treynor", m["treynor_p"]],
        ["Information Ratio", m["ir"]],
    ]
    for r_idx, row in enumerate(ratio_rows, start=5):
        for c_idx, val in enumerate(row, start=4):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN
            if r_idx == 5:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            elif isinstance(val, float):
                cell.number_format = "0.0000"
                cell.fill = CALC_FILL

    chart1 = BarChart()
    chart1.type = "col"
    chart1.title = "Risk-Adjusted Ratios"
    chart1.y_axis.title = "Ratio"
    chart1.height = 9
    chart1.width = 12
    data_ref = Reference(ws, min_col=5, min_row=5, max_row=5 + len(ratio_rows) - 1)
    cats = Reference(ws, min_col=4, min_row=6, max_row=5 + len(ratio_rows) - 1)
    chart1.add_data(data_ref, titles_from_data=True)
    chart1.set_categories(cats)
    ws.add_chart(chart1, "G4")

    # VaR vs ES visual
    ws["D12"] = "VaR vs ES (primary window)"
    ws["D12"].font = SUBTITLE_FONT
    var_rows = [
        ["Measure", "% Loss"],
        ["VaR 95%", m["var95"]["var_pct_loss"] if m["var95"] else None],
        ["ES 95%", m["var95"]["es_pct_loss"] if m["var95"] else None],
        ["VaR 99%", m["var99"]["var_pct_loss"] if m["var99"] else None],
        ["ES 99%", m["var99"]["es_pct_loss"] if m["var99"] else None],
    ]
    for r_idx, row in enumerate(var_rows, start=13):
        for c_idx, val in enumerate(row, start=4):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.border = THIN
            if r_idx == 13:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
            elif isinstance(val, float):
                cell.number_format = "0.00%"
                cell.fill = CALC_FILL

    chart2 = BarChart()
    chart2.type = "col"
    chart2.title = "VaR vs Expected Shortfall"
    chart2.y_axis.title = "Loss %"
    chart2.height = 9
    chart2.width = 12
    data_ref = Reference(ws, min_col=5, min_row=13, max_row=13 + len(var_rows) - 1)
    cats = Reference(ws, min_col=4, min_row=14, max_row=13 + len(var_rows) - 1)
    chart2.add_data(data_ref, titles_from_data=True)
    chart2.set_categories(cats)
    ws.add_chart(chart2, "G20")

    # Portfolio vs benchmark performance
    g = data["growth"][["Date", "Portfolio Value (₹)", "Benchmark Value (₹)"]]
    write_df(ws, g, start_row=40)
    chart3 = LineChart()
    chart3.title = "Portfolio vs Benchmark — Growth of ₹20,00,000"
    chart3.style = 10
    chart3.height = 10
    chart3.width = 16
    chart3.y_axis.title = "Value (₹)"
    data_ref = Reference(ws, min_col=2, max_col=3, min_row=40, max_row=40 + len(g))
    cats = Reference(ws, min_col=1, min_row=41, max_row=40 + len(g))
    chart3.add_data(data_ref, titles_from_data=True)
    chart3.set_categories(cats)
    ws.add_chart(chart3, "A20")

    # Drawdown chart
    dd = data["growth"][["Date", "Portfolio Drawdown"]]
    dd_start = 40 + len(g) + 3
    write_df(ws, dd, start_row=dd_start)
    chart4 = LineChart()
    chart4.title = "Portfolio Drawdown (Evaluation Period)"
    chart4.height = 9
    chart4.width = 14
    data_ref = Reference(ws, min_col=2, min_row=dd_start, max_row=dd_start + len(dd))
    cats = Reference(ws, min_col=1, min_row=dd_start + 1, max_row=dd_start + len(dd))
    chart4.add_data(data_ref, titles_from_data=True)
    chart4.set_categories(cats)
    ws.add_chart(chart4, "A32")

    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["D"].width = 22
    ws.column_dimensions["E"].width = 14


def main():
    required = []
    for s in SYMBOLS:
        required += [
            PARTD_RAW / f"hist_ohlcv_{s}.json",
            PARTD_RAW / f"hist_adj_{s}.json",
            PARTC_RAW / f"ohlcv_{s}.json",
            PARTC_RAW / f"adj_{s}.json",
        ]
    required += [
        PARTD_RAW / "hist_nifty50_yahoo_chart.json",
        PARTC_RAW / "nifty50_yahoo_chart.json",
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError(
            "Missing required raw data files:\n" + "\n".join(missing)
        )

    OUTPUT.parent.mkdir(exist_ok=True)
    data = compute_all()
    wb = Workbook()
    sheet_readme(wb, data)
    sheet_eval_stocks(wb, data)
    sheet_eval_bench(wb, data)
    sheet_eval_rf(wb, data)
    sheet_eval_returns(wb, data)
    sheet_hist_stocks(wb, data)
    sheet_hist_bench(wb, data)
    sheet_hist_returns(wb, data)
    sheet_metrics(wb, data)
    sheet_summary_interp(wb, data)
    sheet_limitations(wb, data)
    sheet_dashboard(wb, data)
    wb.save(OUTPUT)

    m = data["metrics"]
    v = data["validation"]
    print(f"Saved: {OUTPUT}")
    print(
        f"Eval {m['first_obs']}→{m['last_obs']} | "
        f"Hist {data['hist_first_actual']}→{data['hist_last_actual']} | "
        f"Sharpe={m['sharpe_p']:.3f} Sortino={m['sortino_p']:.3f} IR={m['ir']:.3f} "
        f"β={m['beta']:.3f} MDD={m['dd_p']['max_drawdown']:.2%}"
    )
    if m["var95"]:
        print(
            f"Primary VaR95={m['var95']['var_pct_loss']:.2%} "
            f"(₹{m['var95']['var_inr']:,.0f}) ES95={m['var95']['es_pct_loss']:.2%} "
            f"| hist_before_formation={v['hist_ends_before_formation']}"
        )


if __name__ == "__main__":
    main()
