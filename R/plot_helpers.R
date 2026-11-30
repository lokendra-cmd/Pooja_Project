# Chart helpers shared by the Shiny server.

plot_growth <- function(g, series_view = "both", title = NULL) {
  fig <- plotly::plot_ly()
  if (series_view %in% c("both", "portfolio")) {
    y <- if ("Port_Value_Rebased" %in% names(g)) g$Port_Value_Rebased else g$Portfolio_Value_INR
    fig <- fig |>
      plotly::add_lines(
        x = g$Date, y = y, name = "Portfolio",
        line = list(color = "#0B3C5D", width = 2.5),
        hovertemplate = paste0("%{x|%d %b %Y}<br>Portfolio: ₹%{y:,.0f}<extra></extra>")
      )
  }
  if (series_view %in% c("both", "benchmark")) {
    yb <- if ("Bench_Value_Rebased" %in% names(g)) g$Bench_Value_Rebased else g$Benchmark_Value_INR
    fig <- fig |>
      plotly::add_lines(
        x = g$Date, y = yb, name = "Benchmark",
        line = list(color = "#A33B3B", width = 2, dash = "dash"),
        hovertemplate = paste0("%{x|%d %b %Y}<br>Benchmark: ₹%{y:,.0f}<extra></extra>")
      )
  }
  fig |>
    plotly::layout(
      title = if (is.null(title)) NULL else list(text = title, font = list(size = 14)),
      yaxis = list(title = "Value (\u20b9)", tickprefix = "\u20b9", separatethousands = TRUE),
      xaxis = list(title = ""),
      legend = list(orientation = "h", y = 1.08),
      margin = list(t = 40, r = 20, b = 40, l = 60),
      hovermode = "x unified"
    )
}
