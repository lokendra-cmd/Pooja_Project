app_theme <- bs_theme(
  version = 5,
  bootswatch = "flatly",
  primary = "#0B3C5D",
  secondary = "#1F6F8B",
  success = "#1B7F4E",
  danger = "#A33B3B",
  info = "#3282B8",
  warning = "#C47E00",
  base_font = font_google("Source Sans 3"),
  heading_font = font_google("Source Serif 4"),
  "navbar-bg" = "#0B3C5D"
)

css_extras <- HTML("
  .kpi-card {
    background: linear-gradient(160deg, #f7fafc 0%, #eef5f8 100%);
    border: 1px solid #d7e3ea;
    border-left: 4px solid #1F6F8B;
    border-radius: 10px;
    padding: 1rem 1.1rem;
    height: 100%;
    box-shadow: 0 1px 2px rgba(11,60,93,0.04);
  }
  .kpi-positive { border-left-color: #1B7F4E; }
  .kpi-negative { border-left-color: #A33B3B; }
  .kpi-muted { border-left-color: #8aa0ad; }
  .kpi-title { font-size: 0.78rem; text-transform: uppercase; letter-spacing: .04em; color: #5b6b75; margin-bottom: .35rem; }
  .kpi-value { font-size: 1.45rem; font-weight: 700; color: #0B3C5D; line-height: 1.2; }
  .kpi-sub { font-size: 0.8rem; color: #667884; margin-top: .35rem; }
  .section-note {
    background: #f4f8fa; border: 1px solid #dce7ee; border-radius: 8px;
    padding: .75rem 1rem; font-size: .92rem; color: #334551; margin-bottom: 1rem;
  }
  .warn-box {
    background: #fff8e8; border: 1px solid #efd39a; border-radius: 8px;
    padding: .75rem 1rem; font-size: .9rem; color: #6a4b00; margin-bottom: 1rem;
  }
  .commentary-box {
    background: linear-gradient(180deg, #0B3C5D 0%, #134e73 100%);
    color: #f3f8fb; border-radius: 12px; padding: 1.25rem 1.4rem;
    white-space: pre-wrap; line-height: 1.55; font-size: 0.98rem;
  }
  .hero-banner {
    background: linear-gradient(120deg, #0B3C5D 0%, #1F6F8B 55%, #3282B8 100%);
    color: white; border-radius: 14px; padding: 1.4rem 1.6rem; margin-bottom: 1.2rem;
  }
  .hero-banner h2 { margin: 0 0 .35rem 0; font-size: 1.55rem; }
  .hero-banner p { margin: 0; opacity: .92; }
  .filter-bar {
    background: #fff; border: 1px solid #d7e3ea; border-radius: 12px;
    padding: .9rem 1rem; margin-bottom: 1rem;
  }
")

ui <- page_navbar(
  title = "Investor Portfolio Dashboard",
  theme = app_theme,
  fillable = TRUE,
  navbar_options = navbar_options(collapsible = TRUE),
  header = tags$head(tags$style(css_extras)),
  sidebar = sidebar(
    title = "Filters",
    width = 280,
    helpText("Filters apply to performance and risk views where date-based."),
    dateRangeInput(
      "date_range",
      "Evaluation date range",
      start = PORTFOLIO_CONFIG$formation_date,
      end = PORTFOLIO_CONFIG$eval_end,
      min = PORTFOLIO_CONFIG$formation_date,
      max = PORTFOLIO_CONFIG$eval_end
    ),
    selectInput(
      "series_view",
      "Series focus",
      choices = c(
        "Portfolio vs Benchmark" = "both",
        "Portfolio only" = "portfolio",
        "Benchmark only" = "benchmark"
      ),
      selected = "both"
    ),
    selectInput(
      "stock_filter",
      "Stock filter (holdings / contribution)",
      choices = c("All", PORTFOLIO_CONFIG$symbols),
      selected = "All"
    ),
    selectInput(
      "sector_filter",
      "Sector filter",
      choices = c("All"),
      selected = "All"
    ),
    hr(),
    tags$small(
      class = "text-muted",
      "Data loaded from organized Part B–E exports. Metrics are calculated in R — not hard-coded."
    )
  ),

  nav_panel(
    "Executive Overview",
    div(
      class = "hero-banner",
      h2("Equity Portfolio — Investor Overview")
    ),
    uiOutput("exec_kpis"),
    layout_columns(
      col_widths = c(7, 5),
      card(
        card_header("Portfolio vs Benchmark Growth"),
        maybe_spinner(plotlyOutput("exec_growth_plot", height = "360px"))
      ),
      card(
        card_header("Mandate & Methodology"),
        uiOutput("exec_mandate")
      )
    )
  ),

  nav_panel(
    "Holdings",
    div(
      class = "section-note",
      strong("Data note: "),
      "Preliminary Stage 1 scores and Part A entries are loaded from the assignment write-up. ",
      "Portfolio performance uses entry-based sleeves (invest only after technical entry; no-entry names stay cash). ",
      "ADANIPORTS documented entry ₹1875 was above that day’s high, so close ₹1775 was used (documented). ",
      "Margin of safety remains not available until intrinsic values are finished."
    ),
    layout_columns(
      col_widths = c(8, 4),
      card(
        card_header("Holdings & Investment Context"),
        maybe_spinner(DTOutput("holdings_table"))
      ),
      card(
        card_header("Equal-Weight Allocation"),
        maybe_spinner(plotlyOutput("weights_pie", height = "360px"))
      )
    )
  ),

  nav_panel(
    "Performance",
    div(
      class = "section-note",
      strong("Entry-based returns: "),
      "Stock sleeves are invested only from Part A entry date/price through 30 Oct 2026. ",
      "Before entry (and for DRREDDY/BHARTIARTL with no entry), capital earns the daily risk-free rate. ",
      uiOutput("perf_method_note")
    ),
    layout_columns(
      col_widths = c(12),
      card(
        card_header("Growth of ₹20,00,000"),
        maybe_spinner(plotlyOutput("perf_growth_plot", height = "400px"))
      )
    ),
    layout_columns(
      col_widths = c(6, 6),
      card(
        card_header("Daily Returns"),
        maybe_spinner(plotlyOutput("perf_daily_plot", height = "320px"))
      ),
      card(
        card_header("Monthly Returns"),
        maybe_spinner(plotlyOutput("perf_monthly_plot", height = "320px"))
      )
    ),
    card(
      card_header("Periodic Returns Table"),
      maybe_spinner(DTOutput("perf_monthly_table"))
    )
  ),

  nav_panel(
    "Risk & Diversification",
    uiOutput("risk_kpis"),
    layout_columns(
      col_widths = c(6, 6),
      card(
        card_header("Drawdown (Portfolio)"),
        maybe_spinner(plotlyOutput("drawdown_plot", height = "340px"))
      ),
      card(
        card_header("Correlation Heatmap"),
        selectInput("corr_source", NULL,
                    choices = c("Lookback (optimization sample)" = "lookback",
                                "Evaluation period" = "eval"),
                    selected = "lookback", width = "100%"),
        maybe_spinner(plotlyOutput("corr_heatmap", height = "300px"))
      )
    ),
    layout_columns(
      col_widths = c(6, 6),
      card(
        card_header("Sector Weights"),
        maybe_spinner(plotlyOutput("sector_div_plot", height = "300px"))
      ),
      card(
        card_header("Concentration"),
        uiOutput("concentration_text")
      )
    )
  ),

  nav_panel(
    "Risk-Adjusted",
    uiOutput("ra_kpis"),
    card(
      card_header("Metric Definitions & Interpretation"),
      maybe_spinner(DTOutput("ra_explain_table"))
    ),
    div(
      class = "section-note",
      "Ratios are annualized from a short evaluation sample (~61 return days). Treat magnitude cautiously."
    )
  ),

  nav_panel(
    "Tail Risk",
    div(
      class = "warn-box",
      strong("Important: "),
      "Historical VaR and Expected Shortfall are estimated on the pre-formation lookback sample. ",
      "They are not guaranteed predictions of future losses. Evaluation-period performance uses a different window."
    ),
    uiOutput("tail_kpis"),
    layout_columns(
      col_widths = c(7, 5),
      card(
        card_header("VaR vs Expected Shortfall"),
        maybe_spinner(plotlyOutput("tail_compare_plot", height = "360px"))
      ),
      card(
        card_header("Estimation Details"),
        uiOutput("tail_details")
      )
    )
  ),

  nav_panel(
    "Attribution",
    div(
      class = "section-note",
      textOutput("brinson_note")
    ),
    uiOutput("attr_kpis"),
    layout_columns(
      col_widths = c(7, 5),
      card(
        card_header("Stock-Level Contribution"),
        maybe_spinner(plotlyOutput("contrib_plot", height = "360px"))
      ),
      card(
        card_header("Contribution Table"),
        maybe_spinner(DTOutput("contrib_table"))
      )
    )
  ),

  nav_panel(
    "Optimization",
    div(
      class = "section-note",
      "Existing Part B minimum-variance results (long-only, 35% cap). No new optimization was run for this dashboard."
    ),
    uiOutput("opt_kpis"),
    layout_columns(
      col_widths = c(7, 5),
      card(
        card_header("Weight Comparison"),
        maybe_spinner(plotlyOutput("opt_weights_plot", height = "360px"))
      ),
      card(
        card_header("Risk / Diversification Comparison"),
        maybe_spinner(plotlyOutput("opt_risk_plot", height = "360px"))
      )
    ),
    card(
      card_header("Lookback Sensitivity"),
      maybe_spinner(DTOutput("opt_sens_table"))
    )
  ),

  nav_panel(
    "Investor Commentary",
    card(
      card_header("Concise Investor Summary (derived from calculated results)"),
      uiOutput("commentary_box")
    ),
    card(
      card_header("Data Validation Summary"),
      maybe_spinner(DTOutput("validation_table"))
    )
  ),

  nav_spacer(),
  nav_item(tags$span(
    style = "color:#c9d8e3;font-size:0.85rem;padding-right:0.75rem;",
    "NIFTY 50 Price Index benchmark · Equal-weight mandate"
  ))
)
