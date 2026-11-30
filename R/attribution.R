# Contribution analysis (stock-level). Not Brinson–Fachler.

load_contribution_results <- function(data) {
  stocks <- data$contributions
  summary <- data$contribution_summary

  if (is.null(stocks) || is.null(summary)) {
    return(list(available = FALSE, reason = "Part E contribution exports not found"))
  }

  kv <- function(key) {
    hit <- summary$value[summary$measure == key]
    if (!length(hit)) return(NA)
    hit[1]
  }

  best <- as.character(kv("largest_positive_contributor"))
  worst <- as.character(kv("lowest_contributor"))
  brinson <- as.character(kv("brinson_fachler_performed"))

  list(
    available = TRUE,
    stocks = stocks,
    portfolio_cum = as_numeric_safe(kv("portfolio_compounded_return")),
    benchmark_cum = as_numeric_safe(kv("benchmark_cumulative_return")),
    active_return = as_numeric_safe(kv("active_return")),
    tracking_error = as_numeric_safe(kv("annualized_tracking_error")),
    ending_portfolio_value = as_numeric_safe(kv("ending_portfolio_value_inr")),
    ending_benchmark_value = as_numeric_safe(kv("ending_benchmark_value_inr")),
    largest_positive = best,
    lowest = worst,
    weighting_convention = as.character(kv("weighting_convention")),
    methodology = as.character(kv("methodology")),
    brinson_performed = FALSE,
    brinson_message = paste(
      "Formal Brinson–Fachler attribution was not performed because reliable",
      "benchmark constituent/sector weights and sector-return data were unavailable.",
      "Stock-level contribution analysis is presented instead (entry-based sleeves;",
      "no-entry names contribute only cash/rf return)."
    ),
    brinson_raw = brinson
  )
}

generate_investor_commentary <- function(data, exec, risk, opt, contrib, tail) {
  lines <- character()

  if (isTRUE(exec$available)) {
    lines <- c(lines, sprintf(
      "Over %s to %s, the entry-based portfolio returned %.2f%% versus %.2f%% for the %s (active return %.2f%%).",
      format(exec$evaluation_start, "%d %b %Y"),
      format(exec$evaluation_end, "%d %b %Y"),
      100 * exec$portfolio_cum_return,
      100 * exec$benchmark_cum_return,
      exec$benchmark_name,
      100 * exec$active_return
    ))
    lines <- c(lines, paste(
      "Returns for invested names are measured from Part A technical entry date/price to 30 Oct 2026.",
      "DRREDDY and BHARTIARTL had no qualifying entry, so those 20% sleeves stayed in cash."
    ))
    lines <- c(lines, sprintf(
      "₹%s initial capital grew to approximately ₹%s.",
      format(exec$initial_capital, big.mark = ",", scientific = FALSE),
      format(round(exec$ending_portfolio_value), big.mark = ",", scientific = FALSE)
    ))
  }

  if (isTRUE(contrib$available)) {
    lines <- c(lines, sprintf(
      "Largest positive contributor: %s. Lowest contributor: %s (sleeve contribution; cash sleeves earn only rf).",
      contrib$largest_positive, contrib$lowest
    ))
  }

  if (isTRUE(risk$available)) {
    lines <- c(lines, sprintf(
      "Evaluation-period annualized volatility was about %.1f%% with beta ≈ %.2f and maximum drawdown ≈ %.2f%%.",
      100 * risk$vol_ann_p, risk$beta, 100 * abs(risk$mdd_p)
    ))
    lines <- c(lines, sprintf(
      "Risk-adjusted snapshot (short sample — interpret cautiously): Sharpe %.2f, Sortino %.2f, Information Ratio %.2f, Jensen alpha (ann.) %.2f%%.",
      risk$sharpe_p, risk$sortino_p, risk$ir, 100 * risk$jensen_ann
    ))
    lines <- c(lines, sprintf(
      "Diversification: %s.", risk$concentration_note
    ))
  }

  if (isTRUE(opt$available)) {
    lines <- c(lines, sprintf(
      "Minimum-variance optimization (35%% cap, long-only) reduced lookback annualized volatility from %.2f%% to %.2f%%, with lower expected return and higher HHI concentration versus equal weight.",
      100 * opt$equal_weight$ann_volatility,
      100 * opt$optimized$ann_volatility
    ))
  }

  if (isTRUE(tail$available) && isTRUE(tail$var95$available)) {
    lines <- c(lines, sprintf(
      "Historical 1-day 95%% VaR on the pre-formation sample was about %.2f%% (≈ ₹%s on ₹20 lakh); 95%% Expected Shortfall ≈ %.2f%%. These are sample-based estimates, not forecasts.",
      100 * tail$var95$var_pct_loss,
      format(round(tail$var95$var_inr), big.mark = ",", scientific = FALSE),
      100 * tail$var95$es_pct_loss
    ))
  }

  lines <- c(lines,
    "Key limitations: Stage 1 fundamental valuation and Part A technical entry analysis are not available; the evaluation window is short (~61 return days); the benchmark is a price index while stocks use adjusted closes; formal Brinson–Fachler attribution was not performed."
  )

  paste(lines, collapse = "\n\n")
}
