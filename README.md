# Financial Analytics Assignment — R Investor Dashboard

Sri Balaji University, Pune (SBUP)  
Equity Portfolio Construction, Performance Attribution and **R Shiny Investor Dashboard**

This project reuses your completed Python / Excel / CSV work and presents it in an interactive R Shiny dashboard. Original assignment data files are **not overwritten**.

---

## In simple terms

- **R** = the programming language used for the financial calculations and the dashboard.
- **RStudio** (optional) = a friendly window to open the project and run R.
- **Shiny** = the package that turns R code into an interactive website-style dashboard on your computer.

---

## Portfolio mandate

| Item | Value |
|---|---|
| Initial capital | ₹20,00,000 |
| Formation date | 3 August 2026 |
| Evaluation window | 3 August 2026 → 30 October 2026 |
| Stocks (equal weight 20%) | TECHM, KOTAKBANK, ADANIPORTS, DRREDDY, BHARTIARTL |
| Benchmark | NIFTY 50 **Price Index** |
| Risk-free rate | RBI 91-day T-Bill auction WAY (stepwise) |

---

## Project structure

```
Financial_Analytics_Assignment/
├── data/                 # Existing Stage 1 / Parts A–E data (unchanged originals)
├── R/                    # Data load, validation, metrics, attribution helpers
├── app/                  # Shiny dashboard (global.R, ui.R, server.R)
├── scripts/
│   ├── run_app.R         # Easy launcher
│   └── python/           # Original Python builders (reference)
├── reports/              # Word reports + status notes
├── output/
│   ├── tables/           # Validation report
│   └── dashboard_screenshots/
├── tests/test_metrics.R
├── docs/                 # Inventory, deployment, dashboard description
├── Financial_Analytics_Assignment.Rproj
└── README.md
```

---

## How to run the dashboard (beginner steps)

### 1. Confirm R is installed

In Terminal:

```bash
R --version
```

You should see **R version 4.6.x**.

### 2. Open the project

**Option A — RStudio (recommended if installed)**  
1. Open RStudio.  
2. File → Open Project…  
3. Choose `Financial_Analytics_Assignment.Rproj`.

**Option B — Terminal only**  
```bash
cd "/Users/lokendra/R Project/Financial_Analytics_Assignment"
```

### 3. Install packages (only if needed)

In R console:

```r
pkgs <- c(
  "shiny","bslib","bsicons","ggplot2","dplyr","tidyr","readr","readxl",
  "DT","plotly","xts","zoo","lubridate","scales","shinyWidgets",
  "shinycssloaders","testthat","htmltools","stringr","tibble","purrr",
  "corrplot","PerformanceAnalytics","renv"
)
install.packages(pkgs, dependencies = NA)
```

### 4. Start the app (easiest method)

In R / RStudio:

```r
source("scripts/run_app.R")
```

Or:

```r
shiny::runApp("app")
```

A browser window should open with the Investor Portfolio Dashboard.

### 5. Stop the app

- In RStudio: click the red **Stop** button, or press **Esc** in the console.  
- In Terminal: press **Ctrl + C**.

### 6. Restart

Run `source("scripts/run_app.R")` again.

### 7. If you see an error

1. Read the red error text in the R console.  
2. Most common fix: install missing packages (step 3).  
3. Make sure your working directory is the project folder (it contains `app/` and `data/`).  
4. Re-run the validation tests:

```r
source("tests/test_metrics.R")   # or testthat::test_file("tests/test_metrics.R")
```

---

## Dashboard sections

1. Executive Overview  
2. Holdings (Stage 1 / Part A fields show **Not available** where data is missing)  
3. Performance  
4. Risk & Diversification  
5. Risk-Adjusted metrics  
6. Tail Risk (VaR / ES — historical estimates, not forecasts)  
7. Attribution (stock contribution; **not** Brinson–Fachler)  
8. Optimization (existing Part B min-variance results)  
9. Investor Commentary + validation table  

Filters: date range, portfolio/benchmark focus, stock, sector.

---

## What is complete vs missing

| Section | Status |
|---|---|
| Parts B–E metrics & dashboard | Complete |
| Stage 1 fundamental scorecard / valuation | Missing → shown as Not available |
| Part A technical entry timing | Missing → shown as Not available |
| Brinson–Fachler attribution | Not performed (disclosed in app) |

See `docs/DATA_INVENTORY.md` and `docs/DASHBOARD_DESCRIPTION.md`.

---

## Free online deployment

Recommended for a student presentation: **Posit Connect Cloud** free plan (up to 5 apps).

Full steps: `docs/DEPLOYMENT.md`

I cannot create your Posit/GitHub account or use your login without permission. After you create an account, say **“help me deploy”** and we can finish publishing together.

---

## Files useful for submission

- This README  
- `app/` (Shiny dashboard)  
- `R/` (calculation code)  
- `data/` (organized exports used by the app)  
- `output/dashboard_screenshots/`  
- `output/tables/data_validation_report.csv`  
- `docs/DATA_INVENTORY.md`, `docs/DASHBOARD_DESCRIPTION.md`, `docs/DEPLOYMENT.md`  
- `reports/` (existing Word reports)  
- `tests/test_metrics.R`

---

## Key verified results (entry-based; from data, not hard-coded)

Performance uses **Part A entry dates/prices → 30 Oct 2026**.  
No-entry stocks (DRREDDY, BHARTIARTL) stay in **cash**.

- Portfolio cumulative return ≈ **+7.38%**  
- Benchmark cumulative return ≈ **−6.95%**  
- Active return ≈ **+14.33%**  
- Ending value ≈ **₹21,47,550**  
- Best contributor: **TECHM**; cash sleeves: DRREDDY & BHARTIARTL  
- Part B construction study (lookback): EW ann. vol ≈ **14.23%**; min-var ≈ **13.60%**  

See `docs/ENTRY_BASED_METHODOLOGY.md`.
