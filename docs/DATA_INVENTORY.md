# Data Inventory — Financial Analytics Assignment

Generated during Phase 1 inspection. Original assignment files were not modified.

## Portfolio mandate (source of truth)

| Item | Value | Source |
|---|---|---|
| Initial capital | ₹20,00,000 | README / Part B–E exports |
| Formation date | 2026-08-03 | Part C growth/returns |
| Evaluation end | 2026-10-30 | Part C (31 Oct is Saturday) |
| Holdings (equal 20%) | TECHM, KOTAKBANK, ADANIPORTS, DRREDDY, BHARTIARTL | portfolio_weights.csv |
| Benchmark | NIFTY 50 Price Index (^NSEI) | Part C methodology |
| Risk-free | RBI 91-day T-Bill WAY (stepwise) | Part C/D daily returns |

## Final calculation sources by assignment stage

| Stage / Part | Status | Authoritative files | Notes |
|---|---|---|---|
| Stage 1 stock selection (price ranking) | Partial | `data/stage1/NIFTY50_August_October_2026_Ranking.csv`, sector summary, OHLCV folder | Price-return screen only |
| Stage 1 fundamental / valuation / MoS | **Missing** | — | Show "Not available" in dashboard |
| Part A technical entry | **Missing** | — | Show "Not available" in dashboard |
| Part B construction & optimization | Complete | `data/partB/portfolio_weights.csv`, `baseline_vs_optimized_summary.csv`, `portfolio_returns.csv`, `correlation_matrix*.csv`, `optimization_lookback_sensitivity.csv`, prices | Min-variance, 35% cap, long-only |
| Part C performance & risk | Complete | `data/partC/Stage2_PartC_Complete_Data_and_Analysis.xlsx` (+ CSV exports) | Primary workbook + exports |
| Part D risk-adjusted & tail risk | Complete | `data/partD/Stage2_PartD_Risk_Adjusted_Analysis.xlsx`, `eval_daily_returns_export.csv` | Prefer recompute from returns in R |
| Part E contribution | Complete | `data/partE/stock_level_contributions.csv`, `contribution_summary.csv` | Stock contribution; no Brinson |

## Key CSV columns (dashboard inputs)

### `data/partB/portfolio_weights.csv`
`symbol, sector, equal_weight, allocation_inr_equal, optimized_weight_minvar_35cap, allocation_inr_optimized`

### `data/partC/growth_export.csv`
`Date, Portfolio Daily Return, Portfolio Growth Index, Portfolio Value (₹), Benchmark Daily Return, Benchmark Growth Index, Benchmark Value (₹)`

### `data/partC/daily_returns_export.csv`
Stock returns + `Benchmark Return`, `Risk-Free Daily Return`, `Portfolio Return`

### `data/partC/risk_metrics_export.csv`
Category/metric table for portfolio vs benchmark (cum return, vol, beta, MDD, downside, sample dates)

### `data/partD/eval_daily_returns_export.csv`
`Date, TECHM…BHARTIARTL, Portfolio, Benchmark, Risk-Free Return, Active Return`

### `data/partE/stock_level_contributions.csv`
`symbol, weight, arithmetic_contribution, rank`

### `data/partE/contribution_summary.csv`
Active return, TE, ending values, Brinson status, best/worst contributors

## Consistency anchors (for validation tests)

| Metric | Approx. expected |
|---|---|
| Portfolio cumulative return | 0.102918 |
| Benchmark cumulative return | −0.069475 |
| Active return | 0.172394 |
| Ending portfolio value | ₹2,205,836.56 |
| KOTAKBANK contribution | 0.031039 |
| BHARTIARTL contribution | 0.001804 |
| EW lookback ann. vol | 0.1423 |
| Min-var ann. vol | 0.1360 |

## Gaps for dashboard

1. Fundamental scores / valuation / margin of safety — **Not available**
2. Technical entry date / price / signal — **Not available**
3. Formal Brinson–Fachler attribution — **Not performed** (no benchmark sector weights/returns)
4. `monthly_returns_export.csv` — referenced in docs but **not present**; use Part C Excel sheet `07_Monthly_Returns` or compute from daily returns
5. `metrics_extracted.csv` appears to be a growth-index dump, not risk-adjusted metrics — do not treat as Part D metric source

## Policy for the Shiny app

- Load metrics from files or recompute from return series.
- Never hard-code Sharpe, VaR, returns, etc.
- Never invent Stage 1 / Part A fields.
- Keep original data/report files unchanged.
