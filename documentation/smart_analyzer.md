# Smart Analyzer (web/analyze.html)

Drop any CSV, TSV, TXT or JSON file and get an automatic analysis plus an accuracy-tested prediction. **Everything runs in the visitor's browser: the file is never uploaded**, so there is no server cost and no privacy risk. Files: `web/analyze.html` (page), `web/engine.js` (analysis and models), `web/engine-worker.js` (keeps the page responsive), `web/data/sample_orders.csv` (demo data).

## What it does automatically
| Step | Result |
|---|---|
| Read | Detects the delimiter (comma, semicolon, tab, pipe), encoding (UTF-8 or Windows-1252), quotes, line breaks inside cells, BOM, thousands separators, and missing-value words (NA, null, -, ?). |
| Profile | Type of every column (number, category, date, ID, text), missing %, unique values, min/max/average/median, outliers, top categories, date span, duplicate rows. |
| Data quality | A 0-100 score and a plain list of problems: missing values, duplicates, constant columns, mixed types, many outliers, negative values where unusual, and **repeating IDs** (count unique IDs, not rows). |
| Analysis | Trend over time (month, week or day), breakdowns by category, histograms, correlation heatmap and strongest links, emptiest columns, and written insights. |
| Prediction | Pick any column to predict. Classification (yes/no or a few categories) or regression (a number). Compares a do-nothing baseline, Logistic/Linear Regression and a Random Forest, and reports accuracy, precision, recall, F1, AUC (or R², MAE, RMSE), a confusion matrix or predicted-vs-actual chart, and which columns matter. |

## Honesty safeguards (built from this project's lessons)
- **Tested on unseen rows.** With a date column, it learns from the oldest 75% and is tested on the newest 25%; otherwise a random 75/25 split. The best model is chosen on a validation slice of the learning rows, never on the test rows.
- **Leakage screen.** Any column that alone predicts the target almost perfectly (for example a delivery status that spells out "late") is left out automatically and explained.
- **"Answer in disguise" warnings** for names such as *actual*, *delivery*, *result*, *cancel*, or a column whose name contains the target's name (for example *Benefit Ratio* when predicting *Benefit*).
- **"Too good to be true" alert** when accuracy is 98% or more, with a one-click re-run without the flagged columns.
- Always compares with a baseline that just guesses the most common answer, warns about small test sets and heavy class imbalance.

## Tested results
- Full DataCo file (180,519 rows): parses exactly (65,752 distinct orders, net sales 33,054,402.04), profile and analysis in about 4 seconds in Node. Predicting `Late Delivery Risk` automatically excluded `Delivery Status` and `Shipping Delay Days`, flagged `Shipping Days Actual`, and warned that 99.9% accuracy was suspiciously high. On the 8,300-row sample, removing the flagged column moves accuracy from 96.2% to 69.4%, consistent with the dedicated model in this project (71.7%).
- Link loading: URL conversion (Sheets, Drive, Dropbox, GitHub, direct), successful load, wrong or private link, a web page returned instead of data, HTTP errors, bad input, the shareable link and `?url=` auto-load all pass in a simulated browser. Real Google, Dropbox and cloud-storage servers were not contacted.
- A messy semicolon file with quoted line breaks, BOM, CRLF, `N/A`, thousands separators and a duplicate row parsed correctly.
- The page flow (load, change selectors, all tabs, train, re-run, bad file) passes in a simulated browser. It has not been tried on a real phone or with very large files in a real browser.

## Loading data from a link (cloud storage)
Besides dropping a file, you can paste a link, and the visitor's **browser** fetches the data straight from there (nothing passes through this site's server). A link can also be opened as `analyze.html?url=<link>`, and the "Copy shareable link" button builds that address, so you can keep your data in the cloud and share one URL.

| Where the data lives | What to paste | Works? |
|---|---|---|
| **Google Sheets** | The sheet link (Share > "Anyone with the link" > Viewer). The tab in the link (`gid`) is used. A "Publish to web" CSV link also works. | Intended to work; **not tested against real Google servers from here** |
| **GitHub** | The normal file link (`/blob/...`); it is converted to the raw file | Works for public repos (GitHub allows browser access) |
| **Dropbox** | A share link; it is converted to a direct download | Usually works; depends on Dropbox's browser-access rules |
| **Your own storage** (Supabase Storage, AWS S3, Cloudflare R2, Firebase) | The public file URL | Works **only if you turn on CORS** for this website's address |
| **Google Drive file** | not possible directly | Google blocks websites from reading Drive files. Save the file as a Google Sheet, or download it and drop it in |
| **OneDrive / SharePoint** | direct download links only | Usually blocked by CORS; download and drop instead |

Why the limits: a web page may only read another site's file if that site allows it (CORS). The tool cannot get around this, and a free proxy would send your data through a third party, which would break the privacy promise. If you need Drive or OneDrive support, the safe option is a small server function on your own Vercel account (with an allow-list of hosts and a size limit). That is a bigger change, and Vercel's free plan limits function responses to about 4.5 MB.

Private files (behind a login) cannot be read. Anyone who has the link can see the same data, so only use links for data you are happy to share. The last link used is remembered in your own browser only.

## Limits
- CSV, TSV, TXT and JSON only. For Excel, save as CSV first.
- Files over about 200 MB are cut at the limit (the page says so). Browser memory is the real ceiling.
- Training uses up to 45,000 rows and at most 150 encoded columns; text columns, IDs and columns with more than 60% missing values are not used as predictors.
- Dates are read month-first (m/d/yyyy) when ambiguous.
- The models are lightweight (no XGBoost in the browser). Accuracy can be a little lower than a tuned Python model.
- Generic by design: it cannot know what your columns mean. Always check the flagged warnings and confirm that the "predict" column and the columns used make sense.
