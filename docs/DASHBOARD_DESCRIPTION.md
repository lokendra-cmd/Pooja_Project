# Dashboard Description & Features

## What this dashboard is

An investor-facing **R Shiny** application that presents the completed Financial Analytics Stage 2 portfolio analysis (Parts B–E) for a ₹20 lakh equal-weight five-stock NIFTY 50 portfolio formed on **3 August 2026**, evaluated through **30 October 2026**, versus the **NIFTY 50 Price Index**.

Metrics are **loaded from organized CSV/Excel exports or recalculated in R** from return series. Values are not hard-coded into the UI.

## Sections

1. **Executive Overview** — Mandate, KPI cards (cum return, active return, ending value), growth chart  
2. **Holdings** — Symbols, sectors, weights, rationale; Stage 1 / Part A fields marked Not available  
3. **Performance** — Interactive growth, daily/monthly returns, methodology note (price vs total return)  
4. **Risk & Diversification** — Vol, beta, MDD, downside, correlation heatmap, HHI, sector weights  
5. **Risk-Adjusted** — Sharpe, Sortino, Treynor, IR, M², Jensen’s Alpha with definitions  
6. **Tail Risk** — 95/99% VaR & ES from pre-formation historical simulation + disclaimer  
7. **Attribution** — Stock contributions; explicit Brinson-not-performed notice  
8. **Optimization** — Equal-weight vs Part B min-variance (35% cap) comparison  
9. **Investor Commentary** — Narrative derived from calculated results + validation table  

## Interactive filters

- Evaluation date range  
- Portfolio / Benchmark / Both series focus  
- Stock filter  
- Sector filter  
- Correlation sample (lookback vs evaluation)

## Known limitations (shown in-app)

- Stage 1 fundamental scorecard / valuation missing  
- Part A technical entry timing missing  
- Brinson–Fachler not performed  
- Short evaluation sample → noisy annualized ratios  
- Benchmark is price index; stocks use adjusted closes  
