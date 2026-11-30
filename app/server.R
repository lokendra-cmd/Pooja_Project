server <- function(input, output, session) {

  # Populate sector choices from weights
  observe({
    sectors <- sort(unique(PROJECT_DATA$weights$sector))
    updateSelectInput(session, "sector_filter",
                      choices = c("All", sectors), selected = "All")
  })

  date_start <- reactive(as.Date(input$date_range[1]))
  date_end <- reactive(as.Date(input$date_range[2]))

  exec <- reactive(compute_executive_metrics(PROJECT_DATA, date_start(), date_end()))
  perf <- reactive(compute_performance_tables(PROJECT_DATA, date_start(), date_end()))
  risk <- reactive(compute_eval_risk_metrics(PROJECT_DATA, date_start(), date_end()))
  tail_risk <- reactive(compute_tail_risk(PROJECT_DATA))
  opt <- reactive(load_optimization_results(PROJECT_DATA))
  contrib <- reactive(load_contribution_results(PROJECT_DATA))

  holdings_filtered <- reactive({
    h <- build_holdings_table(PROJECT_DATA)
    if (is.null(h)) return(NULL)
    if (!is.null(input$stock_filter) && input$stock_filter != "All") {
      h <- h[h$symbol == input$stock_filter, , drop = FALSE]
    }
    if (!is.null(input$sector_filter) && input$sector_filter != "All") {
      h <- h[h$sector == input$sector_filter, , drop = FALSE]
    }
    h
  })

  # ---- Executive ----
  output$exec_kpis <- renderUI({
    e <- exec()
    if (!isTRUE(e$available)) {
      return(div(class = "warn-box", e$reason %||% "Executive metrics unavailable"))
    }
    layout_column_wrap(
      width = 1 / 4,
      kpi_card("Portfolio Cum. Return", fmt_pct(e$portfolio_cum_return),
               tone = if (e$portfolio_cum_return >= 0) "positive" else "negative"),
      kpi_card("Benchmark Cum. Return", fmt_pct(e$benchmark_cum_return),
               tone = if (e$benchmark_cum_return >= 0) "positive" else "negative"),
      kpi_card("Active Return", fmt_pct(e$active_return),
               tone = if (e$active_return >= 0) "positive" else "negative"),
      kpi_card("Ending Portfolio Value", fmt_inr(e$ending_portfolio_value),
               subtitle = paste("Initial", fmt_inr(e$initial_capital)))
    )
  })

  output$exec_mandate <- renderUI({
    e <- exec()
    cfg <- PROJECT_DATA$config
    tagList(
      tags$p(tags$strong("Objective: "), cfg$objective),
      tags$ul(
        tags$li(tags$strong("Formation date: "), format(cfg$formation_date, "%d %b %Y")),
        tags$li(tags$strong("Selected range: "),
                paste(format(date_start(), "%d %b %Y"), "→", format(date_end(), "%d %b %Y"))),
        tags$li(tags$strong("Initial capital: "), fmt_inr(cfg$capital)),
        tags$li(tags$strong("Benchmark: "), cfg$benchmark_name),
        tags$li(tags$strong("Methodology: "), cfg$benchmark_methodology),
        tags$li(tags$strong("Risk-free: "), cfg$rf_source),
        tags$li(tags$strong("Holdings: "), paste(cfg$symbols, collapse = ", "))
      )
    )
  })

  output$exec_growth_plot <- renderPlotly({
    e <- exec()
    req(isTRUE(e$available))
    g <- e$growth
    plot_growth(g, input$series_view)
  })

  # ---- Holdings ----
  output$holdings_table <- renderDT({
    h <- holdings_filtered()
    req(h)
    show <- h[, c(
      "symbol", "company_name", "sector", "equal_weight", "optimized_weight",
      "fundamental_score", "valuation_summary", "technical_entry_date",
      "entry_price", "technical_entry_signal", "entry_taken", "investment_rationale"
    )]
    show$equal_weight <- scales::percent(show$equal_weight, accuracy = 0.1)
    show$optimized_weight <- scales::percent(show$optimized_weight, accuracy = 0.01)
    datatable(
      show,
      rownames = FALSE,
      filter = "top",
      options = list(pageLength = 10, scrollX = TRUE),
      colnames = c(
        "Symbol", "Company", "Sector", "EW Weight", "Opt. Weight",
        "Fundamental Score", "Valuation", "Entry Date", "Entry Price",
        "Entry Signal", "Entry Taken", "Rationale"
      )
    )
  })

  output$weights_pie <- renderPlotly({
    h <- PROJECT_DATA$weights
    req(h)
    plot_ly(
      h,
      labels = ~symbol,
      values = ~equal_weight,
      type = "pie",
      textinfo = "label+percent",
      hoverinfo = "text",
      text = ~paste0(symbol, "<br>", sector, "<br>", scales::percent(equal_weight)),
      marker = list(colors = c("#0B3C5D", "#1F6F8B", "#3282B8", "#5FA8D3", "#98C6DD"))
    ) |>
      layout(margin = list(t = 20, b = 20, l = 20, r = 20),
             showlegend = TRUE)
  })

  # ---- Performance ----
  output$perf_method_note <- renderUI({
    cfg <- PROJECT_DATA$config
    HTML(sprintf(
      "<strong>Return period:</strong> %s to %s &nbsp;|&nbsp; <strong>Benchmark:</strong> %s &nbsp;|&nbsp; <strong>Dividends:</strong> stocks use adjusted closes (dividends/corporate actions reflected); benchmark is a <em>price index</em> (ex-dividends).",
      format(date_start(), "%d %b %Y"),
      format(date_end(), "%d %b %Y"),
      cfg$benchmark_name
    ))
  })

  output$perf_growth_plot <- renderPlotly({
    e <- exec()
    req(isTRUE(e$available))
    plot_growth(e$growth, input$series_view, title = "Growth of initial capital")
  })

  output$perf_daily_plot <- renderPlotly({
    d <- perf()$daily
    req(d)
    df <- d[!is.na(d$Portfolio), ]
    fig <- plot_ly()
    if (input$series_view %in% c("both", "portfolio")) {
      fig <- fig |> add_lines(x = df$Date, y = df$Portfolio, name = "Portfolio",
                              line = list(color = "#0B3C5D"))
    }
    if (input$series_view %in% c("both", "benchmark")) {
      fig <- fig |> add_lines(x = df$Date, y = df$Benchmark, name = "Benchmark",
                              line = list(color = "#A33B3B"))
    }
    fig |> layout(
      yaxis = list(title = "Daily return", tickformat = ".2%"),
      xaxis = list(title = ""),
      legend = list(orientation = "h"),
      margin = list(t = 10)
    )
  })

  output$perf_monthly_plot <- renderPlotly({
    m <- perf()$monthly
    req(m)
    m2 <- m[!is.na(m$Portfolio_Monthly_Return), ]
    plot_ly(m2, x = ~ym) |>
      add_bars(y = ~Portfolio_Monthly_Return, name = "Portfolio",
               marker = list(color = "#1F6F8B")) |>
      add_bars(y = ~Benchmark_Monthly_Return, name = "Benchmark",
               marker = list(color = "#A33B3B")) |>
      layout(
        barmode = "group",
        yaxis = list(title = "Monthly return", tickformat = ".1%"),
        xaxis = list(title = ""),
        legend = list(orientation = "h"),
        margin = list(t = 10)
      )
  })

  output$perf_monthly_table <- renderDT({
    m <- perf()$monthly
    req(m)
    show <- data.frame(
      Month = m$ym,
      Month_end = as.character(m$Date),
      Portfolio = scales::percent(m$Portfolio_Monthly_Return, accuracy = 0.01),
      Benchmark = scales::percent(m$Benchmark_Monthly_Return, accuracy = 0.01),
      Active = scales::percent(m$Active_Monthly_Return, accuracy = 0.01),
      Portfolio_Value = vapply(m$Portfolio_Value_INR, fmt_inr, character(1)),
      Benchmark_Value = vapply(m$Benchmark_Value_INR, fmt_inr, character(1)),
      stringsAsFactors = FALSE
    )
    datatable(show, rownames = FALSE, options = list(dom = "t", scrollX = TRUE),
              colnames = c("Month", "Month-end", "Portfolio", "Benchmark", "Active",
                           "Portfolio Value", "Benchmark Value"))
  })

  # ---- Risk ----
  output$risk_kpis <- renderUI({
    r <- risk()
    if (!isTRUE(r$available)) return(div(class = "warn-box", "Risk metrics unavailable"))
    layout_column_wrap(
      width = 1 / 4,
      kpi_card("Ann. Volatility", fmt_pct_plain(r$vol_ann_p)),
      kpi_card("Beta", fmt_num(r$beta, 3)),
      kpi_card("Max Drawdown", fmt_pct(r$mdd_p), tone = "negative"),
      kpi_card("Downside Dev (ann.)", fmt_pct_plain(r$downside_ann_p))
    )
  })

  output$drawdown_plot <- renderPlotly({
    r <- risk()
    req(isTRUE(r$available))
    df <- data.frame(Date = r$drawdown_dates, Drawdown = r$drawdown_p)
    plot_ly(df, x = ~Date, y = ~Drawdown, type = "scatter", mode = "lines",
            fill = "tozeroy", line = list(color = "#A33B3B"),
            fillcolor = "rgba(163,59,59,0.25)", name = "Drawdown") |>
      layout(yaxis = list(title = "Drawdown", tickformat = ".1%"),
             xaxis = list(title = ""), margin = list(t = 10))
  })

  output$corr_heatmap <- renderPlotly({
    mat <- if (identical(input$corr_source, "eval")) PROJECT_DATA$corr_eval else PROJECT_DATA$corr_lookback
    req(!is.null(mat))
    # Keep stock block
    syms <- intersect(PORTFOLIO_CONFIG$symbols, colnames(mat))
    syms <- intersect(syms, rownames(mat))
    mat <- mat[syms, syms, drop = FALSE]
    plot_ly(
      x = colnames(mat), y = rownames(mat), z = mat,
      type = "heatmap",
      colorscale = list(c(0, "#A33B3B"), c(0.5, "#f7fafc"), c(1, "#0B3C5D")),
      zmin = -1, zmax = 1,
      hovertemplate = "%{y} vs %{x}: %{z:.3f}<extra></extra>"
    ) |>
      layout(margin = list(t = 10), xaxis = list(side = "bottom"))
  })

  output$sector_div_plot <- renderPlotly({
    w <- PROJECT_DATA$weights
    req(w)
    sec <- aggregate(equal_weight ~ sector, data = w, sum)
    plot_ly(sec, x = ~sector, y = ~equal_weight, type = "bar",
            marker = list(color = "#1F6F8B"),
            text = ~scales::percent(equal_weight), textposition = "outside") |>
      layout(yaxis = list(title = "Weight", tickformat = ".0%", range = c(0, 0.35)),
             xaxis = list(title = ""), margin = list(t = 30))
  })

  output$concentration_text <- renderUI({
    r <- risk()
    w <- PROJECT_DATA$weights
    tagList(
      tags$p(tags$strong("Equal-weight HHI: "), fmt_num(sum(w$equal_weight^2), 3)),
      tags$p(tags$strong("Effective number of holdings: "), fmt_num(1 / sum(w$equal_weight^2), 2)),
      tags$p("Five equal 20% positions across five distinct sectors (IT, Financials, Services, Healthcare, Telecom)."),
      if (isTRUE(r$available)) tags$p(r$concentration_note)
    )
  })

  # ---- Risk-adjusted ----
  output$ra_kpis <- renderUI({
    r <- risk()
    if (!isTRUE(r$available)) return(div(class = "warn-box", "Risk-adjusted metrics unavailable"))
    layout_column_wrap(
      width = 1 / 3,
      kpi_card("Sharpe", fmt_num(r$sharpe_p), subtitle = paste("Benchmark", fmt_num(r$sharpe_b)),
               tone = if (r$sharpe_p > 0) "positive" else "negative"),
      kpi_card("Sortino", fmt_num(r$sortino_p), subtitle = paste("Benchmark", fmt_num(r$sortino_b))),
      kpi_card("Treynor", fmt_num(r$treynor_p), subtitle = paste("Benchmark", fmt_num(r$treynor_b))),
      kpi_card("Information Ratio", fmt_num(r$ir)),
      kpi_card("M² Return", fmt_pct_plain(r$m2_return), subtitle = paste("Diff vs bench", fmt_pct(r$m2_diff))),
      kpi_card("Jensen's Alpha (ann.)", fmt_pct(r$jensen_ann))
    )
  })

  output$ra_explain_table <- renderDT({
    r <- risk()
    expl <- metric_explanations()
    if (isTRUE(r$available)) {
      vals <- c(r$sharpe_p, r$sortino_p, r$treynor_p, r$ir, r$m2_return, r$jensen_ann)
      interps <- c(
        sprintf("Portfolio Sharpe %.2f vs benchmark %.2f — higher excess return per unit total volatility.", r$sharpe_p, r$sharpe_b),
        sprintf("Sortino %.2f focuses on downside below 0%% daily MAR.", r$sortino_p),
        sprintf("Treynor %.3f — excess return per unit beta (β≈%.2f).", r$treynor_p, r$beta),
        sprintf("IR %.2f with annualized tracking error ≈ %.2f%%.", r$ir, 100 * r$te_ann),
        sprintf("M² return %.2f%%; differential vs benchmark annualized return ≈ %.2f pp.", 100 * r$m2_return, 100 * r$m2_diff),
        sprintf("CAPM plug-in alpha ≈ %.2f%% annualized; daily OLS alpha annualized ≈ %.2f%%.", 100 * r$jensen_ann, 100 * r$jensen_ann_from_reg)
      )
      expl$value <- vals
      expl$interpretation <- interps
      expl <- expl[, c("metric", "value", "definition", "formula", "units", "interpretation", "limitation")]
    }
    datatable(expl, rownames = FALSE, options = list(pageLength = 6, scrollX = TRUE),
              colnames = c("Metric", "Value", "Definition", "Formula", "Units", "Interpretation", "Limitation"))
  })

  # ---- Tail risk ----
  output$tail_kpis <- renderUI({
    t <- tail_risk()
    if (!isTRUE(t$available) || !isTRUE(t$var95$available)) {
      return(div(class = "warn-box", t$reason %||% "Tail risk unavailable"))
    }
    layout_column_wrap(
      width = 1 / 4,
      kpi_card("95% VaR (1d)", fmt_pct_plain(t$var95$var_pct_loss),
               subtitle = fmt_inr(t$var95$var_inr), tone = "negative"),
      kpi_card("95% ES (1d)", fmt_pct_plain(t$var95$es_pct_loss),
               subtitle = fmt_inr(t$var95$es_inr), tone = "negative"),
      kpi_card("99% VaR (1d)", fmt_pct_plain(t$var99$var_pct_loss),
               subtitle = fmt_inr(t$var99$var_inr), tone = "negative"),
      kpi_card("99% ES (1d)", fmt_pct_plain(t$var99$es_pct_loss),
               subtitle = fmt_inr(t$var99$es_inr), tone = "negative")
    )
  })

  output$tail_compare_plot <- renderPlotly({
    t <- tail_risk()
    req(isTRUE(t$available))
    df <- t$comparison
    plot_ly(df, x = ~measure, y = ~pct_loss, type = "bar",
            text = ~paste0(scales::percent(pct_loss, accuracy = 0.01), "<br>", fmt_inr(inr_loss)),
            textposition = "outside",
            marker = list(color = c("#1F6F8B", "#0B3C5D", "#C47E00", "#A33B3B"))) |>
      layout(yaxis = list(title = "Estimated loss", tickformat = ".1%"),
             xaxis = list(title = ""), margin = list(t = 30))
  })

  output$tail_details <- renderUI({
    t <- tail_risk()
    req(isTRUE(t$available))
    tagList(
      tags$p(tags$strong("Confidence levels: "), "95% and 99%"),
      tags$p(tags$strong("Horizon: "), "1 trading day"),
      tags$p(tags$strong("Methodology: "), "Historical simulation on equal-weight portfolio returns"),
      tags$p(tags$strong("Estimation period: "), t$estimation_period_label),
      tags$p(tags$strong("Observations: "), t$n_obs),
      tags$p(tags$strong("Evaluation period (other metrics): "), t$evaluation_period_label),
      tags$p(t$note)
    )
  })

  # ---- Attribution ----
  output$brinson_note <- renderText({
    c <- contrib()
    if (isTRUE(c$available)) c$brinson_message else "Contribution data unavailable."
  })

  output$attr_kpis <- renderUI({
    c <- contrib()
    if (!isTRUE(c$available)) return(div(class = "warn-box", "Attribution unavailable"))
    layout_column_wrap(
      width = 1 / 4,
      kpi_card("Portfolio Cum. Return", fmt_pct(c$portfolio_cum)),
      kpi_card("Benchmark Cum. Return", fmt_pct(c$benchmark_cum)),
      kpi_card("Active Return", fmt_pct(c$active_return), tone = "positive"),
      kpi_card("Tracking Error (ann.)", fmt_pct_plain(c$tracking_error),
               subtitle = paste("Best:", c$largest_positive, "· Weakest:", c$lowest))
    )
  })

  output$contrib_plot <- renderPlotly({
    c <- contrib()
    req(isTRUE(c$available))
    df <- c$stocks
    if (!is.null(input$stock_filter) && input$stock_filter != "All") {
      df <- df[df$symbol == input$stock_filter, , drop = FALSE]
    }
    df <- df[order(df$arithmetic_contribution), ]
    plot_ly(
      df,
      x = ~arithmetic_contribution,
      y = ~factor(symbol, levels = symbol),
      type = "bar",
      orientation = "h",
      marker = list(color = ifelse(df$arithmetic_contribution >= 0, "#1B7F4E", "#A33B3B")),
      text = ~scales::percent(arithmetic_contribution, accuracy = 0.01),
      textposition = "outside"
    ) |>
      layout(
        xaxis = list(title = "Arithmetic contribution", tickformat = ".1%"),
        yaxis = list(title = ""),
        margin = list(t = 20, l = 100)
      )
  })

  output$contrib_table <- renderDT({
    c <- contrib()
    req(isTRUE(c$available))
    df <- c$stocks
    if (!is.null(input$stock_filter) && input$stock_filter != "All") {
      df <- df[df$symbol == input$stock_filter, , drop = FALSE]
    }
    keep <- intersect(
      c("symbol", "weight", "sleeve_return", "arithmetic_contribution", "entry_status", "rank"),
      names(df)
    )
    show <- df[, keep, drop = FALSE]
    if ("weight" %in% names(show)) show$weight <- scales::percent(show$weight, accuracy = 0.1)
    if ("sleeve_return" %in% names(show)) show$sleeve_return <- scales::percent(show$sleeve_return, accuracy = 0.01)
    if ("arithmetic_contribution" %in% names(show)) {
      show$arithmetic_contribution <- scales::percent(show$arithmetic_contribution, accuracy = 0.01)
    }
    datatable(show, rownames = FALSE, options = list(dom = "t", scrollX = TRUE))
  })

  # ---- Optimization ----
  output$opt_kpis <- renderUI({
    o <- opt()
    if (!isTRUE(o$available)) return(div(class = "warn-box", o$reason))
    layout_column_wrap(
      width = 1 / 4,
      kpi_card("Objective", o$objective, subtitle = o$constraints),
      kpi_card("EW Ann. Vol", fmt_pct_plain(o$equal_weight$ann_volatility)),
      kpi_card("Opt Ann. Vol", fmt_pct_plain(o$optimized$ann_volatility), tone = "positive"),
      kpi_card("Opt Eff. Holdings", fmt_num(o$optimized$effective_holdings, 2),
               subtitle = paste("EW", fmt_num(o$equal_weight$effective_holdings, 2)))
    )
  })

  output$opt_weights_plot <- renderPlotly({
    o <- opt()
    req(isTRUE(o$available))
    df <- tidyr::pivot_longer(
      o$weights[, c("symbol", "equal_weight", "optimized_weight")],
      cols = c("equal_weight", "optimized_weight"),
      names_to = "type", values_to = "weight"
    )
    df$type <- ifelse(df$type == "equal_weight", "Equal weight", "Optimized")
    plot_ly(df, x = ~symbol, y = ~weight, color = ~type, type = "bar",
            colors = c("#1F6F8B", "#0B3C5D")) |>
      layout(barmode = "group",
             yaxis = list(title = "Weight", tickformat = ".0%"),
             xaxis = list(title = ""),
             legend = list(orientation = "h"),
             margin = list(t = 10))
  })

  output$opt_risk_plot <- renderPlotly({
    o <- opt()
    req(isTRUE(o$available))
    df <- data.frame(
      portfolio = c("Equal weight", "Optimized", "Equal weight", "Optimized"),
      metric = c("Ann. volatility", "Ann. volatility", "Ann. mean return", "Ann. mean return"),
      value = c(
        o$equal_weight$ann_volatility, o$optimized$ann_volatility,
        o$equal_weight$ann_mean_return, o$optimized$ann_mean_return
      )
    )
    plot_ly(df, x = ~metric, y = ~value, color = ~portfolio, type = "bar",
            colors = c("#1F6F8B", "#0B3C5D")) |>
      layout(barmode = "group",
             yaxis = list(title = "", tickformat = ".1%"),
             legend = list(orientation = "h"),
             margin = list(t = 10))
  })

  output$opt_sens_table <- renderDT({
    o <- opt()
    req(isTRUE(o$available), !is.null(o$sensitivity))
    datatable(o$sensitivity, rownames = FALSE, options = list(dom = "t", scrollX = TRUE))
  })

  # ---- Commentary / validation ----
  output$commentary_box <- renderUI({
    text <- generate_investor_commentary(
      PROJECT_DATA, exec(), risk(), opt(), contrib(), tail_risk()
    )
    div(class = "commentary-box", text)
  })

  output$validation_table <- renderDT({
    datatable(
      VALIDATION_ISSUES,
      rownames = FALSE,
      filter = "top",
      options = list(pageLength = 12, scrollX = TRUE)
    )
  })
}
