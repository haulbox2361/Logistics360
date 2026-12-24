# LOGISTICS 360: Smart Logistics & Supply Chain Intelligence
End-to-end BI project on the DataCo SMART Supply Chain dataset (180,519 order items, 65,752 orders, Jan 2015 - Jan 2018).
**Live site:** `web/` (static, no build; filters, click-to-filter, insights, risk checker, dark mode) · **Smart Analyzer:** `web/analyze.html`, drop any CSV for an automatic analysis and accuracy-tested prediction (`documentation/smart_analyzer.md`) · **Power BI build kit:** `power_bi/` + step-by-step `documentation/power_bi_build_guide.md` · **Docs:** `documentation/`

## Project status (honest)
| Phase | Status |
|---|---|
| 1 Dataset audit & reference analysis | Done (summarised in `documentation/data_cleaning.md`) |
| 2 Cleaning (no rows removed, totals reconciled) | Done and validated |
| 3 Star schema (fact + 7 dimensions) | Built and validated in Python; **Power Query/relationships not yet run in Power BI Desktop** |
| 4 DAX library (43 items) | Written with expected values; **not yet run in Power BI Desktop** |
| 5 Design system (theme JSON, layout, icons) | Done; theme import not yet verified in Desktop |
| 8 ML model (leakage-safe, order-level, chronological split) | **Done.** XGBoost, test accuracy ~71.7%, ROC-AUC ~0.769; see `documentation/model_report.md` |
| Web dashboard (`web/`) | **All 5 pages live**, page 5 shows the real model results |
| 6-7 Power BI pages & interactivity, 9 Power BI integration, 10 slides | **Not done.** There is no `.pbix` file yet |

## Deploy on Vercel
1. Push this folder to a new GitHub repo (`git init && git add . && git commit -m "LOGISTICS 360" && git branch -M main && git remote add origin <repo-url> && git push -u origin main`).
2. vercel.com > Add New > Project > import the repo. Framework preset **Other**; leave build command empty. `vercel.json` sets the output directory to `web`.
3. Deploy. To preview locally: `cd web && python -m http.server 8000`.

## Data notes
- **Net Sales** = after discount (headline). **Benefit** = dataset profit proxy (no cost data). **Late risk** = actual shipping days > scheduled days (a post-shipment flag, not verified customer delivery).
- From Oct 2017 the source has single-item orders only, so later sales are not comparable; default trend is Jan 2015 - Sep 2017.
- The web map is replaced by ranked bars. Currency is not stated in the data.

## Rebuild
`pip install -r python/requirements.txt`, add the raw CSV (see `dataset/README.md`), run `python python/scripts/01_clean_dataco.py`, `02_...` to `05_export_web_data.py`, then `06_train_model.py` (model + predictions), `07_export_findings.py` (insights).
Dataset: Kaggle DataCo SMART Supply Chain (check its licence before redistributing the raw file). Design inspired by a ZoomCharts-style delivery dashboard.
