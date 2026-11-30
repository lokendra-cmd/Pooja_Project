# Portfolio configuration — mandate constants only (not performance metrics).
# Metrics must be loaded from data or calculated in R/.

PORTFOLIO_CONFIG <- list(
  capital = 2000000,
  formation_date = as.Date("2026-08-03"),
  eval_end = as.Date("2026-10-30"),
  symbols = c("TECHM", "KOTAKBANK", "ADANIPORTS", "DRREDDY", "BHARTIARTL"),
  company_names = c(
    TECHM = "Tech Mahindra Ltd.",
    KOTAKBANK = "Kotak Mahindra Bank Ltd.",
    ADANIPORTS = "Adani Ports and Special Economic Zone Ltd.",
    DRREDDY = "Dr. Reddy's Laboratories Ltd.",
    BHARTIARTL = "Bharti Airtel Ltd."
  ),
  baseline_weights = c(
    TECHM = 0.2,
    KOTAKBANK = 0.2,
    ADANIPORTS = 0.2,
    DRREDDY = 0.2,
    BHARTIARTL = 0.2
  ),
  benchmark_name = "NIFTY 50 Price Index",
  benchmark_ticker = "^NSEI",
  benchmark_methodology = paste(
    "Price index (ex-dividends).",
    "Stock returns use adjusted closes; benchmark uses index levels from Yahoo Finance."
  ),
  rf_source = "RBI 91-day T-Bill auction WAY (stepwise)",
  trading_days = 252,
  objective = paste(
    "Evaluate a five-sleeve ₹20 lakh portfolio versus the NIFTY 50 Price Index.",
    "Each 20% sleeve is invested only from its Part A technical entry date/price;",
    "sleeves with no qualifying entry remain in cash (daily risk-free).",
    "Part B optimization remains a pre-formation construction study."
  ),
  return_methodology = paste(
    "Entry-based: TECHM / ADANIPORTS / KOTAKBANK from entry date to 30 Oct 2026;",
    "DRREDDY / BHARTIARTL = cash. Formation-date equal-weight invested returns are archived."
  ),
  optimization = list(
    objective = "Minimum variance",
    constraints = "Long-only; weights sum to 100%; maximum weight 35%",
    lookback = "2025-08-01 to 2026-07-31 (pre-formation)",
    short_selling = FALSE
  )
)

# Project root: works when sourced from app/, scripts/, or project root.
find_project_root <- function() {
  candidates <- c(
    getwd(),
    if (exists("APP_DIR")) dirname(APP_DIR),
    normalizePath(file.path(getwd(), ".."), mustWork = FALSE)
  )
  for (cand in unique(candidates)) {
    if (is.na(cand) || !nzchar(cand)) next
    if (dir.exists(file.path(cand, "data")) && dir.exists(file.path(cand, "R"))) {
      return(normalizePath(cand))
    }
  }
  normalizePath(getwd())
}
