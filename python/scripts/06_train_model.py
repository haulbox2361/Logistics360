# %% [markdown]
# # LOGISTICS 360 - Phase 8: Late-delivery-risk model
# **Use case:** estimate, AT ORDER PLACEMENT, whether an order will be flagged `Late_delivery_risk = 1`.
# **Target meaning (verified in the audit):** the flag is 1 when actual shipping days > scheduled days. It is computed after shipping and is NOT verified customer-delivery lateness.
# **Leakage rule:** only information known when the order is placed is used. Excluded: actual shipping days, shipping date, delivery status, order status (known later), delay days, benefit/profit.
# **Grain:** one row per ORDER (the label is identical for every item of an order), so items of one order can never be split across train and test.
# **Split:** chronological. Train = orders before 2017-01-01. Test = orders from 2017-01-01. Model choice uses a validation window inside the training period (Jul-Dec 2016), never the test set.
# Colab: upload `logistics360_clean.csv` to /content (or edit DATA below), then Runtime > Run all. Outputs are written next to it.

# %%
import json, warnings
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix, classification_report)
warnings.filterwarnings("ignore")
try:
    from xgboost import XGBClassifier
except Exception:
    XGBClassifier = None

try:
    ROOT = Path(__file__).resolve().parents[2]
except NameError:                      # running in a notebook
    ROOT = Path(".")
DATA = ROOT / "dataset/cleaned/logistics360_clean.csv"
if not DATA.exists(): DATA = Path("/content/logistics360_clean.csv")
OUT = ROOT / "dataset/predictions"; OUT.mkdir(parents=True, exist_ok=True)
(ROOT / "web/data").mkdir(parents=True, exist_ok=True)
SEED = 42

# %% [markdown]
# ## 1-3. Load, inspect and build the order-level table

# %%
d = pd.read_csv(DATA, encoding="utf-8-sig", parse_dates=["Order Date", "Order DateTime"])
print("items:", len(d), "orders:", d["Order ID"].nunique())
assert (d.groupby("Order ID")["Late Delivery Risk"].nunique() == 1).all(), "label must be constant within an order"
g = d.groupby("Order ID")
o = pd.DataFrame({
    "date": g["Order Date"].first(), "hour": g["Order DateTime"].first().dt.hour,
    "shipping_mode": g["Shipping Mode"].first(), "scheduled_days": g["Shipping Days Scheduled"].first(),
    "market": g["Market"].first(), "region": g["Region"].first(), "country": g["Country"].first(),
    "payment_type": g["Payment Type"].first(), "segment": g["Customer Segment"].first(),
    "n_items": g.size(), "quantity": g["Quantity"].sum(), "net_sales": g["Net Sales"].sum(),
    "avg_discount_rate": g["Discount Rate"].mean(), "n_departments": g["Department"].nunique(),
    "main_department": g["Department"].agg(lambda s: s.value_counts().index[0]),
    "late": g["Late Delivery Risk"].first()}).reset_index()
o["month"] = o["date"].dt.month; o["dow"] = o["date"].dt.dayofweek
CAT = ["shipping_mode", "market", "region", "country", "payment_type", "segment", "main_department"]
NUM = ["scheduled_days", "n_items", "quantity", "net_sales", "avg_discount_rate", "n_departments", "month", "dow", "hour"]
FEATURES = CAT + NUM
print("target share late:", round(o.late.mean(), 4))

# %% [markdown]
# ## 4-7. Chronological split (train < 2017-01-01 <= test) and validation window

# %%
SPLIT, VAL_START = pd.Timestamp("2017-01-01"), pd.Timestamp("2016-07-01")
train, test = o[o.date < SPLIT].copy(), o[o.date >= SPLIT].copy()
fit_part, val_part = train[train.date < VAL_START], train[train.date >= VAL_START]
print(f"train {len(train)} (late {train.late.mean():.3f}) | test {len(test)} (late {test.late.mean():.3f}) | validation {len(val_part)}")
test_comparable = test[test.date <= "2017-09-30"]; test_late_structure = test[test.date > "2017-09-30"]

# %% [markdown]
# ## 8-12. Models: baselines first, then Logistic Regression, Random Forest, XGBoost

# %%
def prep():
    return ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", min_frequency=30), CAT), ("n", StandardScaler(), NUM)])
models = {
    "Logistic Regression": lambda: Pipeline([("p", prep()), ("m", LogisticRegression(max_iter=2000, C=1.0))]),
    "Random Forest": lambda: Pipeline([("p", prep()), ("m", RandomForestClassifier(n_estimators=200, min_samples_leaf=25, n_jobs=-1, random_state=SEED))]),
}
if XGBClassifier is not None:
    models["XGBoost"] = lambda: Pipeline([("p", prep()), ("m", XGBClassifier(n_estimators=250, max_depth=4, learning_rate=0.06, subsample=0.9, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=1))])

class ModeRule:
    """Baseline that only knows the shipping mode: predicts the late-rate seen in training for that mode."""
    def fit(self, X, y): self.r = y.groupby(X["shipping_mode"]).mean().to_dict(); self.g = y.mean(); return self
    def predict_proba(self, X): p = X["shipping_mode"].map(self.r).fillna(self.g).values; return np.c_[1 - p, p]
class Majority:
    def fit(self, X, y): self.p = float(y.mean() > .5); return self
    def predict_proba(self, X): return np.c_[np.full(len(X), 1 - self.p), np.full(len(X), self.p)]

def metrics(y, p, thr=0.5):
    yh = (p >= thr).astype(int); tn, fp, fn, tp = confusion_matrix(y, yh, labels=[0, 1]).ravel()
    return dict(accuracy=accuracy_score(y, yh), precision=precision_score(y, yh, zero_division=0), recall=recall_score(y, yh, zero_division=0),
                f1=f1_score(y, yh, zero_division=0), roc_auc=roc_auc_score(y, p) if len(set(p)) > 1 else 0.5, tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp))
def build(name):
    return {"Majority class (baseline)": Majority, "Shipping-mode rule (baseline)": ModeRule}.get(name, lambda: models[name]())()

names = ["Majority class (baseline)", "Shipping-mode rule (baseline)"] + list(models)
res, val_auc, fitted, proba_test = {}, {}, {}, {}
for n in names:
    m = build(n).fit(fit_part[FEATURES], fit_part.late)                                  # validation score (model selection only)
    val_auc[n] = roc_auc_score(val_part.late, m.predict_proba(val_part[FEATURES])[:, 1]) if n != "Majority class (baseline)" else 0.5
    m = build(n).fit(train[FEATURES], train.late)                                         # final fit on the full training period
    fitted[n] = m; proba_test[n] = m.predict_proba(test[FEATURES])[:, 1]; res[n] = metrics(test.late, proba_test[n])
    print(f"{n:32s} val AUC {val_auc[n]:.3f} | TEST acc {res[n]['accuracy']:.3f} prec {res[n]['precision']:.3f} rec {res[n]['recall']:.3f} f1 {res[n]['f1']:.3f} auc {res[n]['roc_auc']:.3f}")

# %% [markdown]
# ## 13-15. Model choice (by validation AUC, not test), interpretation

# %%
real = list(models)
best = max(real, key=lambda n: val_auc[n]); print("Selected model:", best)
pt = proba_test[best]
print(classification_report(test.late, (pt >= .5).astype(int), target_names=["not late-risk", "late-risk"], digits=3))
sub = test.sample(min(6000, len(test)), random_state=SEED)
pi = permutation_importance(fitted[best], sub[FEATURES], sub.late, scoring="roc_auc", n_repeats=3, random_state=SEED, n_jobs=1)
fi = sorted(zip(FEATURES, pi.importances_mean), key=lambda t: -t[1])
print("permutation importance (AUC drop):", [(f, round(v, 4)) for f, v in fi[:8]])
res_cmp = metrics(test_comparable.late, fitted[best].predict_proba(test_comparable[FEATURES])[:, 1])
res_late = metrics(test_late_structure.late, fitted[best].predict_proba(test_late_structure[FEATURES])[:, 1])
print("best model on Jan-Sep 2017:", {k: round(v, 3) for k, v in res_cmp.items() if k in ("accuracy", "roc_auc")}, "| Oct 2017+:", {k: round(v, 3) for k, v in res_late.items() if k in ("accuracy", "roc_auc")})

# %% [markdown]
# ## 16-17. Predictions + exports (no personal data: Order ID, date, geography, mode, label, probability)

# %%
o["split"] = np.where(o.date < SPLIT, "train", "test")
o["predicted_probability"] = fitted[best].predict_proba(o[FEATURES])[:, 1].round(4)
o["predicted_late_risk"] = (o.predicted_probability >= .5).astype(int)
o["risk_band"] = pd.cut(o.predicted_probability, [-.01, .35, .65, 1.0], labels=["Low", "Medium", "High"])
o["model"] = best
o[["Order ID", "date", "split", "market", "region", "country", "shipping_mode", "late", "predicted_probability", "predicted_late_risk", "risk_band", "model"]] \
    .rename(columns={"date": "order_date", "late": "actual_late_risk"}).to_csv(OUT / "order_risk_predictions.csv", index=False)
te = o[o.split == "test"]
def by(col, minn=1):
    t = te.groupby(col).agg(n=("late", "size"), act=("late", "mean"), pred=("predicted_probability", "mean")); t = t[t.n >= minn]
    return [[f"{i} · actual {a*100:.0f}%", round(float(p), 4)] for i, a, p in zip(t.index, t.act, t.pred)]
te = te.assign(period=np.where(te.hour < 12, "before 12:00", "from 12:00"))
seg = te.groupby(["shipping_mode", "period"]).agg(n=("late", "size"), act=("late", "mean"), pred=("predicted_probability", "mean")).query("n >= 200").sort_values("pred", ascending=False)
sd = o[o.shipping_mode == "Same Day"]; sd_pre, sd_post = sd[sd.hour < 12], sd[sd.hour >= 12]
finding = {"same_day_before_noon_late": round(float(sd_pre.late.mean()), 4), "same_day_before_noon_orders": len(sd_pre),
           "same_day_from_noon_late": round(float(sd_post.late.mean()), 4), "same_day_from_noon_orders": len(sd_post)}
print("finding:", finding)
band = te.groupby("risk_band").agg(n=("late", "size"), act=("late", "mean")).round(4)
cm = res[best]
ml = {
 "note": f"Model results on held-out orders from 1 Jan 2017 onward (train: before 2017). Estimates from a model, not live operational predictions. The year selector does not apply to this page.",
 "best": best, "k": {"test_n": len(test), "acc": cm["accuracy"], "auc": cm["roc_auc"], "prec": cm["precision"], "rec": cm["recall"], "f1": cm["f1"]},
 "cmp": [[n, round(res[n]["roc_auc"], 6)] for n in names], "cm": [[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]],
 "fi": [[f.replace("_", " "), round(max(v, 0), 4)] for f, v in fi[:8]],
 "bymode": by("shipping_mode"), "bymkt": by("market"),
 "seg": [[f"{m} · {k} · actual {r.act*100:.0f}%", round(float(r.pred), 4)] for (m, k), r in seg.head(8).iterrows()], "finding": finding,
 "metrics": {n: {k: round(v, 4) for k, v in res[n].items()} for n in names}, "val_auc": {n: round(v, 4) for n, v in val_auc.items()},
 "split": {"train_orders": len(train), "test_orders": len(test), "train_late": round(train.late.mean(), 4), "test_late": round(test.late.mean(), 4),
           "test_pred_late": round(float((pt >= .5).mean()), 4), "jan_sep_2017": {k: round(v, 4) for k, v in res_cmp.items() if k in ("accuracy", "roc_auc", "precision", "recall", "f1")},
           "oct_2017_on": {k: round(v, 4) for k, v in res_late.items() if k in ("accuracy", "roc_auc", "precision", "recall", "f1")}, "n_oct_on": len(test_late_structure)},
 "lookup": {f"{m}|{k}|{q}": [round(float(r.pred), 3), round(float(r.act), 3), int(r.n)] for (m, k, q), r in te.groupby(["shipping_mode", "market", "period"]).agg(n=("late", "size"), act=("late", "mean"), pred=("predicted_probability", "mean")).query("n >= 30").iterrows()},
 "bands": {str(k): {"orders": int(r.n), "actual_late": float(r.act)} for k, r in band.iterrows()}, "features": FEATURES}
(ROOT / "web/data/ml.json").write_text(json.dumps(ml, separators=(",", ":")))
(ROOT / "documentation/model_results.json").write_text(json.dumps(ml, indent=2))
print("done:", OUT / "order_risk_predictions.csv", "| bands:", ml["bands"])
