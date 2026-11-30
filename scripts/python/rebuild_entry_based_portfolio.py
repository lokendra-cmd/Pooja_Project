#!/usr/bin/env python3
"""Rebuild Parts C–E exports using Part A technical entry dates/prices.

Methodology
-----------
- Initial capital ₹20,00,000 split into five equal sleeves of ₹4,00,000.
- A sleeve is invested only from its Part A entry date at the documented entry price.
- Sleeves with no qualifying entry remain in cash (earn daily risk-free).
- Before a stock's entry date, that sleeve is also cash (earn daily risk-free).
- Evaluation end: 2026-10-30.
- Benchmark: NIFTY 50 Price Index over the same calendar dates.
- TECHM entry ₹778 is treated on adjusted-price basis (matches split-adjusted quotes).
- ADANIPORTS stated entry ₹1875 is above 2026-09-09 high (₹1785.9); corrected to
  day close ₹1775 and documented (no silent invention of an untradeable fill).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARTC_RAW = ROOT / "data/partC/raw"
PARTD = ROOT / "data/partD"
PARTC = ROOT / "data/partC"
PARTE = ROOT / "data/partE"
PARTA = ROOT / "data/partA"

CAPITAL = 2_000_000.0
SLEEVE = CAPITAL / 5.0
SYMBOLS = ["TECHM", "KOTAKBANK", "ADANIPORTS", "DRREDDY", "BHARTIARTL"]
EVAL_START = pd.Timestamp("2026-08-03")
EVAL_END = pd.Timestamp("2026-10-30")
TD = 252

# Documented Part A entries, with ADANIPORTS price correction noted.
ENTRIES = {
    "TECHM": {"date": "2026-09-11", "price": 778.0, "basis": "adj_close", "price_note": "as documented"},
    "ADANIPORTS": {
        "date": "2026-09-09",
        "price": 1775.0,  # corrected from documented 1875 (above day high 1785.9)
        "basis": "close",
        "price_note": "documented ₹1875 above day high ₹1785.9; corrected to close ₹1775",
        "documented_price": 1875.0,
    },
    "KOTAKBANK": {"date": "2026-09-29", "price": 409.25, "basis": "close", "price_note": "as documented (day high)"},
}


def load_json_rows(path: Path) -> list[dict]:
    raw = json.loads(path.read_text())
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for k in ("data", "results", "candles"):
            if k in raw and isinstance(raw[k], list):
                return raw[k]
    raise ValueError(f"Unrecognized JSON structure: {path}")


def load_stock_panel() -> pd.DataFrame:
    frames = []
    for sym in SYMBOLS:
        rows = load_json_rows(PARTC_RAW / f"adj_{sym}.json")
        df = pd.DataFrame(rows)
        df["date"] = pd.to_datetime(df["date"])
        df = df[(df["date"] >= EVAL_START) & (df["date"] <= EVAL_END)].copy()
        df["symbol"] = sym
        frames.append(df[["date", "symbol", "close", "adj_close"]])
    return pd.concat(frames, ignore_index=True)


def load_benchmark() -> pd.Series:
    raw = json.loads((PARTC_RAW / "nifty50_yahoo_chart.json").read_text())
    result = raw["chart"]["result"][0]
    ts = pd.to_datetime(pd.Series(result["timestamp"]), unit="s").dt.tz_localize(None).dt.normalize()
    close = result["indicators"]["quote"][0]["close"]
    s = pd.Series(close, index=ts, name="benchmark_level").sort_index()
    s = s[(s.index >= EVAL_START) & (s.index <= EVAL_END)].dropna()
    return s


def load_rf_from_eval_export() -> pd.Series:
    path = PARTD / "eval_daily_returns_export.csv"
    # Prefer archived formation file if current already overwritten mid-run
    arch = ROOT / "data/archive_formation_equalweight/eval_daily_returns_export.csv"
    use = arch if arch.exists() else path
    df = pd.read_csv(use)
    df["Date"] = pd.to_datetime(df["Date"])
    col = "Risk-Free Return" if "Risk-Free Return" in df.columns else "Risk_Free_Return"
    return df.set_index("Date")[col].astype(float)


def price_col(basis: str) -> str:
    return "adj_close" if basis == "adj_close" else "close"


def build() -> dict:
    panel = load_stock_panel()
    wide_close = panel.pivot(index="date", columns="symbol", values="close").sort_index()
    wide_adj = panel.pivot(index="date", columns="symbol", values="adj_close").sort_index()
    bench = load_benchmark()
    rf = load_rf_from_eval_export()

    dates = sorted(set(wide_close.index) & set(bench.index) & set(rf.index))
    wide_close = wide_close.loc[dates]
    wide_adj = wide_adj.loc[dates]
    bench = bench.loc[dates]
    rf = rf.loc[dates]

    # Mark-to-market series per symbol sleeve
    sleeve_value = pd.DataFrame(index=dates, columns=SYMBOLS, dtype=float)
    invested = pd.DataFrame(False, index=dates, columns=SYMBOLS)
    shares = {}

    for sym in SYMBOLS:
        if sym not in ENTRIES:
            # cash entire period
            cash = SLEEVE
            vals = []
            for dt in dates:
                # compound rf on cash for the day ending dt using that day's rf
                # Use previous close value * (1+rf_t); start of first day = SLEEVE
                if not vals:
                    # formation morning capital; apply rf on first day
                    cash = cash * (1.0 + float(rf.loc[dt]))
                else:
                    cash = vals[-1] * (1.0 + float(rf.loc[dt]))
                vals.append(cash)
            sleeve_value[sym] = vals
            continue

        info = ENTRIES[sym]
        entry_dt = pd.Timestamp(info["date"])
        entry_px = float(info["price"])
        basis = info["basis"]
        px = wide_adj[sym] if basis == "adj_close" else wide_close[sym]

        vals = []
        cash = SLEEVE
        n_shares = None
        for dt in dates:
            if dt < entry_dt:
                cash = cash * (1.0 + float(rf.loc[dt]))
                vals.append(cash)
            elif dt == entry_dt:
                # Deploy accumulated cash sleeve at entry price; MTM at day close
                n_shares = cash / entry_px
                shares[sym] = n_shares
                mtm = n_shares * float(px.loc[dt])
                invested.loc[dt, sym] = True
                vals.append(mtm)
            else:
                invested.loc[dt, sym] = True
                vals.append(shares[sym] * float(px.loc[dt]))
        sleeve_value[sym] = vals

    port_value = sleeve_value.sum(axis=1)
    bench_value = CAPITAL * (bench / bench.iloc[0])

    port_ret = port_value.pct_change()
    bench_ret = bench.pct_change()
    # first day returns from capital base
    port_ret.iloc[0] = port_value.iloc[0] / CAPITAL - 1.0
    bench_ret.iloc[0] = 0.0  # start aligned at capital

    growth = pd.DataFrame(
        {
            "Date": dates,
            "Portfolio Daily Return": port_ret.values,
            "Portfolio Growth Index": (port_value / CAPITAL).values,
            "Portfolio Value (₹)": port_value.values,
            "Benchmark Daily Return": bench_ret.values,
            "Benchmark Growth Index": (bench_value / CAPITAL).values,
            "Benchmark Value (₹)": bench_value.values,
        }
    )

    # Stock daily returns for export (close-to-close on chosen basis); NA before entry
    stock_rets = {}
    for sym in SYMBOLS:
        if sym in ENTRIES:
            basis = ENTRIES[sym]["basis"]
            px = wide_adj[sym] if basis == "adj_close" else wide_close[sym]
            entry_dt = pd.Timestamp(ENTRIES[sym]["date"])
            entry_px = float(ENTRIES[sym]["price"])
            r = px.pct_change()
            # entry day return from entry price to close
            r.loc[entry_dt] = float(px.loc[entry_dt]) / entry_px - 1.0
            r.loc[r.index < entry_dt] = np.nan
            stock_rets[sym] = r
        else:
            stock_rets[sym] = pd.Series(np.nan, index=dates)

    daily = pd.DataFrame({"Date": dates})
    for sym in SYMBOLS:
        daily[f"{sym} Return"] = stock_rets[sym].reindex(dates).values
    daily["Benchmark Return"] = bench_ret.values
    daily["Risk-Free Daily Return"] = rf.reindex(dates).values
    daily["Portfolio Return"] = port_ret.values

    eval_daily = pd.DataFrame({"Date": dates})
    for sym in SYMBOLS:
        eval_daily[sym] = stock_rets[sym].reindex(dates).values
    eval_daily["Portfolio"] = port_ret.values
    eval_daily["Benchmark"] = bench_ret.values
    eval_daily["Risk-Free Return"] = rf.reindex(dates).values
    eval_daily["Active Return"] = eval_daily["Portfolio"] - eval_daily["Benchmark"]

    # Risk metrics
    p = port_ret.astype(float)
    b = bench_ret.astype(float)
    # exclude first artificial? keep all
    n = len(p)
    cum_p = float(port_value.iloc[-1] / CAPITAL - 1)
    cum_b = float(bench_value.iloc[-1] / CAPITAL - 1)
    years = n / TD
    ann_p = (1 + cum_p) ** (1 / years) - 1 if years > 0 else np.nan
    ann_b = (1 + cum_b) ** (1 / years) - 1 if years > 0 else np.nan
    vol_p = float(p.std(ddof=1) * np.sqrt(TD))
    vol_b = float(b.std(ddof=1) * np.sqrt(TD))
    beta = float(np.cov(p, b, ddof=1)[0, 1] / np.var(b, ddof=1)) if np.var(b, ddof=1) > 0 else np.nan

    def max_dd(g: pd.Series):
        peak = g.cummax()
        dd = g / peak - 1
        return float(dd.min()), dd

    g_p = port_value / CAPITAL
    g_b = bench_value / CAPITAL
    mdd_p, dd_p = max_dd(g_p)
    mdd_b, dd_b = max_dd(g_b)

    rf_d = rf.reindex(dates).astype(float)
    excess_p = p - rf_d
    excess_b = b - rf_d
    sharpe_p = float(excess_p.mean() / p.std(ddof=1) * np.sqrt(TD))
    sharpe_b = float(excess_b.mean() / b.std(ddof=1) * np.sqrt(TD))

    def downside(x, target=0.0):
        d = np.minimum(x - target, 0.0)
        return float(np.sqrt(np.mean(d**2)))

    ds_p = downside(p.values)
    ds_b = downside(b.values)
    sortino_p = float(p.mean() / ds_p * np.sqrt(TD)) if ds_p > 0 else np.nan
    sortino_b = float(b.mean() / ds_b * np.sqrt(TD)) if ds_b > 0 else np.nan
    rf_ann = float(((1 + rf_d) ** TD - 1).mean())
    treynor_p = (ann_p - rf_ann) / beta if beta not in (0, np.nan) else np.nan
    treynor_b = ann_b - rf_ann
    active = p - b
    te = float(active.std(ddof=1) * np.sqrt(TD))
    ir = float(active.mean() / active.std(ddof=1) * np.sqrt(TD)) if active.std(ddof=1) > 0 else np.nan
    m2 = rf_ann + sharpe_p * vol_b
    jensen = ann_p - (rf_ann + beta * (ann_b - rf_ann))

    risk_rows = [
        ("Return", "Cumulative return", cum_p, cum_b, "Ending/Start - 1 (entry-based portfolio)"),
        ("Return", "Annualized return", ann_p, ann_b, f"(1+cum)^(252/{n})-1; short-window caution"),
        ("Return", "Average daily return", float(p.mean()), float(b.mean()), "Arithmetic mean"),
        ("Volatility", "Daily standard deviation", float(p.std(ddof=1)), float(b.std(ddof=1)), "Sample std"),
        ("Volatility", "Annualized volatility", vol_p, vol_b, "sigma_daily * sqrt(252)"),
        ("Beta", "Portfolio beta vs benchmark", beta, 1.0, "Cov/Var daily"),
        ("Drawdown", "Maximum drawdown", mdd_p, mdd_b, "Min of value/peak - 1"),
        ("Downside", "Annualized downside deviation", ds_p * np.sqrt(TD), ds_b * np.sqrt(TD), "MAR=0 daily"),
        ("Sample", "Number of calendar return days", n, n, "Includes cash period before entries"),
        ("Sample", "First observation", str(dates[0].date()), str(dates[0].date()), ""),
        ("Sample", "Last observation", str(dates[-1].date()), str(dates[-1].date()), ""),
        ("Risk-adjusted", "Sharpe (ann.)", sharpe_p, sharpe_b, "(mean excess / vol)*sqrt(252)"),
        ("Risk-adjusted", "Sortino (ann.)", sortino_p, sortino_b, "MAR=0"),
        ("Risk-adjusted", "Treynor", treynor_p, treynor_b, "(ann excess)/beta"),
        ("Risk-adjusted", "Information Ratio (ann.)", ir, np.nan, "active/TE"),
        ("Risk-adjusted", "M2 return", m2, ann_b, "Rf + Sharpe_p*sig_b"),
        ("Risk-adjusted", "Jensen alpha (ann.)", jensen, np.nan, "CAPM plug-in"),
        ("Risk-adjusted", "Tracking error (ann.)", te, np.nan, "sd(active)*sqrt(252)"),
    ]
    risk_df = pd.DataFrame(risk_rows, columns=["category", "metric", "portfolio", "benchmark", "notes"])

    # Correlation of invested stock returns (after each entry) + portfolio/benchmark
    corr_cols = {}
    for sym in SYMBOLS:
        if sym in ENTRIES:
            corr_cols[sym] = stock_rets[sym]
    corr_cols["Portfolio"] = port_ret
    corr_cols["Benchmark"] = bench_ret
    corr_df = pd.DataFrame(corr_cols).corr()

    # Contributions: sleeve ending / start - 1, weighted by sleeve fraction of capital
    # Arithmetic contribution ≈ sleeve_weight * sleeve_return
    contrib_rows = []
    for sym in SYMBOLS:
        sleeve_end = float(sleeve_value[sym].iloc[-1])
        sleeve_ret = sleeve_end / SLEEVE - 1.0
        w = SLEEVE / CAPITAL
        contrib_rows.append(
            {
                "symbol": sym,
                "weight": w,
                "sleeve_return": sleeve_ret,
                "arithmetic_contribution": w * sleeve_ret,
                "entry_status": "entered" if sym in ENTRIES else "no_entry_cash",
                "ending_sleeve_value_inr": sleeve_end,
            }
        )
    contrib = pd.DataFrame(contrib_rows).sort_values("arithmetic_contribution", ascending=False)
    contrib["rank"] = range(1, len(contrib) + 1)

    summary = pd.DataFrame(
        [
            ("methodology", "entry_based_sleeves_20pct_cash_until_entry"),
            ("sum_arithmetic_contributions", contrib["arithmetic_contribution"].sum()),
            ("portfolio_compounded_return", cum_p),
            ("benchmark_cumulative_return", cum_b),
            ("active_return", cum_p - cum_b),
            ("annualized_tracking_error", te),
            ("ending_portfolio_value_inr", float(port_value.iloc[-1])),
            ("ending_benchmark_value_inr", float(bench_value.iloc[-1])),
            ("brinson_fachler_performed", "No — benchmark sector weights/returns unavailable"),
            (
                "weighting_convention",
                "Five 20% sleeves; deploy at Part A entry; no-entry sleeves remain cash earning daily rf",
            ),
            ("largest_positive_contributor", contrib.iloc[0]["symbol"]),
            ("lowest_contributor", contrib.iloc[-1]["symbol"]),
            (
                "adaniports_entry_price_correction",
                ENTRIES["ADANIPORTS"]["price_note"],
            ),
            ("entered_symbols", ",".join(ENTRIES.keys())),
            ("no_entry_symbols", "DRREDDY,BHARTIARTL"),
        ],
        columns=["measure", "value"],
    )

    # Update technical_entries with corrected ADANIPORTS price for consistency
    te = pd.read_csv(PARTA / "technical_entries.csv")
    te.loc[te["symbol"] == "ADANIPORTS", "entry_price_inr"] = ENTRIES["ADANIPORTS"]["price"]
    if "price_note" not in te.columns:
        te["price_note"] = ""
    for sym, info in ENTRIES.items():
        te.loc[te["symbol"] == sym, "price_note"] = info["price_note"]
    te.loc[te["symbol"].isin(["DRREDDY", "BHARTIARTL"]), "price_note"] = "no entry — sleeve remains cash"

    # Write outputs
    growth.to_csv(PARTC / "growth_export.csv", index=False)
    daily.to_csv(PARTC / "daily_returns_export.csv", index=False)
    risk_df.to_csv(PARTC / "risk_metrics_export.csv", index=False)
    corr_df.to_csv(PARTC / "evaluation_correlation_export.csv")
    eval_daily.to_csv(PARTD / "eval_daily_returns_export.csv", index=False)
    # metrics extract placeholder growth for Part D consumers
    growth[["Date", "Portfolio Growth Index", "Benchmark Growth Index", "Portfolio Value (₹)", "Benchmark Value (₹)"]].to_csv(
        PARTD / "metrics_extracted.csv", index=False
    )
    contrib.to_csv(PARTE / "stock_level_contributions.csv", index=False)
    summary.to_csv(PARTE / "contribution_summary.csv", index=False)
    te.to_csv(PARTA / "technical_entries.csv", index=False)

    method_path = ROOT / "docs/ENTRY_BASED_METHODOLOGY.md"
    method_path.write_text(
        f"""# Entry-based portfolio methodology

Rebuilt on request: returns are measured from **Part A technical entry date/price** to **30 Oct 2026**, not from 3 Aug formation for invested sleeves.

## Capital rules

- Total capital: ₹{CAPITAL:,.0f}
- Five equal sleeves of ₹{SLEEVE:,.0f} (20% each)
- **TECHM, ADANIPORTS, KOTAKBANK**: cash until entry date, then invested at entry price, marked to market through 30 Oct 2026
- **DRREDDY, BHARTIARTL**: no qualifying entry → sleeve remains **cash** (earns daily risk-free rate)
- Benchmark: NIFTY 50 Price Index over the same dates (₹20L notional)

## Entry inputs

| Symbol | Entry date | Entry price used | Basis | Note |
|---|---|---|---|---|
| TECHM | 2026-09-11 | 778.00 | adj_close | as documented |
| ADANIPORTS | 2026-09-09 | 1775.00 | close | documented 1875 was above day high 1785.9 → corrected to close |
| KOTAKBANK | 2026-09-29 | 409.25 | close | as documented (equals day high) |
| DRREDDY | — | — | cash | no entry |
| BHARTIARTL | — | — | cash | no entry |

## Key results (recomputed)

- Portfolio cumulative return: {cum_p:.4%}
- Benchmark cumulative return: {cum_b:.4%}
- Active return: {cum_p - cum_b:.4%}
- Ending portfolio value: ₹{port_value.iloc[-1]:,.2f}

Formation-basis exports were archived under `data/archive_formation_equalweight/`.
""",
        encoding="utf-8",
    )

    print("Portfolio cum return:", cum_p)
    print("Benchmark cum return:", cum_b)
    print("Active return:", cum_p - cum_b)
    print("Ending value:", float(port_value.iloc[-1]))
    print("Contributions:")
    print(contrib[["symbol", "sleeve_return", "arithmetic_contribution", "entry_status"]].to_string(index=False))
    return {"cum_p": cum_p, "cum_b": cum_b, "end": float(port_value.iloc[-1])}


if __name__ == "__main__":
    build()
