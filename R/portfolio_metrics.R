# Portfolio vs benchmark performance metrics (evaluation window).

compute_executive_metrics <- function(data, start = NULL, end = NULL) {
  cfg <- data$config
  growth <- filter_date_range(data$growth, start, end)
  if (is.null(growth) || nrow(growth) < 2) {
    return(list(available = FALSE, reason = "Growth series not available for selected range"))
  }

  # Growth export is already scaled to initial capital (index = value / capital).
  # If the user filters a mid-window, rebase so the first visible day becomes the new start.
  full_period <- isTRUE(min(growth$Date) == cfg$formation_date) &&
    isTRUE(max(growth$Date) == cfg$eval_end)

  if (full_period) {
    growth$Port_Growth_Rebased <- growth$Portfolio_Growth_Index
    growth$Bench_Growth_Rebased <- growth$Benchmark_Growth_Index
    growth$Port_Value_Rebased <- growth$Portfolio_Value_INR
    growth$Bench_Value_Rebased <- growth$Benchmark_Value_INR
    port_cum <- growth$Portfolio_Value_INR[nrow(growth)] / cfg$capital - 1
    bench_cum <- growth$Benchmark_Value_INR[nrow(growth)] / cfg$capital - 1
  } else {
    v0_p <- growth$Portfolio_Value_INR[1]
    v0_b <- growth$Benchmark_Value_INR[1]
    growth$Port_Value_Rebased <- cfg$capital * growth$Portfolio_Value_INR / v0_p
    growth$Bench_Value_Rebased <- cfg$capital * growth$Benchmark_Value_INR / v0_b
    growth$Port_Growth_Rebased <- growth$Port_Value_Rebased / cfg$capital
    growth$Bench_Growth_Rebased <- growth$Bench_Value_Rebased / cfg$capital
    port_cum <- growth$Port_Growth_Rebased[nrow(growth)] - 1
    bench_cum <- growth$Bench_Growth_Rebased[nrow(growth)] - 1
  }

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
