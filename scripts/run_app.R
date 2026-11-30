# Simple launcher for beginners.
# In RStudio: open this file and click Source
# In Terminal: Rscript scripts/run_app.R

this_file <- tryCatch(
  normalizePath(sys.frame(1)$ofile),
  error = function(e) NULL
)

if (!is.null(this_file)) {
  root <- normalizePath(file.path(dirname(this_file), ".."))
} else {
  # Fallback when sourced interactively from project root
  root <- normalizePath(getwd())
  if (!dir.exists(file.path(root, "app")) && dir.exists("Financial_Analytics_Assignment/app")) {
    root <- normalizePath("Financial_Analytics_Assignment")
  }
}

setwd(root)
message("Project root: ", root)
message("Starting Shiny investor dashboard...")
message("When the app opens, use your browser. Press Esc / Ctrl+C in the console to stop.")

shiny::runApp(file.path(root, "app"), launch.browser = TRUE)
