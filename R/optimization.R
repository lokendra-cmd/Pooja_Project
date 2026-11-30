# Portfolio optimization presentation — reuse existing Part B results.

load_optimization_results <- function(data) {
  cfg <- data$config
  w <- data$weights
  summary <- data$opt_summary
  sens <- data$opt_sensitivity

  if (is.null(w) || is.null(summary)) {
    return(list(
      available = FALSE,
      reason = "Part B optimization exports not found"
    ))
  }

  get_metric <- function(name, col = "equal_weight") {
    hit <- summary[[col]][summary$metric == name]
    if (!length(hit)) return(NA_real_)
    as.numeric(hit[1])
  }

  weights_df <- data.frame(
    symbol = w$symbol,
    sector = w$sector,
    equal_weight = w$equal_weight,
    optimized_weight = w$optimized_weight_minvar_35cap,
    stringsAsFactors = FALSE
  )

  list(
    available = TRUE,
    objective = cfg$optimization$objective,
    constraints = cfg$optimization$constraints,
    lookback = cfg$optimization$lookback,
    short_selling = cfg$optimization$short_selling,
    weights = weights_df,
    equal_weight = list(
      ann_mean_return = get_metric("ann_mean_return", "equal_weight"),
      ann_volatility = get_metric("ann_volatility", "equal_weight"),
      HHI = get_metric("HHI", "equal_weight"),
      effective_holdings = get_metric("effective_holdings", "equal_weight")
    ),
    optimized = list(
      ann_mean_return = get_metric("ann_mean_return", "optimized"),
      ann_volatility = get_metric("ann_volatility", "optimized"),
      HHI = get_metric("HHI", "optimized"),
      effective_holdings = get_metric("effective_holdings", "optimized")
    ),
    sensitivity = sens,
    note = paste(
      "Optimization results are taken from completed Part B exports.",
      "No new optimizer was run for the dashboard."
    )
  )
}
