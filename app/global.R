# Global setup for the Shiny investor dashboard.

APP_DIR <- normalizePath(getwd())
# When run from app/, project root is parent
PROJECT_ROOT <- if (basename(APP_DIR) == "app") {
  normalizePath(file.path(APP_DIR, ".."))
} else {
  APP_DIR
}

r_files <- c(
  "config.R",
  "load_data.R",
  "data_validation.R",
  "calculations.R",
  "portfolio_metrics.R",
  "risk_metrics.R",
  "optimization.R",
  "attribution.R",
  "plot_helpers.R"
)

for (f in r_files) {
  source(file.path(PROJECT_ROOT, "R", f), local = FALSE)
}

suppressPackageStartupMessages({
  library(shiny)
  library(bslib)
  library(dplyr)
  library(tidyr)
  library(ggplot2)
  library(plotly)
  library(DT)
  library(scales)
  library(lubridate)
  library(htmltools)
})

# Optional packages
has_spinner <- requireNamespace("shinycssloaders", quietly = TRUE)
has_bsicons <- requireNamespace("bsicons", quietly = TRUE)

fmt_pct <- function(x, digits = 2) {
  if (length(x) != 1 || is.na(x)) return("Not available")
  sprintf(paste0("%+.", digits, "f%%"), 100 * x)
}

fmt_pct_plain <- function(x, digits = 2) {
  if (length(x) != 1 || is.na(x)) return("Not available")
  sprintf(paste0("%.", digits, "f%%"), 100 * x)
}

fmt_num <- function(x, digits = 2) {
  if (length(x) != 1 || is.na(x)) return("Not available")
  sprintf(paste0("%.", digits, "f"), x)
}

fmt_inr <- function(x) {
  if (length(x) != 1 || is.na(x)) return("Not available")
  paste0("₹", format(round(x), big.mark = ",", scientific = FALSE))
}

kpi_card <- function(title, value, subtitle = NULL, tone = "primary") {
  tone_class <- switch(
    tone,
    positive = "kpi-positive",
    negative = "kpi-negative",
    muted = "kpi-muted",
    "kpi-primary"
  )
  div(
    class = paste("kpi-card", tone_class),
    div(class = "kpi-title", title),
    div(class = "kpi-value", value),
    if (!is.null(subtitle)) div(class = "kpi-sub", subtitle)
  )
}

maybe_spinner <- function(x) {
  if (has_spinner) shinycssloaders::withSpinner(x, type = 6, color = "#1F6F8B") else x
}

# Load once at startup
PROJECT_DATA <- load_all_data(PROJECT_ROOT)
VALIDATION_ISSUES <- validate_project_data(PROJECT_DATA)
invisible(try(write_validation_report(VALIDATION_ISSUES, PROJECT_ROOT), silent = TRUE))
