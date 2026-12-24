# LOGISTICS 360 — Phase 8: Late-Delivery-Risk Model (evaluation report)

Script: `python/scripts/06_train_model.py` · Colab notebook: `python/notebooks/LOGISTICS_360_ml.ipynb` (cells generated from the script, not executed in the file) · Predictions: `dataset/predictions/order_risk_predictions.csv` · Raw results: `documentation/model_results.json`

## 1. Use case and target
**Question:** at the moment an order is placed, how likely is it to be flagged `Late_delivery_risk = 1`?
**What the target really is (verified in the audit):** 1 when actual shipping days exceed scheduled days. It is computed after shipping and is **not** verified customer-delivery lateness. It is constant within an order, so modelling is done at **order level** (65,752 orders), which also prevents the items of one order from landing in both train and test.

## 2. Leakage control
| Used (known at order placement) | Excluded (known only later, or derived from the target) |
|---|---|
| shipping mode, scheduled days, market, region, country, payment type, customer segment, main department, number of departments, items, quantity, net sales, average discount rate, month, weekday, hour | actual shipping days, ship date, delivery status, order status, shipping delay days, benefit/profit, the label itself |
Year is not used as a feature, because the test period contains a year the model has not seen.

## 3. Split and selection
- **Chronological:** train = orders before 2017-01-01 (41,763 orders, 54.9% late-risk); test = 2017-01-01 onward (23,989 orders, 54.7% late-risk). Class balance is close to even, so no resampling was applied.
- The model is **chosen on a validation window (Jul–Dec 2016) inside the training period**, never on the test set, then refit on the full training period.
- Test period caveat: Oct 2017 onward (8,403 test orders) has single-item orders only (source structure change). Results are reported for both parts below.

## 4. Results on held-out test orders (threshold 0.5)
| Model | Validation AUC | Test accuracy | Precision (late) | Recall (late) | F1 (late) | Test ROC-AUC |
|---|---|---|---|---|---|---|
| Majority class (baseline) | 0.500 | 0.547 | 0.547 | 1.000 | 0.707 | 0.500 |
| Shipping-mode rule (baseline) | 0.728 | 0.693 | 0.845 | 0.536 | 0.656 | 0.728 |
| Logistic Regression | 0.750 | 0.701 | 0.843 | 0.557 | 0.671 | 0.745 |
| Random Forest | 0.776 | 0.718 | 0.853 | 0.586 | 0.695 | 0.767 |
| XGBoost | 0.779 | 0.717 | 0.846 | 0.591 | 0.696 | 0.768 |

**Selected model: XGBoost** (highest validation AUC). Honest reading:
- Always predicting "late" scores 54.7% accuracy; the models reach about 70–72%.
- A rule that only knows the shipping mode already reaches AUC 0.728. XGBoost adds only about 0.041 AUC. Most of the predictive power comes from shipping mode.
- Logistic Regression is weaker because it cannot represent the mode × order-time interaction described in section 6 without extra engineered features.

### Confusion matrix (XGBoost, test)
| | Predicted not late | Predicted late |
|---|---|---|
| **Actual not late** | 9,462 | 1,407 |
| **Actual late** | 5,373 | 7,747 |

Precision 84.6% (flagged orders are usually truly late-risk) but recall 59.0% (about 41% of late-risk orders are missed at this threshold). Lowering the threshold would trade precision for recall.

### Stability across the test period
Jan–Sep 2017 (comparable structure): accuracy 0.716, AUC 0.763. Oct 2017 onward: accuracy 0.719, AUC 0.776.

## 5. Feature importance (permutation, drop in test ROC-AUC)
| Feature | Importance |
|---|---|
| shipping mode | 0.1941 |
| hour | 0.0463 |
| payment type | 0.0090 |
| scheduled days | 0.0016 |
| net sales | 0.0011 |
| quantity | 0.0011 |
| market | 0.0010 |
| dow | 0.0002 |

## 6. Finding worth reporting
Same Day orders placed **before 12:00** were flagged late-risk 0.0% of the time (1,844 orders); orders placed **from 12:00** were flagged 95.4% of the time (1,727 orders). This looks like a noon cut-off rule in the data and explains why order hour ranks second in importance. The hour is known at order placement, so it is not leakage.

## 7. Risk bands (test orders)
| Band (predicted probability) | Orders | Actual late-risk share |
|---|---|---|
| Low | 3,871 | 29.5% |
| Medium | 11,227 | 38.9% |
| High | 8,891 | 85.6% |

Bands: Low ≤ 0.35, Medium 0.35–0.65, High > 0.65. Higher bands do have higher actual rates, but the Medium band is not close to a calibrated 50%.

## 8. Limitations
- The target is a post-shipment flag, not verified customer delivery; the model estimates the flag, not real customer lateness.
- Single chronological split and default-style hyperparameters; no tuning beyond a small fixed setting, no cross-validation across time.
- The strong noon pattern and the fixed scheduled days per mode suggest a rule-driven (possibly synthetic) dataset; patterns may not transfer to real operations.
- Test period includes the Oct 2017 structure change. No fairness analysis by customer group was done; customer attributes are limited to segment and geography.
- These are model estimates on past orders, not live operational predictions.

## 9. Reproduce
`python python/scripts/06_train_model.py` (needs `dataset/cleaned/logistics360_clean.csv`, pandas, scikit-learn, xgboost). In Colab, upload the cleaned CSV to `/content` and run all cells.
