"""Validate Parts B–E and export reproducible CSVs into the organized folder.

Does not overwrite original project files. Recalculates only for validation /
export of structured data already documented in completed workbooks/reports.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]  # Financial_Analytics_Assignment/
SYMBOLS = ["TECHM", "KOTAKBANK", "ADANIPORTS", "DRREDDY", "BHARTIARTL"]
SECTORS = [
    "Information Technology",
    "Financial Services",
    "Services",
    "Healthcare",
    "Telecommunication",
]
CAPITAL = 2_000_000.0
ISSUES: list[str] = []


def _project_simplex_box(v: np.ndarray, lower: float = 0.0, upper: float = 0.35) -> np.ndarray:
    """Project onto {w: sum w = 1, lower <= w_i <= upper} via clipped simplex projection."""
    n = len(v)
    # Binary search on Lagrange multiplier for equality after clipping.
    lo, hi = float(np.min(v) - upper), float(np.max(v) - lower)
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        w = np.clip(v - mid, lower, upper)
        s = float(w.sum())
        if s > 1.0:
            lo = mid
        else:
            hi = mid
    w = np.clip(v - hi, lower, upper)
    # Tiny residual fix if clip made sum slightly off and feasible.
    if abs(w.sum() - 1.0) > 1e-10:
        free = (w > lower + 1e-12) & (w < upper - 1e-12)
        if free.any():
            w[free] += (1.0 - w.sum()) / free.sum()
            w = np.clip(w, lower, upper)
            w = w / w.sum()
        else:
            w = w / w.sum()
            w = np.clip(w, lower, upper)
            w = w / w.sum()
    return w


def min_var_weights(window_r: pd.DataFrame) -> tuple[np.ndarray, float, float]:
    """Long-only min-variance with 35% position cap (projected gradient; no scipy)."""
    cov = window_r.cov(ddof=1).values * 252
    n = cov.shape[0]
    w = np.ones(n) / n
    step = 0.05
    for _ in range(5000):
        grad = 2.0 * cov @ w
        w_new = _project_simplex_box(w - step * grad, 0.0, 0.35)
        if np.linalg.norm(w_new - w) < 1e-12:
            w = w_new
            break
        w = w_new
    mean_ann = window_r.mean().values * 252
    vol = float(np.sqrt(w @ cov @ w))
    ret = float(w @ mean_ann)
    return w, vol, ret


def find_header_row(rows: list, pred) -> int | None:
    for i, row in enumerate(rows):
        if row and pred(row):
            return i
    return None


def export_sheet_table(ws, out_csv: Path, date_pred=None) -> pd.DataFrame | None:
    rows = list(ws.iter_rows(values_only=True))
    if date_pred is None:
        date_pred = lambda r: r and str(r[0]).strip().lower() == "date"
    hidx = find_header_row(rows, date_pred)
    if hidx is None:
        return None
    header = list(rows[hidx])
    data = [list(r) for r in rows[hidx + 1 :] if r[0] is not None]
    frame = pd.DataFrame(data, columns=header)
    frame.to_csv(out_csv, index=False)
    return frame


def main() -> None:
    # ---------- Part B ----------
    rets = pd.read_csv(ROOT / "data/partB/portfolio_returns.csv")
    corr_file = pd.read_csv(ROOT / "data/partB/correlation_matrix.csv", index_col=0)
    r = rets[SYMBOLS].astype(float)
    corr_calc = r.corr()
    if not np.allclose(corr_calc.values, corr_file.loc[SYMBOLS, SYMBOLS].values, atol=1e-6):
        ISSUES.append("Part B correlation matrix mismatch between CSV and recalculation")
    else:
        print("OK Part B correlation matches recalculation")

    mean_ann = r.mean() * 252
    cov_ann = r.cov(ddof=1) * 252
    w_eq = np.array([0.20] * 5)
    port_vol_eq = float(np.sqrt(w_eq @ cov_ann.values @ w_eq))
    port_ret_eq = float(w_eq @ mean_ann.values)
    w_opt, vol_opt, ret_opt = min_var_weights(r)
    print("Equal-weight ann vol:", round(port_vol_eq, 4), "ret:", round(port_ret_eq, 4))
    print("Opt weights:", dict(zip(SYMBOLS, np.round(w_opt, 4))))
    print("Opt ann vol:", round(vol_opt, 4), "ret:", round(ret_opt, 4))

    doc_w = np.array([0.1851, 0.2416, 0.0506, 0.2149, 0.3078])
    if not np.allclose(w_opt, doc_w, atol=0.02):
        ISSUES.append(
            "Part B optimized weights differ from Word doc by >2pp: "
            f"{dict(zip(SYMBOLS, w_opt.round(4)))}"
        )
    else:
        print("OK Part B optimized weights within 2pp of Word doc")

    # Doc vols: 14.23% / 13.60%
    if abs(port_vol_eq - 0.1423) > 0.005:
        ISSUES.append(f"Part B equal-weight vol {port_vol_eq:.4f} vs doc 0.1423")
    if abs(vol_opt - 0.1360) > 0.005:
        ISSUES.append(f"Part B optimized vol {vol_opt:.4f} vs doc 0.1360")

    hhi_eq = float((w_eq**2).sum())
    hhi_opt = float((w_opt**2).sum())

    sens_rows = []
    for label, n in [("3 months", 63), ("6 months", 122), ("12 months", 245)]:
        sub = r.tail(n)
        ww, vv, rr = min_var_weights(sub)
        sens_rows.append(
            {
                "lookback": label,
                "n_obs": int(len(sub)),
                **{s: float(ww[i]) for i, s in enumerate(SYMBOLS)},
                "ann_vol": vv,
                "ann_ret": rr,
            }
        )

    pd.DataFrame(
        [
            {"metric": "capital_inr", "equal_weight": CAPITAL, "optimized": CAPITAL},
            {"metric": "weight_TECHM", "equal_weight": 0.20, "optimized": w_opt[0]},
            {"metric": "weight_KOTAKBANK", "equal_weight": 0.20, "optimized": w_opt[1]},
            {"metric": "weight_ADANIPORTS", "equal_weight": 0.20, "optimized": w_opt[2]},
            {"metric": "weight_DRREDDY", "equal_weight": 0.20, "optimized": w_opt[3]},
            {"metric": "weight_BHARTIARTL", "equal_weight": 0.20, "optimized": w_opt[4]},
            {"metric": "ann_mean_return", "equal_weight": port_ret_eq, "optimized": ret_opt},
            {"metric": "ann_volatility", "equal_weight": port_vol_eq, "optimized": vol_opt},
            {"metric": "HHI", "equal_weight": hhi_eq, "optimized": hhi_opt},
            {
                "metric": "effective_holdings",
                "equal_weight": 1 / hhi_eq,
                "optimized": 1 / hhi_opt,
            },
        ]
    ).to_csv(ROOT / "data/partB/baseline_vs_optimized_summary.csv", index=False)

    pd.DataFrame(sens_rows).to_csv(
        ROOT / "data/partB/optimization_lookback_sensitivity.csv", index=False
    )
    pd.DataFrame(
        {
            "symbol": SYMBOLS,
            "sector": SECTORS,
            "equal_weight": 0.20,
            "allocation_inr_equal": 400_000.0,
            "optimized_weight_minvar_35cap": w_opt,
            "allocation_inr_optimized": w_opt * CAPITAL,
        }
    ).to_csv(ROOT / "data/partB/portfolio_weights.csv", index=False)
    corr_calc.to_csv(ROOT / "data/partB/correlation_matrix_validated.csv")

    # ---------- Part C exports ----------
    pc = ROOT / "data/partC/Stage2_PartC_Complete_Data_and_Analysis.xlsx"
    wb = openpyxl.load_workbook(pc, data_only=True)
    daily = export_sheet_table(
        wb["05_Daily_Returns"], ROOT / "data/partC/daily_returns_export.csv"
    )
    growth = export_sheet_table(wb["06_Growth"], ROOT / "data/partC/growth_export.csv")
    export_sheet_table(wb["07_Monthly_Returns"], ROOT / "data/partC/monthly_returns_export.csv")
    export_sheet_table(
        wb["09_Correlation"],
        ROOT / "data/partC/evaluation_correlation_export.csv",
        date_pred=lambda r: r and (r[0] in SYMBOLS or str(r[0]).strip() in SYMBOLS),
    )
    # Risk metrics table
    ws = wb["08_Risk_Metrics"]
    risk_rows = []
    for row in ws.iter_rows(min_row=3, max_row=21, values_only=True):
        if row[1]:
            risk_rows.append(
                {
                    "category": row[0],
                    "metric": row[1],
                    "portfolio": row[2],
                    "benchmark": row[3],
                    "notes": row[4] if len(row) > 4 else None,
                }
            )
    pd.DataFrame(risk_rows).to_csv(ROOT / "data/partC/risk_metrics_export.csv", index=False)
    wb.close()
    if daily is None:
        ISSUES.append("Could not export Part C daily returns")
        print("FAIL Part C daily export")
        return

    print("Part C daily returns export:", daily.shape)

    # ---------- Part E from daily returns ----------
    stock_cols: dict[str, str] = {}
    for s in SYMBOLS:
        exact = [c for c in daily.columns if str(c).strip().upper() == s]
        if exact:
            stock_cols[s] = exact[0]
            continue
        # Prefer "<SYMBOL> Return" style headers from the Part C workbook.
        preferred = f"{s} Return"
        if preferred in daily.columns:
            stock_cols[s] = preferred
            continue
        matches = [
            c
            for c in daily.columns
            if str(c).upper().startswith(s)
            and "PORTFOLIO" not in str(c).upper()
            and "BENCHMARK" not in str(c).upper()
        ]
        if matches:
            stock_cols[s] = matches[0]

    if len(stock_cols) != 5:
        ISSUES.append(f"Part E could not map stock columns: {daily.columns.tolist()}")
    else:
        d = daily.copy()
        for c in stock_cols.values():
            d[c] = pd.to_numeric(d[c], errors="coerce")
        d = d.dropna(subset=list(stock_cols.values())).copy()

        contrib = {s: float(0.20 * d[stock_cols[s]].sum()) for s in SYMBOLS}
        sum_contrib = sum(contrib.values())

        pmatches = [c for c in d.columns if "Portfolio" in str(c)]
        bmatches = [
            c
            for c in d.columns
            if "Bench" in str(c) or "NIFTY" in str(c).upper() or "Benchmark" in str(c)
        ]
        if pmatches:
            pcol = pmatches[0]
            d[pcol] = pd.to_numeric(d[pcol], errors="coerce")
            port_series = d[pcol]
        else:
            pcol = "reconstructed_portfolio"
            port_series = sum(0.20 * d[stock_cols[s]] for s in SYMBOLS)
            d[pcol] = port_series

        port_cum = float((1.0 + port_series).prod() - 1.0)
        if bmatches:
            bcol = bmatches[0]
            d[bcol] = pd.to_numeric(d[bcol], errors="coerce")
            bench_cum = float((1.0 + d[bcol]).prod() - 1.0)
            active = port_cum - bench_cum
            te = float((port_series - d[bcol]).std(ddof=1) * np.sqrt(252))
        else:
            bench_cum = float("nan")
            active = float("nan")
            te = float("nan")

        parte = (
            pd.DataFrame(
                [
                    {
                        "symbol": s,
                        "weight": 0.20,
                        "arithmetic_contribution": contrib[s],
                    }
                    for s in SYMBOLS
                ]
            )
            .sort_values("arithmetic_contribution", ascending=False)
            .reset_index(drop=True)
        )
        parte["rank"] = range(1, 6)
        parte.to_csv(ROOT / "data/partE/stock_level_contributions.csv", index=False)

        pd.DataFrame(
            [
                {"measure": "sum_arithmetic_contributions", "value": sum_contrib},
                {"measure": "portfolio_compounded_return", "value": port_cum},
                {"measure": "compounding_residual", "value": port_cum - sum_contrib},
                {"measure": "benchmark_cumulative_return", "value": bench_cum},
                {"measure": "active_return", "value": active},
                {"measure": "annualized_tracking_error", "value": te},
                {
                    "measure": "ending_portfolio_value_inr",
                    "value": CAPITAL * (1.0 + port_cum),
                },
                {
                    "measure": "ending_benchmark_value_inr",
                    "value": CAPITAL * (1.0 + bench_cum) if pd.notna(bench_cum) else np.nan,
                },
                {
                    "measure": "brinson_fachler_performed",
                    "value": "No — benchmark sector weights/returns unavailable",
                },
                {
                    "measure": "weighting_convention",
                    "value": "Equal 20% with daily rebalancing convention; contribution = w * sum(daily stock returns)",
                },
                {"measure": "cash_treatment", "value": "No separate cash allocation"},
                {
                    "measure": "largest_positive_contributor",
                    "value": parte.iloc[0]["symbol"],
                },
                {
                    "measure": "lowest_contributor",
                    "value": parte.iloc[-1]["symbol"],
                },
            ]
        ).to_csv(ROOT / "data/partE/contribution_summary.csv", index=False)

        print("Part E contributions:\n", parte.to_string(index=False))
        doc_contrib = {
            "KOTAKBANK": 0.03104,
            "DRREDDY": 0.02858,
            "TECHM": 0.02029,
            "ADANIPORTS": 0.01938,
            "BHARTIARTL": 0.00180,
        }
        for s, v in doc_contrib.items():
            if abs(contrib[s] - v) > 0.002:
                ISSUES.append(f"Part E {s} contribution {contrib[s]:.5f} vs doc {v}")
        if abs(port_cum - 0.1029) > 0.002:
            ISSUES.append(f"Part E portfolio cum {port_cum:.5f} vs expected ~0.1029")
        else:
            print("OK Part E contributions match Word report within tolerance")

    # ---------- Part D extract ----------
    pd_path = ROOT / "data/partD/Stage2_PartD_Risk_Adjusted_Analysis.xlsx"
    wb = openpyxl.load_workbook(pd_path, data_only=True)
    metric_pairs = []
    for row in wb["09_Risk_Adjusted_Metrics"].iter_rows(values_only=True):
        vals = [c for c in row if c is not None]
        if len(vals) >= 2 and isinstance(vals[0], str) and isinstance(vals[1], (int, float)):
            rec = {"item": vals[0], "value": vals[1]}
            for i in range(2, min(5, len(vals))):
                rec[f"extra_{i}"] = vals[i]
            metric_pairs.append(rec)
    pd.DataFrame(metric_pairs).to_csv(ROOT / "data/partD/metrics_extracted.csv", index=False)
    # Eval returns export for Shiny
    export_sheet_table(
        wb["05_Eval_Daily_Returns"], ROOT / "data/partD/eval_daily_returns_export.csv"
    )
    wb.close()
    print("Part D metric rows extracted:", len(metric_pairs))

    # Cross-check growth ending value
    if growth is not None and len(growth):
        print("Growth last row:", growth.iloc[-1].to_dict())

    # Stage1 / PartA placeholders note
    (ROOT / "data/partA/.gitkeep").write_text("")
    (ROOT / "reports/stage1/STATUS.txt").write_text(
        "MISSING: Fundamental scorecard, valuation, margin of safety, and formal selection note.\n"
        "Available related inputs: data/stage1 ranking outputs (price-return screen only).\n"
        "Do not treat the Aug–Oct return ranking as Stage 1 fundamental value screening.\n"
    )
    (ROOT / "reports/partA/STATUS.txt").write_text(
        "MISSING: Technical analysis entry rules, EMA evidence, entry dates/prices, charts.\n"
        "Price history available in data/partC/raw and data/partB for a future historical simulation.\n"
        "Do not invent signals; compute only from documented rules and available OHLCV.\n"
    )
    (ROOT / "scripts/R/STATUS.txt").write_text(
        "No R scripts yet. Part F Shiny dashboard will be built in a later stage.\n"
    )

    log = ROOT / "docs/validation_log.txt"
    opt_w_txt = {s: round(float(w_opt[i]), 6) for i, s in enumerate(SYMBOLS)}
    lines = [
        "Validation log — Financial Analytics Assignment",
        f"Part B equal-weight ann vol={port_vol_eq:.6f}, optimized={vol_opt:.6f}",
        f"Part B optimized weights={opt_w_txt}",
        "",
        "Issues:" if ISSUES else "Issues: none critical",
        *([f"- {x}" for x in ISSUES] if ISSUES else []),
    ]
    log.write_text("\n".join(lines) + "\n")
    print("\n=== VALIDATION ISSUES ===")
    print("\n".join(ISSUES) if ISSUES else "None critical")
    print("Wrote", log)


if __name__ == "__main__":
    main()
