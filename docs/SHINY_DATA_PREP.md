# Stage 6 — Shiny Dashboard Data Preparation

**Do not build the dashboard yet.** This note identifies the exact files the future R Shiny app should read so metrics are computed from data, not hard-coded.

---

## Recommended inputs by dashboard section

| Dashboard section | Read these files | Notes |
|---|---|---|
| Executive overview | `data/partC/growth_export.csv`, `data/partE/contribution_summary.csv` | Cum return, active return, dates, capital |
| Holdings & rationale | `data/partB/portfolio_weights.csv` | Symbols, sectors, EW/opt weights. **Fundamental score + technical entry still missing** (Stage 1 / Part A) |
| Performance | `data/partC/daily_returns_export.csv`, `growth_export.csv`, `monthly_returns_export.csv` | Portfolio vs benchmark growth & periodic returns |
| Risk & diversification | `data/partC/risk_metrics_export.csv`, `data/partB/correlation_matrix.csv`, Part C eval correlation | Vol, beta, MDD; lookback + eval corr |
| Risk-adjusted metrics | `data/partD/Stage2_PartD_Risk_Adjusted_Analysis.xlsx` sheet `09_Risk_Adjusted_Metrics` **or** recompute from `eval_daily_returns_export.csv` | Prefer recompute in R with PerformanceAnalytics |
| Tail risk | Part D workbook sheets `09` / `11` (VaR/ES + sensitivity) | Estimation window ≠ evaluation window |
| Attribution | `data/partE/stock_level_contributions.csv`, `contribution_summary.csv` | Stock contribution only; no Brinson inputs |
| Optimization | `data/partB/baseline_vs_optimized_summary.csv`, `optimization_lookback_sensitivity.csv`, `portfolio_weights.csv` | Objective: min variance; cap 35%; long-only |
| Investor commentary | Word reports under `reports/partC`–`partE` | Narrative; not numeric source of truth |

---

## Constants the app should load (not hard-code metrics)

Define once in a config (R list / YAML), then compute:

```text
capital          = 2000000
formation_date   = 2026-08-03
eval_end         = 2026-10-30
symbols          = TECHM, KOTAKBANK, ADANIPORTS, DRREDDY, BHARTIARTL
baseline_weights = 0.20 each
benchmark_name   = NIFTY 50 Price Index
rf_source        = RBI 91-day T-Bill WAY (stepwise)
```

**Do not hard-code** Sharpe, Sortino, VaR, cumulative return, etc. Derive them from the daily return series (or read workbook calculated sheets as a cross-check only).

---

## Suggested R packages (from assignment brief)

`shiny`, `dplyr`, `ggplot2`, `quantmod`/`tidyquant`, `PerformanceAnalytics`, `PortfolioAnalytics` (optional for optimization tab), `readr`/`readxl`.

---

## Blockers before a complete dashboard

1. Stage 1 fundamental scores / valuation summary for “Holdings and rationale”.  
2. Part A technical entry signal fields (date, price, rule status).  
3. Optional: Brinson sector effects — **cannot** be added without benchmark sector weights/returns; keep stock contribution panel only.

Until (1) and (2) exist, those dashboard tiles should show “Not available — pending Stage 1 / Part A” rather than invented values.

---

## Quick consistency anchors (for app unit tests)

| Metric | Expected approx. value (entry-based) |
|---|---|
| Portfolio cumulative return | 0.073775 |
| Benchmark cumulative return | −0.069475 |
| Active return | 0.143251 |
| Ending portfolio value | 2,147,550.50 |
| TECHM contribution | 0.031541 |
| BHARTIARTL contribution (cash sleeve) | ~0.002604 |
| EW lookback ann. vol (Part B construction) | 0.1423 |
| Min-var ann. vol (Part B construction) | 0.1360 |

Formation-basis anchors are archived under `data/archive_formation_equalweight/`. See `docs/ENTRY_BASED_METHODOLOGY.md`.
