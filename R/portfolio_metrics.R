# Portfolio vs benchmark performance metrics (evaluation window).

compute_executive_metrics <- function(data, start = NULL, end = NULL) {
  cfg <- data$config
  growth <- filter_date_range(data$growth, start, end)
  if (is.null(growth) || nrow(growth) < 2) {
    return(list(available = FALSE, reason = "Growth series not available for selected range"))
  }

  # Ensure we start from a known base: rebase if filtered mid-period
  g0_p <- growth$Portfolio_Growth_Index[1]
  g0_b <- growth$Benchmark_Growth_Index[1]
  growth$Port_Growth_Rebased <- growth$Portfolio_Growth_Index / g0_p
  growth$Bench_Growth_Rebased <- growth$Benchmark_Growth_Index / g0_b
  growth$Port_Value_Rebased <- cfg$capital * growth$Port_Growth_Rebased
  growth$Bench_Value_Rebased <- cfg$capital * growth$Bench_Growth_Rebased

  port_cum <- cumulative_return_from_growth(growth$Port_Growth_Rebased)
  bench_cum <- cumulative_return_from_growth(growth$Bench_Growth_Rebased)
  active <- port_cum - bench_cum
  ending_value <- growth$Port_Value_Rebased[nrow(growth)]
  ending_bench <- growth$Bench_Value_Rebased[nrow(growth)]

  rets <- growth$Portfolio_Daily_Return[!is.na(growth$Portfolio_Daily_Return)]
  n_days <- length(rets)

  list(
    available = TRUE,
    objective = cfg$objective,
    formation_date = cfg$formation_date,
    evaluation_start = min(growth$Date),
    evaluation_end = max(growth$Date),
    initial_capital = cfg$capital,
    benchmark_name = cfg$benchmark_name,
    benchmark_methodology = cfg$benchmark_methodology,
    dividends_included_stocks = TRUE,
    dividends_included_benchmark = FALSE,
    portfolio_cum_return = port_cum,
    benchmark_cum_return = bench_cum,
    active_return = active,
    ending_portfolio_value = ending_value,
    ending_benchmark_value = ending_bench,
    n_return_days = n_days,
    annualized_portfolio_return = annualize_return(port_cum, n_days),
    annualized_benchmark_return = annualize_return(bench_cum, n_days),
    growth = growth
  )
}

compute_performance_tables <- function(data, start = NULL, end = NULL) {
  growth <- filter_date_range(data$growth, start, end)
  er <- filter_date_range(data$eval_returns, start, end)
  monthly <- compute_monthly_returns(growth)
  list(growth = growth, daily = er, monthly = monthly)
}
