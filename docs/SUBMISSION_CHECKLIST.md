# Submission checklist

## Confirm before declaring complete

- [x] R installed (`R --version` → 4.6.2 on this Mac)
- [x] Required packages installed and loadable
- [x] Project structure created (`R/`, `app/`, `tests/`, `output/`, `.Rproj`)
- [x] Shiny app starts and all 9 sections load
- [x] Data loads from organized `data/` files (not hard-coded metric values)
- [x] Metrics recalculated / read from exports (anchors tested in `tests/test_metrics.R`)
- [x] Charts and filters work locally
- [x] Screenshots saved under `output/dashboard_screenshots/`
- [x] Deployment instructions written (`docs/DEPLOYMENT.md`)
- [x] Limitations / missing Stage 1 & Part A disclosed in-app

## Suggested files to submit / zip

1. Entire `Financial_Analytics_Assignment/` folder, **or** at least:
   - `app/`, `R/`, `data/`, `scripts/run_app.R`
   - `README.md`, `Financial_Analytics_Assignment.Rproj`
   - `output/dashboard_screenshots/`, `output/tables/`
   - `docs/DATA_INVENTORY.md`, `docs/DASHBOARD_DESCRIPTION.md`, `docs/DEPLOYMENT.md`
   - `reports/` (existing Word reports)
   - `tests/test_metrics.R`
2. Public dashboard URL (after you complete Connect Cloud / shinyapps deploy)
3. Optional: RStudio project screenshot showing the running app

## Still requires your action

1. Optional: finish installing / opening **RStudio Desktop** if the Homebrew cask completed.
2. Create a **Posit Connect Cloud** (or shinyapps.io) account when you want a public link.
3. Authorize GitHub push / deploy when ready — say “help me deploy”.
4. Complete Stage 1 fundamental scorecard and Part A technical timing later if the assignment still requires those written sections (dashboard already labels them Not available).
