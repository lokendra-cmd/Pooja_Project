# File Mapping — Original → Organized Copy

All rows are **copies**. Originals remain in place.

| Original path | Organized path |
|---|---|
| `Pooja project/nifty50.py` | `scripts/python/nifty50_universe.py` |
| `Pooja project/main.py` | `scripts/python/download_nifty50_ohlcv.py` |
| `Pooja project/analyze.py` | `scripts/python/rank_nifty50_returns.py` |
| `Pooja project/portfolio_config.py` | `scripts/python/portfolio_config.py` |
| `Pooja project/download_data.py` | `scripts/python/download_portfolio_lookback.py` |
| `Pooja project/clean_data.py` | `scripts/python/clean_portfolio_lookback.py` |
| `Pooja project/calculate_returns.py` | `scripts/python/calculate_portfolio_lookback_returns.py` |
| `Pooja project/build_partc_workbook.py` | `scripts/python/build_partc_workbook.py` |
| `Pooja project/build_partd_workbook.py` | `scripts/python/build_partd_workbook.py` |
| `Pooja project/requirements.txt` | `scripts/python/requirements.txt` |
| `Pooja project/.env.example` | `scripts/python/.env.example` |
| `Pooja project/output/NIFTY50_August_October_2026_Ranking.xlsx` | `data/stage1/NIFTY50_August_October_2026_Ranking.xlsx` |
| `Pooja project/output/NIFTY50_August_October_2026_Ranking.csv` | `data/stage1/NIFTY50_August_October_2026_Ranking.csv` |
| `Pooja project/output/NIFTY50_Sector_BuyAtLow_Summary.csv` | `data/stage1/NIFTY50_Sector_BuyAtLow_Summary.csv` |
| `Pooja project/data/<SYMBOL>.csv` (50 stocks) | `data/stage1/nifty50_ohlcv/<SYMBOL>.csv` |
| `Pooja project/portfolio_data/nse_daily_prices_raw.csv` | `data/partB/nse_daily_prices_raw.csv` |
| `Pooja project/portfolio_data/nse_daily_prices_clean.csv` | `data/partB/nse_daily_prices_clean.csv` |
| `Pooja project/portfolio_data/nse_daily_ohlcv.xlsx` | `data/partB/nse_daily_ohlcv.xlsx` |
| `Pooja project/portfolio_data/portfolio_returns.csv` | `data/partB/portfolio_returns.csv` |
| `Pooja project/portfolio_data/correlation_matrix.csv` | `data/partB/correlation_matrix.csv` |
| `Pooja project/portfolio_data/data_quality_report.txt` | `data/partB/data_quality_report.txt` |
| `Pooja project/output/Stage2_PartC_Complete_Data_and_Analysis.xlsx` | `data/partC/Stage2_PartC_Complete_Data_and_Analysis.xlsx` |
| `Pooja project/partc_raw/*` | `data/partC/raw/*` |
| `Pooja project/output/Stage2_PartD_Risk_Adjusted_Analysis.xlsx` | `data/partD/Stage2_PartD_Risk_Adjusted_Analysis.xlsx` |
| `Pooja project/partd_raw/*` | `data/partD/raw/*` |
| `Downloads/Stage2_PartB_Complete_Calculations.docx` | `reports/partB/Stage2_PartB_Complete_Calculations.docx` |
| `Downloads/Stage2_PartC_Return_Risk_Analysis.docx` | `reports/partC/Stage2_PartC_Return_Risk_Analysis.docx` |
| `Downloads/Stage2_PartD_Risk_Adjusted_Performance.docx` | `reports/partD/Stage2_PartD_Risk_Adjusted_Performance.docx` |
| `Downloads/Stage2_PartE_Performance_Contribution_Attribution.docx` | `reports/partE/Stage2_PartE_Performance_Contribution_Attribution.docx` |
| `Downloads/Financial Analytics_SEM III_2025-27.pdf` | `docs/Assignment_Brief_Financial_Analytics_SEM_III_2025-27.pdf` |

## Not copied (intentionally)

| Item | Reason |
|---|---|
| `Downloads/NIFTY50_Aug-Oct_2026_Return_Ranking.xlsx` | Empty superseded template |
| `Downloads/Trading Strategy 1.docx` | Unrelated ICT strategy; not assignment Part A |
| `Pooja project/data/instrument_master.csv` | Large Dhan instrument dump; unused by final pipeline |
| `Pooja project/.env` | Secrets; never copy API keys into assignment tree |

## Generated inside organized folder (no original counterpart)

- `data/partB/portfolio_weights.csv`
- `data/partB/baseline_vs_optimized_summary.csv`
- `data/partB/optimization_lookback_sensitivity.csv`
- `data/partB/correlation_matrix_validated.csv`
- `data/partC/daily_returns_export.csv`
- `data/partC/growth_export.csv`
- `data/partC/monthly_returns_export.csv`
- `data/partC/risk_metrics_export.csv`
- `data/partD/metrics_extracted.csv`
- `data/partD/eval_daily_returns_export.csv`
- `data/partE/stock_level_contributions.csv`
- `data/partE/contribution_summary.csv`
- `scripts/python/export_and_validate.py`
- `docs/MASTER_AUDIT_REPORT.md`, `FILE_MAPPING.md`, `SHINY_DATA_PREP.md`, `validation_log.txt`
- `README.md`
- `reports/stage1/STATUS.txt`, `reports/partA/STATUS.txt`, `scripts/R/STATUS.txt`, `app/README.md`
