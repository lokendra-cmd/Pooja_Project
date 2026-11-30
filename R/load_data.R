# Data loading — reads organized assignment exports without modifying originals.

`%||%` <- function(x, y) if (is.null(x) || length(x) == 0 || (length(x) == 1 && is.na(x))) y else x

safe_read_csv <- function(path, ...) {
  if (!file.exists(path)) {
    warning("Missing file: ", path)
    return(NULL)
  }
  readr::read_csv(path, show_col_types = FALSE, ...)
}

normalize_colnames <- function(df) {
  names(df) <- gsub("\u20b9", "INR", names(df))
  names(df) <- gsub("\\(INR\\)", "INR", names(df))
  names(df) <- gsub("[^A-Za-z0-9_]+", "_", names(df))
  names(df) <- gsub("^_|_$", "", names(df))
  names(df) <- gsub("_+", "_", names(df))
  df
}

parse_date_col <- function(x) {
  if (inherits(x, "Date")) return(x)
  as.Date(x)
}

load_portfolio_weights <- function(root) {
  path <- file.path(root, "data/partB/portfolio_weights.csv")
  df <- safe_read_csv(path)
  if (is.null(df)) return(NULL)
  df$company_name <- unname(PORTFOLIO_CONFIG$company_names[df$symbol])
  df
}

load_growth <- function(root) {
  path <- file.path(root, "data/partC/growth_export.csv")
  df <- safe_read_csv(path)
  if (is.null(df)) return(NULL)
  df <- normalize_colnames(df)
  # Expected after normalize:
  # Date, Portfolio_Daily_Return, Portfolio_Growth_Index, Portfolio_Value_INR,
  # Benchmark_Daily_Return, Benchmark_Growth_Index, Benchmark_Value_INR
  df$Date <- parse_date_col(df$Date)
  df
}

load_eval_returns <- function(root) {
  path <- file.path(root, "data/partD/eval_daily_returns_export.csv")
  df <- safe_read_csv(path)
  if (is.null(df)) {
    path <- file.path(root, "data/partC/daily_returns_export.csv")
    df <- safe_read_csv(path)
    if (is.null(df)) return(NULL)
    df <- normalize_colnames(df)
    # Map Part C naming
    rename_map <- c(
      "TECHM_Return" = "TECHM",
      "KOTAKBANK_Return" = "KOTAKBANK",
      "ADANIPORTS_Return" = "ADANIPORTS",
      "DRREDDY_Return" = "DRREDDY",
      "BHARTIARTL_Return" = "BHARTIARTL",
      "Benchmark_Return" = "Benchmark",
      "Risk_Free_Daily_Return" = "Risk_Free_Return",
      "Portfolio_Return" = "Portfolio"
    )
    for (nm in names(rename_map)) {
      if (nm %in% names(df)) names(df)[names(df) == nm] <- rename_map[[nm]]
    }
  } else {
    df <- normalize_colnames(df)
    if ("Risk_Free_Return" %in% names(df) == FALSE && "Risk_Free_Return" %in% names(normalize_colnames(df))) {
      # already normalized
    }
  }
  df$Date <- parse_date_col(df$Date)
  if ("Active_Return" %in% names(df) == FALSE && all(c("Portfolio", "Benchmark") %in% names(df))) {
    df$Active_Return <- df$Portfolio - df$Benchmark
  }
  df
}

load_risk_metrics_table <- function(root) {
  path <- file.path(root, "data/partC/risk_metrics_export.csv")
  df <- safe_read_csv(path)
  if (is.null(df)) return(NULL)
  # Drop duplicate header row if present
  if (nrow(df) > 0 && tolower(as.character(df$category[1])) == "category") {
    df <- df[-1, , drop = FALSE]
  }
  df$portfolio <- suppressWarnings(as.numeric(df$portfolio))
  df$benchmark <- suppressWarnings(as.numeric(df$benchmark))
  df
}

load_correlation_lookback <- function(root) {
  path <- file.path(root, "data/partB/correlation_matrix_validated.csv")
  if (!file.exists(path)) path <- file.path(root, "data/partB/correlation_matrix.csv")
  if (!file.exists(path)) return(NULL)
  df <- utils::read.csv(path, check.names = FALSE, stringsAsFactors = FALSE)
  rn <- df[[1]]
  mat <- as.matrix(df[, -1, drop = FALSE])
  storage.mode(mat) <- "numeric"
  rownames(mat) <- rn
  mat
}

load_correlation_eval <- function(root) {
  path <- file.path(root, "data/partC/evaluation_correlation_export.csv")
  if (!file.exists(path)) return(NULL)
  # Headerless export: first col = label, remaining cols = correlations
  # Columns align with rows: stocks, Portfolio, Benchmark (7 x 7 block)
  df <- utils::read.csv(path, header = FALSE, stringsAsFactors = FALSE, check.names = FALSE)
  # Drop non-numeric annotation rows
  keep_rows <- !is.na(suppressWarnings(as.numeric(df[[2]]))) | df[[2]] == "1" | df[[2]] == "1.0"
  df <- df[keep_rows, , drop = FALSE]
  if (!nrow(df)) return(NULL)
  rn <- df[[1]]
  mat <- as.matrix(df[, -1, drop = FALSE])
  storage.mode(mat) <- "numeric"
  rownames(mat) <- rn
  n <- min(nrow(mat), ncol(mat))
  mat <- mat[seq_len(n), seq_len(n), drop = FALSE]
  colnames(mat) <- rownames(mat)
  mat
}

load_lookback_returns <- function(root) {
  path <- file.path(root, "data/partB/portfolio_returns.csv")
  df <- safe_read_csv(path)
  if (is.null(df)) return(NULL)
  df$Date <- parse_date_col(df$Date)
  df
}

load_optimization_summary <- function(root) {
  path <- file.path(root, "data/partB/baseline_vs_optimized_summary.csv")
  safe_read_csv(path)
}

load_optimization_sensitivity <- function(root) {
  path <- file.path(root, "data/partB/optimization_lookback_sensitivity.csv")
  safe_read_csv(path)
}

load_contributions <- function(root) {
  list(
    stocks = safe_read_csv(file.path(root, "data/partE/stock_level_contributions.csv")),
    summary = safe_read_csv(file.path(root, "data/partE/contribution_summary.csv"))
  )
}

load_stage1_ranking <- function(root) {
  path <- file.path(root, "data/stage1/NIFTY50_August_October_2026_Ranking.csv")
  safe_read_csv(path)
}

load_fundamental_scorecard <- function(root) {
  path <- file.path(root, "data/stage1/fundamental_scorecard.csv")
  safe_read_csv(path)
}

load_valuation_framework <- function(root) {
  path <- file.path(root, "data/stage1/valuation_framework.csv")
  safe_read_csv(path)
}

load_technical_entries <- function(root) {
  path <- file.path(root, "data/partA/technical_entries.csv")
  df <- safe_read_csv(path)
  if (is.null(df)) return(NULL)
  df$entry_date <- suppressWarnings(as.Date(df$entry_date))
  df
}

load_all_data <- function(root = NULL) {
  if (is.null(root)) root <- find_project_root()
  root <- normalizePath(root)

  weights <- load_portfolio_weights(root)
  growth <- load_growth(root)
  eval_returns <- load_eval_returns(root)
  risk_table <- load_risk_metrics_table(root)
  corr_lb <- load_correlation_lookback(root)
  corr_ev <- load_correlation_eval(root)
  lookback <- load_lookback_returns(root)
  opt_summary <- load_optimization_summary(root)
  opt_sens <- load_optimization_sensitivity(root)
  contrib <- load_contributions(root)
  stage1 <- load_stage1_ranking(root)
  scorecard <- load_fundamental_scorecard(root)
  valuation <- load_valuation_framework(root)
  technical <- load_technical_entries(root)

  list(
    root = root,
    config = PORTFOLIO_CONFIG,
    weights = weights,
    growth = growth,
    eval_returns = eval_returns,
    risk_table = risk_table,
    corr_lookback = corr_lb,
    corr_eval = corr_ev,
    lookback_returns = lookback,
    opt_summary = opt_summary,
    opt_sensitivity = opt_sens,
    contributions = contrib$stocks,
    contribution_summary = contrib$summary,
    stage1_ranking = stage1,
    fundamental_scorecard = scorecard,
    valuation_framework = valuation,
    technical_entries = technical
  )
}
