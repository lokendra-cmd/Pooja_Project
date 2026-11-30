# Core return / growth calculations from underlying series.

trading_days <- function() PORTFOLIO_CONFIG$trading_days

filter_date_range <- function(df, start = NULL, end = NULL, date_col = "Date") {
  if (is.null(df) || !nrow(df)) return(df)
  out <- df
  if (!is.null(start)) out <- out[out[[date_col]] >= as.Date(start), , drop = FALSE]
  if (!is.null(end)) out <- out[out[[date_col]] <= as.Date(end), , drop = FALSE]
  out
}

cumulative_return_from_growth <- function(growth_index) {
  g <- growth_index[!is.na(growth_index)]
  if (!length(g)) return(NA_real_)
  g[length(g)] / g[1] - 1
}

annualize_return <- function(cum_ret, n_return_days, td = trading_days()) {
  if (is.na(cum_ret) || is.na(n_return_days) || n_return_days <= 0) return(NA_real_)
  (1 + cum_ret)^(td / n_return_days) - 1
}

annualize_vol <- function(daily_returns, td = trading_days()) {
  r <- daily_returns[!is.na(daily_returns)]
  if (length(r) < 2) return(NA_real_)
  stats::sd(r) * sqrt(td)
}

downside_deviation <- function(returns, target = 0) {
  r <- returns[!is.na(returns)]
  if (!length(r)) return(NA_real_)
  downside <- pmin(r - target, 0)
  sqrt(mean(downside^2))
}

max_drawdown_series <- function(growth_index) {
  g <- as.numeric(growth_index)
  if (!length(g) || all(is.na(g))) {
    return(list(mdd = NA_real_, peak_idx = NA_integer_, trough_idx = NA_integer_,
                drawdown = rep(NA_real_, length(g))))
  }
  peak <- cummax(ifelse(is.na(g), -Inf, g))
  dd <- g / peak - 1
  trough_idx <- which.min(dd)
  # peak before trough
  peak_idx <- which.max(replace(g[seq_len(trough_idx)], is.na(g[seq_len(trough_idx)]), -Inf))
  list(mdd = min(dd, na.rm = TRUE), peak_idx = peak_idx, trough_idx = trough_idx, drawdown = dd)
}

compute_monthly_returns <- function(growth_df) {
  if (is.null(growth_df) || !nrow(growth_df)) return(NULL)
  df <- growth_df
  df$ym <- format(df$Date, "%Y-%m")
  # Use last observation each month
  last_rows <- dplyr::group_by(df, ym) |>
    dplyr::summarise(
      Date = dplyr::last(Date),
      Portfolio_Growth_Index = dplyr::last(Portfolio_Growth_Index),
      Benchmark_Growth_Index = dplyr::last(Benchmark_Growth_Index),
      Portfolio_Value_INR = dplyr::last(Portfolio_Value_INR),
      Benchmark_Value_INR = dplyr::last(Benchmark_Value_INR),
      .groups = "drop"
    )
  last_rows <- dplyr::arrange(last_rows, Date)
  last_rows$Portfolio_Monthly_Return <- c(NA, diff(last_rows$Portfolio_Growth_Index) /
    last_rows$Portfolio_Growth_Index[-nrow(last_rows)])
  # First month: from start index 1.0
  if (nrow(last_rows) >= 1) {
    first_g <- growth_df$Portfolio_Growth_Index[1]
    last_rows$Portfolio_Monthly_Return[1] <- last_rows$Portfolio_Growth_Index[1] / first_g - 1
    first_b <- growth_df$Benchmark_Growth_Index[1]
    last_rows$Benchmark_Monthly_Return <- c(
      last_rows$Benchmark_Growth_Index[1] / first_b - 1,
      diff(last_rows$Benchmark_Growth_Index) / last_rows$Benchmark_Growth_Index[-nrow(last_rows)]
    )
  }
  last_rows$Active_Monthly_Return <- last_rows$Portfolio_Monthly_Return - last_rows$Benchmark_Monthly_Return
  last_rows
}

build_holdings_table <- function(data) {
  w <- data$weights
  if (is.null(w)) return(NULL)
  s1 <- data$stage1_ranking
  sc <- data$fundamental_scorecard
  val <- data$valuation_framework
  te <- data$technical_entries

  out <- data.frame(
    symbol = w$symbol,
    company_name = w$company_name,
    sector = w$sector,
    equal_weight = w$equal_weight,
    optimized_weight = w$optimized_weight_minvar_35cap,
    allocation_inr_equal = w$allocation_inr_equal,
    fundamental_score = NA_character_,
    valuation_summary = NA_character_,
    technical_entry_date = NA_character_,
    entry_price = NA_character_,
    technical_entry_signal = NA_character_,
    entry_taken = NA_character_,
    investment_rationale = NA_character_,
    stringsAsFactors = FALSE
  )

  if (!is.null(sc)) {
    idx <- match(out$symbol, sc$symbol)
    out$fundamental_score <- ifelse(
      is.na(idx),
      "Not available",
      sprintf(
        "%.2f / 5 (rank %s) — Growth %s, Profitability %s, Fin. strength %s, Business quality %s, Valuation* %s",
        sc$preliminary_score[idx],
        sc$rank[idx],
        sc$growth[idx],
        sc$profitability[idx],
        sc$financial_strength[idx],
        sc$business_quality[idx],
        sc$valuation_provisional[idx]
      )
    )
    out$investment_rationale <- ifelse(
      is.na(idx),
      "Not available",
      as.character(sc$fundamental_interpretation[idx])
    )
  } else {
    out$fundamental_score <- "Not available — Stage 1 fundamental scorecard not completed"
    out$investment_rationale <- "Selected as equal-weight NIFTY 50 holding for Stage 2 Parts B–E analysis."
  }

  if (!is.null(val)) {
    idx <- match(out$symbol, val$symbol)
    out$valuation_summary <- ifelse(
      is.na(idx),
      "Not available",
      sprintf(
        "Primary: %s | Secondary: %s | MoS: %s",
        val$primary_valuation_method[idx],
        val$secondary_method[idx],
        val$margin_of_safety[idx]
      )
    )
  } else {
    out$valuation_summary <- "Not available — valuation / margin of safety not completed"
  }

  if (!is.null(te)) {
    idx <- match(out$symbol, te$symbol)
    out$technical_entry_date <- ifelse(
      is.na(idx) | is.na(te$entry_date[idx]),
      "—",
      format(te$entry_date[idx], "%d %b %Y")
    )
    out$entry_price <- ifelse(
      is.na(idx) | is.na(te$entry_price_inr[idx]),
      "—",
      paste0("₹", format(te$entry_price_inr[idx], big.mark = ",", trim = TRUE))
    )
    out$technical_entry_signal <- ifelse(is.na(idx), "Not available", as.character(te$technical_status[idx]))
    out$entry_taken <- ifelse(is.na(idx), "Not available", as.character(te$entry_taken[idx]))
  } else {
    out$technical_entry_date <- "Not available — Part A technical timing not completed"
    out$entry_price <- "Not available"
    out$technical_entry_signal <- "Not available — Part A technical timing not completed"
    out$entry_taken <- "Not available"
  }

  if (!is.null(s1)) {
    idx <- match(out$symbol, s1$Symbol)
    out$price_screen_rank <- s1$Rank[idx]
    out$eval_period_return_pct <- s1$`Return %`[idx]
  }
  out
}

summary_kv <- function(summary_df, key) {
  if (is.null(summary_df) || !nrow(summary_df)) return(NA)
  hit <- summary_df$value[summary_df$measure == key]
  if (!length(hit)) return(NA)
  hit[1]
}

as_numeric_safe <- function(x) {
  suppressWarnings(as.numeric(x))
}
