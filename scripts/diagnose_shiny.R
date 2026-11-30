appDir <- normalizePath("app")
app <- shiny::shinyAppDir(appDir)
sf <- app$serverFuncSource()
cat("serverFunc class:", class(sf), "\n")
cat("formals:", paste(names(formals(sf)), collapse = ","), "\n")

tryCatch({
  res <- sf()
  cat("sf() result class:", paste(class(res), collapse = ","), "\n")
  if (is.function(res)) {
    cat("res formals:", paste(names(formals(res)), collapse = ","), "\n")
  } else {
    str(res, max.level = 2)
  }
}, error = function(e) cat("sf() error:", conditionMessage(e), "\n"))

# Reproduce unused argument error
tryCatch({
  res <- sf()
  if (is.function(res)) {
    res(input = list(), output = list(), session = list())
    cat("call OK\n")
  }
}, error = function(e) cat("call error:", conditionMessage(e), "\n"))
