# Data validation — report issues; do not silently correct discrepancies.

validation_issue <- function(severity, message, detail = NA_character_) {
  data.frame(severity = severity, message = message, detail = detail, stringsAsFactors = FALSE)
}

validate_project_data <- function(data) {
  issues <- list()
  cfg <- data$config
  symbols <- cfg$symbols

  add <- function(sev, msg, detail = NA_character_) {
    issues[[length(issues) + 1]] <<- validation_issue(sev, msg, detail)
  }

  # Holdings present
  if (is.null(data$weights)) {
    add("ERROR", "portfolio_weights.csv could not be loaded")
  } else {
    missing_sym <- setdiff(symbols, data$weights$symbol)
    if (length(missing_sym)) {
      add("ERROR", "Not all five selected stocks present in weights", paste(missing_sym, collapse = ", "))
    }
    wsum <- sum(data$weights$equal_weight, na.rm = TRUE)
    if (abs(wsum - 1) > 1e-6) {
      add("ERROR", "Equal weights do not sum to 100%", sprintf("sum=%.8f", wsum))
    } else {
      add("OK", "Equal weights sum to 100%")
    }
    osum <- sum(data$weights$optimized_weight_minvar_35cap, na.rm = TRUE)
    if (abs(osum - 1) > 1e-4) {
      add("WARN", "Optimized weights do not sum to ~100%", sprintf("sum=%.8f", osum))
    } else {
      add("OK", "Optimized weights sum to ~100%")
    }
    if (any(data$weights$optimized_weight_minvar_35cap > 0.35 + 1e-6, na.rm = TRUE)) {
      add("ERROR", "Optimized weight exceeds 35% cap")
    } else {
      add("OK", "Optimized weights respect 35% cap")
    }
  }

  # Growth / evaluation dates
  if (is.null(data$growth)) {
    add("ERROR", "growth_export.csv could not be loaded")
  } else {
    d0 <- min(data$growth$Date, na.rm = TRUE)
    d1 <- max(data$growth$Date, na.rm = TRUE)
    if (d0 != cfg$formation_date) {
      add("WARN", "Growth start date differs from formation date",
          sprintf("found %s expected %s", d0, cfg$formation_date))
    } else {
      add("OK", "Formation date present in growth series")
    }
    if (d1 != cfg$eval_end) {
      add("WARN", "Growth end date differs from evaluation end",
          sprintf("found %s expected %s", d1, cfg$eval_end))
    } else {
      add("OK", "Evaluation end date present in growth series")
    }
    if (any(duplicated(data$growth$Date))) {
      add("ERROR", "Duplicate dates in growth series")
    }
  }

  # Returns alignment
  if (!is.null(data$eval_returns)) {
    er <- data$eval_returns
    na_port <- sum(is.na(er$Portfolio))
    add("INFO", sprintf("Evaluation return rows: %d; Portfolio NAs: %d", nrow(er), na_port))
    if (!is.null(data$growth) && "Portfolio_Daily_Return" %in% names(data$growth)) {
      merged <- merge(
        er[, c("Date", "Portfolio")],
        data$growth[, c("Date", "Portfolio_Daily_Return")],
        by = "Date", all = FALSE
      )
      merged <- merged[!is.na(merged$Portfolio) & !is.na(merged$Portfolio_Daily_Return), ]
      if (nrow(merged)) {
        max_diff <- max(abs(merged$Portfolio - merged$Portfolio_Daily_Return), na.rm = TRUE)
        if (max_diff > 1e-8) {
          add("WARN", "Portfolio returns differ between Part C growth and Part D eval exports",
              sprintf("max abs diff=%.3e", max_diff))
        } else {
          add("OK", "Portfolio returns consistent across Part C growth and Part D eval exports")
        }
      }
    }
  } else {
    add("ERROR", "Evaluation daily returns could not be loaded")
  }

  # Lookback ends before formation
  if (!is.null(data$lookback_returns)) {
    lb_end <- max(data$lookback_returns$Date, na.rm = TRUE)
    if (lb_end >= cfg$formation_date) {
      add("ERROR", "Lookback returns include formation/evaluation dates",
          sprintf("lookback end=%s", lb_end))
    } else {
      add("OK", "Lookback returns end before formation date (no future leakage into hist risk sample)")
    }
  }

  # Contribution sum check
  if (!is.null(data$contributions) && !is.null(data$contribution_summary)) {
    s <- sum(data$contributions$arithmetic_contribution)
    expected_raw <- data$contribution_summary$value[
      data$contribution_summary$measure == "sum_arithmetic_contributions"
    ]
    expected <- suppressWarnings(as.numeric(expected_raw[1]))
    if (length(expected_raw) && !is.na(expected) && abs(s - expected) > 1e-8) {
      add("WARN", "Contribution sum mismatch vs summary file",
          sprintf("computed=%.8f file=%.8f", s, expected))
    } else if (length(expected_raw) && is.na(expected)) {
      add("INFO", "Contribution summary value is non-numeric for sum check; skipped numeric compare")
    } else {
      add("OK", "Stock contributions match contribution summary")
    }
  }

  # Stage 1 / Part A availability
  if (is.null(data$fundamental_scorecard)) {
    add("INFO", "Stage 1 fundamental scorecard: Not available")
  } else {
    add("OK", "Stage 1 preliminary fundamental scorecard loaded")
  }
  if (is.null(data$valuation_framework)) {
    add("INFO", "Stage 1 valuation framework: Not available")
  } else {
    add("OK", "Stage 1 valuation framework loaded (MoS still pending intrinsic-value calculation)")
  }
  if (is.null(data$technical_entries)) {
    add("INFO", "Part A technical entry signals: Not available")
  } else {
    add("OK", "Part A technical entry summary loaded")
  }
  add("INFO", "Formal Brinson–Fachler attribution: Not performed (no benchmark sector weights/returns)")

  out <- dplyr::bind_rows(issues)
  out
}

write_validation_report <- function(issues, root = NULL) {
  if (is.null(root)) root <- find_project_root()
  path <- file.path(root, "output/tables/data_validation_report.csv")
  dir.create(dirname(path), recursive = TRUE, showWarnings = FALSE)
  readr::write_csv(issues, path)
  path
}
