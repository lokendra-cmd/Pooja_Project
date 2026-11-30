# Risk, risk-adjusted and tail-risk metrics computed from return series.

ols_alpha_beta <- function(y, x) {
  df <- stats::na.omit(data.frame(y = y, x = x))
  if (nrow(df) < 5) return(list(alpha = NA_real_, beta = NA_real_, r2 = NA_real_))
  fit <- stats::lm(y ~ x, data = df)
  list(
    alpha = unname(coef(fit)[1]),
    beta = unname(coef(fit)[2]),
    r2 = summary(fit)$r.squared
  )
}

historical_var_es <- function(returns, alpha = 0.95, capital = PORTFOLIO_CONFIG$capital) {
  r <- as.numeric(returns)
  r <- r[!is.na(r)]
  n <- length(r)
  if (n < 30) {
    return(list(
      available = FALSE,
      n = n,
      alpha = alpha,
      note = "Insufficient observations for meaningful historical VaR/ES"
    ))
  }
  tail_p <- 1 - alpha
  q <- as.numeric(stats::quantile(r, probs = tail_p, names = FALSE, type = 7))
  var_pct_loss <- -q
  tail <- r[r <= q]
  es_pct_loss <- if (length(tail)) -mean(tail) else var_pct_loss
  list(
    available = TRUE,
    n = n,
    alpha = alpha,
    var_return_quantile = q,
    var_pct_loss = var_pct_loss,
    es_pct_loss = es_pct_loss,
    var_inr = var_pct_loss * capital,
    es_inr = es_pct_loss * capital,
    tail_obs = length(tail),
    sparse_tail_flag = length(tail) < 10,
    methodology = "Historical simulation on equal-weight portfolio daily simple returns",
    horizon = "1 trading day",
    convention = "Positive values = estimated loss",
    disclaimer = paste(
      "Historical VaR/ES describe the estimation sample;",
      "they are not guaranteed predictions of future losses."
    )
  )
}

equal_weight_lookback_portfolio <- function(lookback_returns) {
  if (is.null(lookback_returns)) return(NULL)
  syms <- PORTFOLIO_CONFIG$symbols
  missing <- setdiff(syms, names(lookback_returns))
  if (length(missing)) return(NULL)
  rowMeans(as.matrix(lookback_returns[, syms, drop = FALSE]), na.rm = FALSE)
}

compute_eval_risk_metrics <- function(data, start = NULL, end = NULL) {
  er <- filter_date_range(data$eval_returns, start, end)
  growth <- filter_date_range(data$growth, start, end)
  if (is.null(er) || is.null(growth)) {
    return(list(available = FALSE, reason = "Evaluation returns/growth unavailable"))
  }

  p <- er$Portfolio
  b <- er$Benchmark
  rf <- er$Risk_Free_Return
  # Drop formation-day blank portfolio returns
  ok <- !is.na(p) & !is.na(b)
  p <- p[ok]; b <- b[ok]
  rf_d <- if (!is.null(rf)) rf[ok] else rep(0, sum(ok))
  rf_d[is.na(rf_d)] <- 0
  active <- p - b
  n <- length(p)
  td <- trading_days()

  cum_p <- prod(1 + p) - 1
  cum_b <- prod(1 + b) - 1
  ann_p <- annualize_return(cum_p, n)
  ann_b <- annualize_return(cum_b, n)
  vol_d_p <- stats::sd(p)
  vol_d_b <- stats::sd(b)
  vol_ann_p <- vol_d_p * sqrt(td)
  vol_ann_b <- vol_d_b * sqrt(td)

  beta <- if (stats::var(b) > 0) stats::cov(p, b) / stats::var(b) else NA_real_
  corr_pb <- suppressWarnings(stats::cor(p, b))

  excess_p <- p - rf_d
  excess_b <- b - rf_d
  sharpe_p <- (mean(excess_p) / vol_d_p) * sqrt(td)
  sharpe_b <- (mean(excess_b) / vol_d_b) * sqrt(td)

  ds_p <- downside_deviation(p, 0)
  ds_b <- downside_deviation(b, 0)
  sortino_p <- if (ds_p > 0) (mean(p) / ds_p) * sqrt(td) else NA_real_
  sortino_b <- if (ds_b > 0) (mean(b) / ds_b) * sqrt(td) else NA_real_

  # Approximate annual Rf from mean daily rf (compounded)
  rf_ann_avg <- mean((1 + rf_d)^td - 1)
  treynor_p <- if (!is.na(beta) && beta != 0) (ann_p - rf_ann_avg) / beta else NA_real_
  treynor_b <- (ann_b - rf_ann_avg) / 1

  te_daily <- stats::sd(active)
  te_ann <- te_daily * sqrt(td)
  ir <- if (te_daily > 0) (mean(active) / te_daily) * sqrt(td) else NA_real_

  m2_return <- rf_ann_avg + sharpe_p * vol_ann_b
  m2_diff <- m2_return - ann_b

  jensen_ann <- ann_p - (rf_ann_avg + beta * (ann_b - rf_ann_avg))
  reg <- ols_alpha_beta(excess_p, excess_b)
  jensen_ann_from_reg <- if (!is.na(reg$alpha)) (1 + reg$alpha)^td - 1 else NA_real_

  mdd <- max_drawdown_series(growth$Portfolio_Growth_Index / growth$Portfolio_Growth_Index[1])
  mdd_b <- max_drawdown_series(growth$Benchmark_Growth_Index / growth$Benchmark_Growth_Index[1])

  # Diversification from weights
  w <- data$weights$equal_weight
  hhi <- sum(w^2)
  eff_n <- 1 / hhi

  list(
    available = TRUE,
    n_return_days = n,
    period_start = min(er$Date[ok], na.rm = TRUE),
    period_end = max(er$Date[ok], na.rm = TRUE),
    cum_p = cum_p,
    cum_b = cum_b,
    ann_p = ann_p,
    ann_b = ann_b,
    vol_daily_p = vol_d_p,
    vol_daily_b = vol_d_b,
    vol_ann_p = vol_ann_p,
    vol_ann_b = vol_ann_b,
    beta = beta,
    corr_pb = corr_pb,
    downside_daily_p = ds_p,
    downside_ann_p = ds_p * sqrt(td),
    downside_daily_b = ds_b,
    downside_ann_b = ds_b * sqrt(td),
    mdd_p = mdd$mdd,
    mdd_b = mdd_b$mdd,
    drawdown_p = mdd$drawdown,
    drawdown_dates = growth$Date,
    peak_date_p = if (!is.na(mdd$peak_idx)) growth$Date[mdd$peak_idx] else as.Date(NA),
    trough_date_p = if (!is.na(mdd$trough_idx)) growth$Date[mdd$trough_idx] else as.Date(NA),
    sharpe_p = sharpe_p,
    sharpe_b = sharpe_b,
    sortino_p = sortino_p,
    sortino_b = sortino_b,
    treynor_p = treynor_p,
    treynor_b = treynor_b,
    ir = ir,
    te_ann = te_ann,
    m2_return = m2_return,
    m2_diff = m2_diff,
    jensen_ann = jensen_ann,
    jensen_daily_alpha = reg$alpha,
    jensen_ann_from_reg = jensen_ann_from_reg,
    ols_beta = reg$beta,
    ols_r2 = reg$r2,
    rf_ann_avg = rf_ann_avg,
    hhi = hhi,
    effective_n = eff_n,
    concentration_note = sprintf("HHI=%.3f; effective N=%.2f of 5 holdings", hhi, eff_n)
  )
}

metric_explanations <- function() {
  data.frame(
    metric = c("Sharpe Ratio", "Sortino Ratio", "Treynor Ratio",
               "Information Ratio", "M²", "Jensen's Alpha"),
    definition = c(
      "Excess return per unit of total volatility.",
      "Return per unit of downside deviation below a 0% daily MAR.",
      "Excess return per unit of systematic risk (beta).",
      "Active return per unit of tracking error versus the benchmark.",
      "Return the portfolio would earn if volatility matched the benchmark, using its Sharpe.",
      "Return above the CAPM-required return given beta and market excess return."
    ),
    formula = c(
      "(mean(Rp − Rf) / σp) × √252",
      "(mean(Rp) / downside_dev) × √252; MAR = 0% daily",
      "(Rp_ann − Rf_ann) / βp",
      "(mean(Rp − Rb) / σ(Rp − Rb)) × √252",
      "M² = Rf_ann + Sharpe_p × σb_ann; differential = M² − Rb_ann",
      "α = Rp_ann − [Rf_ann + β(Rb_ann − Rf_ann)]"
    ),
    units = c(
      "Annualized ratio (unitless)",
      "Annualized ratio (unitless)",
      "Annualized excess return per beta",
      "Annualized ratio (unitless)",
      "Annualized return level / differential",
      "Annualized return (alpha)"
    ),
    limitation = c(
      "Short evaluation sample makes annualized Sharpe noisy.",
      "Depends on MAR choice; short sample still noisy.",
      "Sensitive to beta estimation error in a short window.",
      "Assumes active risk is stable; short window TE is unstable.",
      "Inherits Sharpe estimation error.",
      "CAPM assumptions; short-sample beta/alpha uncertainty."
    ),
    stringsAsFactors = FALSE
  )
}

compute_tail_risk <- function(data) {
  lb <- data$lookback_returns
  ew <- equal_weight_lookback_portfolio(lb)
  if (is.null(ew)) {
    return(list(
      available = FALSE,
      reason = "Lookback portfolio returns unavailable for historical VaR/ES"
    ))
  }
  dates <- lb$Date
  # Primary window aligned with Part D: ~1y pre-formation
  primary_mask <- dates >= as.Date("2025-08-03") & dates <= as.Date("2026-07-31")
  primary_rets <- ew[primary_mask]
  primary_dates <- dates[primary_mask]

  var95 <- historical_var_es(primary_rets, 0.95)
  var99 <- historical_var_es(primary_rets, 0.99)

  list(
    available = TRUE,
    estimation_period_label = "1-year lookback (2025-08-03 to 2026-07-31)",
    estimation_start = min(primary_dates),
    estimation_end = max(primary_dates),
    evaluation_period_label = "2026-08-03 to 2026-10-30 (metrics other than VaR/ES)",
    n_obs = length(primary_rets[!is.na(primary_rets)]),
    var95 = var95,
    var99 = var99,
    es95 = list(
      available = var95$available,
      es_pct_loss = var95$es_pct_loss,
      es_inr = var95$es_inr
    ),
    es99 = list(
      available = var99$available,
      es_pct_loss = var99$es_pct_loss,
      es_inr = var99$es_inr
    ),
    comparison = data.frame(
      measure = c("VaR 95%", "ES 95%", "VaR 99%", "ES 99%"),
      pct_loss = c(var95$var_pct_loss, var95$es_pct_loss, var99$var_pct_loss, var99$es_pct_loss),
      inr_loss = c(var95$var_inr, var95$es_inr, var99$var_inr, var99$es_inr),
      stringsAsFactors = FALSE
    ),
    note = paste(
      "VaR/ES use ONLY pre-formation historical equal-weight returns.",
      "Evaluation-period performance metrics use a different window.",
      "Not a prediction of future losses."
    )
  )
}
