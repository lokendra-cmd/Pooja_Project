# testthat-style consistency checks against validated anchors.

library(testthat)

root <- normalizePath(file.path(".."))
if (!dir.exists(file.path(root, "data"))) {
  root <- normalizePath(getwd())
}

source(file.path(root, "R/config.R"))
source(file.path(root, "R/load_data.R"))
source(file.path(root, "R/data_validation.R"))
source(file.path(root, "R/calculations.R"))
source(file.path(root, "R/portfolio_metrics.R"))
source(file.path(root, "R/risk_metrics.R"))
source(file.path(root, "R/optimization.R"))
source(file.path(root, "R/attribution.R"))

data <- load_all_data(root)
exec <- compute_executive_metrics(data)
risk <- compute_eval_risk_metrics(data)
contrib <- load_contribution_results(data)
opt <- load_optimization_results(data)
tail <- compute_tail_risk(data)
issues <- validate_project_data(data)

test_that("executive returns match entry-based anchors", {
  expect_true(exec$available)
  expect_equal(exec$portfolio_cum_return, 0.07377524951411152, tolerance = 1e-6)
  expect_equal(exec$benchmark_cum_return, -0.06947526741814891, tolerance = 1e-6)
  expect_equal(exec$active_return, 0.14325051693226043, tolerance = 1e-6)
  expect_equal(exec$ending_portfolio_value, 2147550.499028223, tolerance = 1)
})

test_that("contributions match entry-based Part E exports", {
  expect_true(contrib$available)
  techm <- contrib$stocks$arithmetic_contribution[contrib$stocks$symbol == "TECHM"]
  bharti <- contrib$stocks$arithmetic_contribution[contrib$stocks$symbol == "BHARTIARTL"]
  expect_equal(techm, 0.0315405972322373, tolerance = 1e-8)
  # No-entry cash sleeve — small rf contribution, not equity return
  expect_true(bharti < 0.01)
  if ("entry_status" %in% names(contrib$stocks)) {
    expect_equal(
      as.character(contrib$stocks$entry_status[contrib$stocks$symbol == "BHARTIARTL"]),
      "no_entry_cash"
    )
  }
})

test_that("optimization volatilities match Part B", {
  expect_true(opt$available)
  expect_equal(opt$equal_weight$ann_volatility, 0.14229305270716058, tolerance = 1e-6)
  expect_equal(opt$optimized$ann_volatility, 0.1359757207397429, tolerance = 1e-6)
})

test_that("weights are valid", {
  expect_equal(sum(data$weights$equal_weight), 1, tolerance = 1e-10)
  expect_equal(sum(data$weights$optimized_weight_minvar_35cap), 1, tolerance = 1e-4)
  expect_true(all(data$weights$optimized_weight_minvar_35cap <= 0.35 + 1e-8))
})

test_that("tail risk computes from lookback", {
  expect_true(tail$available)
  expect_true(tail$var95$available)
  expect_true(tail$var95$var_pct_loss > 0)
  expect_true(tail$var95$es_pct_loss >= tail$var95$var_pct_loss - 1e-10)
})

test_that("validation has no ERROR severity for core files", {
  errs <- issues[issues$severity == "ERROR", ]
  expect_equal(nrow(errs), 0)
})

test_that("risk metrics are finite", {
  expect_true(risk$available)
  expect_true(is.finite(risk$sharpe_p))
  expect_true(is.finite(risk$vol_ann_p))
  expect_true(is.finite(risk$beta))
})
