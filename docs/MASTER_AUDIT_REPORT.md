# Master Audit Report

**Project:** Financial Analytics Assignment (SBUP)  
**Audit date:** 30 November 2026  
**Organized root:** `Financial_Analytics_Assignment/`  
**Rule followed:** Original files left untouched; copies only; no fabricated results.

---

## 1. Section status summary

| Section | Status | Reused existing? | Newly created in organized folder |
|---|---|---|---|
| Stage 1: Universe / sector ranking | Partial (price screen only) | Yes — ranking Excel/CSV | Copies + STATUS note |
| Stage 1: Fundamental scorecard | **Missing** | N/A | `reports/stage1/STATUS.txt` only |
| Stage 1: Valuation / margin of safety | **Missing** | N/A | STATUS note only |
| Stage 2 Part A: Technical timing | **Missing** | N/A | `reports/partA/STATUS.txt` only |
| Stage 2 Part B | **Complete** | Yes — Word + portfolio_data | Weights/optimization CSV exports |
| Stage 2 Part C | **Complete** | Yes — Excel + Word + partc_raw | CSV exports from workbook |
| Stage 2 Part D | **Complete** | Yes — Excel + Word + partd_raw | Metric/eval CSV extracts |
| Stage 2 Part E | **Complete** | Yes — Word report | Contribution CSVs reproduced from Part C |
| Stage 2 Part F Shiny | **Not started** | N/A | `app/README.md` + `docs/SHINY_DATA_PREP.md` |

---

## 2. Detailed audit table

| Assignment Section | Existing Files/Data Found | Calculations Already Completed | Missing Items | Status |
|---|---|---|---|---|
| Stage 1: Universe, screening, sector selection | NIFTY 50 list; 50 OHLCV CSVs; ranking workbook/CSV; sector buy-at-low summary | Period returns; buy-at-low; sector ranking | Fundamental (not price) screening; business/sector write-ups | Partial |
| Stage 1: Fundamental analysis & scorecard | None | — | Metrics, weighted scorecard, evidence | Missing |
| Stage 1: Valuation & margin of safety | None | — | Intrinsic value / MoS | Missing |
| Stage 2 Part A: Technical timing | None usable (unrelated personal trading-strategy doc in Downloads) | — | Entry rule, EMA/evidence, dates/prices, charts | Missing |
| Stage 2 Part B | portfolio_data + Part B Word | ₹20L EW; corr; HHI; ENH; min-var 35% cap; sensitivity | Formation share qty optional | Complete |
| Stage 2 Part C | Part C xlsx + Word + partc_raw | Returns, growth, monthly, vol, beta, MDD, downside, Rf, corr | TRI (documented unavailable) | Complete |
| Stage 2 Part D | Part D xlsx + Word + partd_raw | Sharpe, Sortino, Treynor, IR, M², Jensen, VaR/ES, sensitivity | — | Complete |
| Stage 2 Part E | Part E Word | Stock contributions; active return; TE; residual; Brinson declined | Was missing project CSVs — now exported | Complete |
| Stage 2 Part F | None | — | Entire Shiny app | Missing (deferred) |

---

## 3. Files reused (not recalculated as primary deliverables)

- `output/Stage2_PartC_Complete_Data_and_Analysis.xlsx`
- `output/Stage2_PartD_Risk_Adjusted_Analysis.xlsx`
- `output/NIFTY50_August_October_2026_Ranking.xlsx` (+ CSV / sector summary)
- `portfolio_data/*`
- `partc_raw/*`, `partd_raw/*`
- Downloads: Part B / C / D / E Word reports + assignment PDF

---

## 4. Files newly created (organized project only)

| New file | Purpose |
|---|---|
| `data/partB/portfolio_weights.csv` | Structured EW + optimized weights |
| `data/partB/baseline_vs_optimized_summary.csv` | Part B comparison metrics |
| `data/partB/optimization_lookback_sensitivity.csv` | 3/6/12m weight sensitivity |
| `data/partB/correlation_matrix_validated.csv` | Rechecked correlation |
| `data/partC/*_export.csv` | Shiny-ready extracts from Part C workbook |
| `data/partD/metrics_extracted.csv` | Metric extract from Part D |
| `data/partD/eval_daily_returns_export.csv` | Eval returns extract |
| `data/partE/stock_level_contributions.csv` | Reproduced Part E contributions |
| `data/partE/contribution_summary.csv` | Active return / TE / residual |
| `scripts/python/export_and_validate.py` | Validation + export runner |
| `docs/*` | Audit, mapping, validation, Shiny prep |
| `README.md` | Project guide |
| `reports/*/STATUS.txt` | Explicit gaps for Stage 1 / Part A / R |

No original parent-project files were modified by the organization step (except this organized subtree and the new export script inside it).

---

## 5. Validation results

Runner: `scripts/python/export_and_validate.py`  
Log: `docs/validation_log.txt`

| Check | Result |
|---|---|
| Part B correlation vs recalculation | Match |
| Part B optimized weights vs Word (±2pp) | Match (18.51 / 24.16 / 5.06 / 21.49 / 30.78%) |
| Part B EW / opt vols vs Word | Match (14.23% / 13.60%) |
| Part E contributions vs Word | Match (KOTAKBANK 3.104pp … BHARTIARTL 0.180pp) |
| Part E portfolio cum vs Part C | Match (+10.2918%) |
| Part C ending values | Portfolio ₹22,05,836.56; Benchmark ₹18,61,049.47 |
| Critical discrepancies | **None** |

### Known process / methodology notes (not silent fixes)

1. **Stage 1 gap:** Stocks used in B–E appear aligned with strong Aug–Oct ranking names/sectors; this is **not** documented fundamental value screening and may conflict with the brief’s “information available on/before formation” rule if selection used evaluation-window returns. Flagged; not rewritten.
2. **Benchmark:** Price index vs dividend-adjusted stocks — disclosed in Part C/D.
3. **Part C vs Part D:** Part D is the full risk-adjusted deliverable; Part C includes a subset of risk-adjusted metrics for convenience.
4. **Brinson:** Correctly omitted; stock contribution provided instead.

---

## 6. What remains before Part F

1. Complete Stage 1 fundamental scorecard + valuation (requires financial statement data — not in repo).  
2. Complete Part A technical timing from OHLCV with an explicit rule (no invented signals).  
3. Optionally add R scripts mirroring Python metrics.  
4. Build Shiny app reading `data/partB`–`partE` CSVs/workbooks (see `SHINY_DATA_PREP.md`).

---

## 7. Inventory snapshot (organized tree)

- Excel: Stage1 ranking, Part B OHLCV, Part C workbook, Part D workbook  
- CSV: Stage1 ranking/sector; Part B prices/returns/weights; Part C/D/E exports  
- Python: download/rank/clean/return/PartC/PartD/validate scripts  
- R: none yet  
- Word: Part B, C, D, E reports  
- PDF: assignment brief  
- Charts: embedded inside Part C (6) and Part D (4) workbooks; no standalone PNG yet  
- Dashboard: not built
