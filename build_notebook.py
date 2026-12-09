from pathlib import Path
import nbformat as nbf


ROOT = Path(__file__).resolve().parent
NOTEBOOK = ROOT / "phishing_detection_reproduction.ipynb"

nb = nbf.v4.new_notebook()
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.14"},
}

cells = []

def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))

def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip()))


md(r"""
# Reproducing and Critically Evaluating a Phishing Website Detector

**Course:** Data Science in Cybersecurity  
**Student:** Galia Faour, 214673840  
**Selected source:** Nicolas Papernot, *Detecting phishing websites using a decision tree*  
**Original repository:** https://github.com/npapernot/phishing-detection  
**Dataset:** UCI Phishing Websites, DOI: https://doi.org/10.24432/C51W2X

## Research question

Can the tutorial's claim of approximately 90.5% accuracy be reproduced, and does that number provide enough evidence that the detector would be useful in a cybersecurity setting?

This notebook first recreates the source's hard-coded split. It then performs a stronger evaluation after auditing duplicates, class prevalence, feature semantics, data leakage risks, and multiple performance metrics. A fixed random seed is used throughout.
""")

code(r"""
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import SelectKBest, mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    fbeta_score, matthews_corrcoef, roc_auc_score, make_scorer,
    confusion_matrix, ConfusionMatrixDisplay, RocCurveDisplay,
    PrecisionRecallDisplay
)
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
warnings.filterwarnings("ignore", category=FutureWarning)
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.figsize"] = (9, 5)

ROOT = Path.cwd()
DATA_PATH = ROOT / "data" / "dataset.csv"
FIGURE_DIR = ROOT / "output" / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)
print(f"Working directory: {ROOT}")
""")

md(r"""
## 1. Data loading and semantic inspection

The repository CSV has no header, so names are taken from its `features.md`. The 30 predictors are rule-based assessments encoded as `-1`, `0`, and `1`, not continuous measurements. Depending on the feature, the values mean legitimate, suspicious, or phishing. Treating them as ordinary continuous variables without reading their definitions would therefore be misleading.
""")

code(r"""
FEATURES = [
    "having_IP_Address", "URL_Length", "Shortening_Service", "having_At_Symbol",
    "double_slash_redirecting", "Prefix_Suffix", "having_Sub_Domain", "SSLfinal_State",
    "Domain_registration_length", "Favicon", "port", "HTTPS_token", "Request_URL",
    "URL_of_Anchor", "Links_in_tags", "SFH", "Submitting_to_email", "Abnormal_URL",
    "Redirect", "on_mouseover", "RightClick", "popUpWindow", "Iframe", "age_of_domain",
    "DNSRecord", "web_traffic", "Page_Rank", "Google_Index",
    "Links_pointing_to_page", "Statistical_report"
]
TARGET = "Result"

raw = pd.read_csv(DATA_PATH, header=None, names=FEATURES + [TARGET])
raw.index.name = "row_id"
print(f"Rows: {raw.shape[0]:,}; predictors: {raw.shape[1]-1}; target columns: 1")
display(raw.head())
display(raw.dtypes.value_counts().rename("number_of_columns"))
""")

code(r"""
quality_summary = pd.Series({
    "rows": len(raw),
    "predictors": len(FEATURES),
    "missing_cells": int(raw.isna().sum().sum()),
    "exact_duplicate_rows": int(raw.duplicated().sum()),
    "constant_predictors": int((raw[FEATURES].nunique() == 1).sum()),
    "duplicate_predictor_columns": int(raw[FEATURES].T.duplicated().sum()),
}, name="value")
display(quality_summary.to_frame())

invalid_values = {
    col: sorted(set(raw[col].unique()) - {-1, 0, 1})
    for col in raw.columns
}
invalid_values = {k: v for k, v in invalid_values.items() if v}
print("Unexpected encoded values:", invalid_values or "None")

# Identical feature vectors can occasionally have opposite labels.
label_counts_per_pattern = raw.groupby(FEATURES, dropna=False)[TARGET].nunique()
conflicting_patterns = int((label_counts_per_pattern > 1).sum())
print("Feature patterns with conflicting labels:", conflicting_patterns)
""")

md(r"""
### Data-quality interpretation

- There are no missing values, constant predictors, or exactly duplicated predictor columns.
- Exact duplicated rows are removed before the improved split. Otherwise an identical observation can appear in both training and test sets and make generalization look easier than it is.
- Some identical feature patterns have conflicting labels. This indicates label ambiguity, measurement limitations, or insufficient features; a deterministic classifier cannot correctly separate both labels for the same vector.
- The row index is merely an imported row identifier. It is not a meaningful cybersecurity feature and is excluded.
- No timestamp or collection-time field exists. A temporal split and concept-drift analysis are impossible, which is a major limitation because phishing tactics and infrastructure change over time.
""")

md("## 2. Exploratory data analysis")

code(r"""
class_counts = raw[TARGET].map({-1: "Legitimate", 1: "Phishing"}).value_counts()
class_share = (class_counts / class_counts.sum()).rename("share")
display(pd.concat([class_counts.rename("count"), class_share], axis=1))

ax = class_counts.reindex(["Legitimate", "Phishing"]).plot(
    kind="bar", color=["#2A9D8F", "#E76F51"], rot=0
)
ax.set(title="Class distribution in the repository dataset", ylabel="Websites", xlabel="Class")
for container in ax.containers:
    ax.bar_label(container, fmt="%.0f")
plt.tight_layout()
plt.savefig(FIGURE_DIR / "class_distribution.png", dpi=180)
plt.show()
""")

md(r"""
The sample is relatively balanced compared with real deployment, where legitimate pages greatly outnumber phishing pages. This is **prevalence shift**: accuracy and predictive values measured here will not transfer directly to production. A low false-positive rate can still produce many false alarms when the base rate of phishing is low. The tutorial neither models this deployment prevalence nor discusses sampling.
""")

code(r"""
value_counts = pd.DataFrame({
    col: raw[col].value_counts(normalize=True).reindex([-1, 0, 1], fill_value=0)
    for col in FEATURES
}).T
value_counts.columns = ["-1", "0", "1"]
display(value_counts.head(10).style.format("{:.1%}"))

value_counts.plot(kind="bar", stacked=True, figsize=(14, 6),
                  color=["#264653", "#E9C46A", "#E76F51"])
plt.title("Encoded-value distribution for all predictors")
plt.ylabel("Proportion")
plt.xlabel("Predictor")
plt.legend(title="Encoded value", ncol=3)
plt.xticks(rotation=75, ha="right")
plt.tight_layout()
plt.savefig(FIGURE_DIR / "feature_distributions.png", dpi=180)
plt.show()
""")

md(r"""
### Outliers

Classical numeric outlier rules such as z-scores or IQR fences are inappropriate here because every predictor is a bounded categorical/ordinal code. Values outside `{-1, 0, 1}` are the relevant anomaly check, and none occur. Rare *combinations* of feature values may still be important, but they should not be deleted automatically: unusual combinations can be exactly what makes a phishing page suspicious.

### Correlation choice

Spearman's rank correlation is used as an exploratory redundancy screen because the predictors are ordered codes and relationships need not be linear. Mathematically it is Pearson correlation applied to ranks. It captures monotonic association and is less dependent on equal numeric spacing than Pearson. Its limits are important: ties are abundant, the meaning of `-1/0/1` is feature-specific, correlation is not causation, and association with the label does not prove deployable predictive value. Kendall would also handle ranks but is slower and gives a concordance interpretation; Pearson would impose stronger interval/linear assumptions.
""")

code(r"""
spearman = raw.corr(method="spearman")
target_corr = spearman[TARGET].drop(TARGET).sort_values(key=abs, ascending=False)
display(target_corr.rename("Spearman rho with target").to_frame().head(12))

plt.figure(figsize=(11, 9))
sns.heatmap(spearman, cmap="vlag", center=0, vmin=-1, vmax=1,
            xticklabels=True, yticklabels=True, cbar_kws={"label": "Spearman rho"})
plt.title("Spearman correlation: ordinal redundancy screen")
plt.xticks(fontsize=6)
plt.yticks(fontsize=6)
plt.tight_layout()
plt.savefig(FIGURE_DIR / "spearman_heatmap.png", dpi=180)
plt.show()

upper = spearman.loc[FEATURES, FEATURES].where(
    np.triu(np.ones((len(FEATURES), len(FEATURES)), dtype=bool), k=1)
)
high_pairs = (upper.stack().abs().sort_values(ascending=False).head(10)
              .rename("absolute_rho").to_frame())
display(high_pairs)
""")

md(r"""
The crosstab below connects one high-signal feature to the cybersecurity outcome. `SSLfinal_State` is not merely a mathematical correlate: certificate state and HTTPS configuration can expose suspicious infrastructure. However, attackers can obtain valid certificates, so this feature may decay over time and must not be treated as proof of legitimacy.
""")

code(r"""
ssl_crosstab = pd.crosstab(raw["SSLfinal_State"], raw[TARGET], normalize="index")
ssl_crosstab.columns = ["Legitimate (-1)", "Phishing (1)"]
display(ssl_crosstab.style.format("{:.1%}"))
""")

md(r"""
## 3. Reproduction of the source

The original code uses Python 2 `print` syntax, loads all rows, trains on rows `0:2000`, and tests on every remaining row. The README instead says that only 456 test rows exist. The current repository file contains 11,055 rows, while UCI also documents 11,055 instances. Therefore the current code actually tests on 9,055 rows. This is a documentation/version-control inconsistency.

We reproduce both reasonable interpretations:

1. Execute the code's actual slicing logic on the current file.
2. Restrict to the 2,456 rows described in the README, then test the last 456.

The fixed seed makes the rerun stable; the original does not set one.
""")

code(r"""
def metric_row(y_true, y_pred, y_score=None):
    result = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, pos_label=1),
        "recall": recall_score(y_true, y_pred, pos_label=1),
        "f1": f1_score(y_true, y_pred, pos_label=1),
        "f2": fbeta_score(y_true, y_pred, beta=2, pos_label=1),
        "mcc": matthews_corrcoef(y_true, y_pred),
    }
    if y_score is not None:
        result["roc_auc"] = roc_auc_score(y_true, y_score)
    return result

X_raw, y_raw = raw[FEATURES], raw[TARGET]

source_model_all = DecisionTreeClassifier(random_state=RANDOM_STATE)
source_model_all.fit(X_raw.iloc[:2000], y_raw.iloc[:2000])
pred_all = source_model_all.predict(X_raw.iloc[2000:])

source_model_2456 = DecisionTreeClassifier(random_state=RANDOM_STATE)
source_model_2456.fit(X_raw.iloc[:2000], y_raw.iloc[:2000])
pred_2456 = source_model_2456.predict(X_raw.iloc[2000:2456])

reproduction = pd.DataFrame({
    "Current code behavior (9,055 test rows)": metric_row(y_raw.iloc[2000:], pred_all),
    "README interpretation (456 test rows)": metric_row(y_raw.iloc[2000:2456], pred_2456),
}).T
display(reproduction.style.format("{:.4f}"))
""")

md(r"""
## 4. Feature engineering and leakage controls

The source performs no explicit transformation, encoding, scaling, feature creation, or selection. The dataset creators already performed substantial hidden feature engineering: raw URLs and webpage/domain properties were converted into 30 hand-crafted risk indicators. Because the raw URLs and extraction code are absent, this preprocessing cannot be reproduced or audited.

Our changes are deliberately conservative:

- Remove exact duplicate rows before splitting to reduce direct train-test contamination.
- Preserve the semantic `-1/0/1` codes rather than one-hot encoding. For the linear model, standardization keeps optimization stable and coefficients comparable; tree models do not require scaling.
- Use stratification to preserve class proportions.
- Compare three model families under the same split and five-fold stratified cross-validation.
- Keep all preprocessing inside pipelines to prevent leakage.
- Test mutual-information feature selection separately rather than claiming it is automatically beneficial.

Potential future features include lexical URL character entropy, domain age in days, DNS/ASN reputation, redirect-chain depth, certificate age/issuer, HTML form destinations, JavaScript obfuscation, brand-name similarity, and collection time. These must be captured at prediction time without contacting dangerous content unnecessarily.
""")

code(r"""
clean = raw.drop_duplicates().reset_index(drop=True)
X = clean[FEATURES]
y = clean[TARGET]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE
)

print(f"Rows after exact-deduplication: {len(clean):,}")
print(f"Train: {len(X_train):,}; test: {len(X_test):,}")
print("Train prevalence:", y_train.value_counts(normalize=True).sort_index().round(4).to_dict())
print("Test prevalence:", y_test.value_counts(normalize=True).sort_index().round(4).to_dict())
""")

code(r"""
models = {
    "Logistic Regression": Pipeline([
        ("scale", StandardScaler()),
        ("model", LogisticRegression(max_iter=2000, class_weight="balanced",
                                     random_state=RANDOM_STATE)),
    ]),
    "Decision Tree": DecisionTreeClassifier(
        max_depth=8, min_samples_leaf=5, class_weight="balanced",
        random_state=RANDOM_STATE,
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample",
        n_jobs=1, random_state=RANDOM_STATE,
    ),
}

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
scoring = {
    "accuracy": "accuracy", "precision": "precision", "recall": "recall",
    "f1": "f1", "roc_auc": "roc_auc",
    "mcc": make_scorer(matthews_corrcoef),
}

cv_rows = []
for name, model in models.items():
    scores = cross_validate(model, X_train, y_train, cv=cv, scoring=scoring, n_jobs=1)
    row = {"model": name}
    for metric in scoring:
        row[f"cv_{metric}_mean"] = scores[f"test_{metric}"].mean()
        row[f"cv_{metric}_sd"] = scores[f"test_{metric}"].std()
    cv_rows.append(row)

cv_results = pd.DataFrame(cv_rows).set_index("model")
display(cv_results[["cv_accuracy_mean", "cv_recall_mean", "cv_f1_mean",
                    "cv_mcc_mean", "cv_roc_auc_mean"]].style.format("{:.4f}"))
""")

md(r"""
## 5. Evaluation

For phishing as the positive class:

- **Accuracy** = $(TP+TN)/(TP+TN+FP+FN)$: overall correctness, but it can hide minority-class failures.
- **Precision** = $TP/(TP+FP)$: among alerts, the fraction that are truly phishing. Low precision wastes analyst time and blocks legitimate pages.
- **Recall** = $TP/(TP+FN)$: among phishing pages, the fraction detected. False negatives expose users to credential theft.
- **F1** = $2PR/(P+R)$: harmonic balance of precision and recall.
- **F2** = $5PR/(4P+R)$: weights recall more strongly, appropriate when a missed phishing page is considered costlier than an investigation.
- **MCC** = $(TP\cdot TN-FP\cdot FN)/\sqrt{(TP+FP)(TP+FN)(TN+FP)(TN+FN)}$: a balanced summary using all confusion-matrix cells; 1 is perfect, 0 is chance-like, and -1 is total disagreement.
- **ROC-AUC**: probability that a random phishing page receives a higher score than a random legitimate page across thresholds. It is threshold-independent but can appear optimistic under extreme deployment imbalance, so precision-recall behavior also matters.

No metric is sufficient alone. The operational threshold should reflect the relative cost of missed phishing pages, blocked legitimate pages, and analyst workload.
""")

code(r"""
test_rows = []
fitted_models = {}
predictions = {}
scores = {}

for name, model in models.items():
    fitted = clone(model).fit(X_train, y_train)
    pred = fitted.predict(X_test)
    score = fitted.predict_proba(X_test)[:, 1]
    fitted_models[name] = fitted
    predictions[name] = pred
    scores[name] = score
    test_rows.append({"model": name, **metric_row(y_test, pred, score)})

test_results = pd.DataFrame(test_rows).set_index("model")
display(test_results.style.format("{:.4f}").highlight_max(axis=0, color="#d8f3dc"))
""")

code(r"""
fig, axes = plt.subplots(1, 3, figsize=(15, 4))
for ax, (name, pred) in zip(axes, predictions.items()):
    ConfusionMatrixDisplay.from_predictions(
        y_test, pred, labels=[-1, 1], display_labels=["Legitimate", "Phishing"],
        cmap="Blues", colorbar=False, ax=ax
    )
    ax.grid(False)
    ax.set_title(name)
fig.suptitle("Held-out confusion matrices after exact-deduplication", y=1.03)
plt.tight_layout()
plt.savefig(FIGURE_DIR / "confusion_matrices.png", dpi=180, bbox_inches="tight")
plt.show()
""")

code(r"""
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
for name in models:
    RocCurveDisplay.from_predictions(y_test, scores[name], name=name, ax=axes[0])
    PrecisionRecallDisplay.from_predictions(y_test, scores[name], name=name, ax=axes[1])
axes[0].set_title("ROC curves")
axes[1].set_title("Precision-recall curves")
plt.tight_layout()
plt.savefig(FIGURE_DIR / "roc_pr_curves.png", dpi=180)
plt.show()
""")

md("### Threshold trade-off and error analysis")

code(r"""
rf_scores = scores["Random Forest"]
threshold_rows = []
for threshold in [0.30, 0.40, 0.50, 0.60, 0.70]:
    pred = np.where(rf_scores >= threshold, 1, -1)
    tn, fp, fn, tp = confusion_matrix(y_test, pred, labels=[-1, 1]).ravel()
    threshold_rows.append({
        "threshold": threshold, "false_positives": fp, "false_negatives": fn,
        **metric_row(y_test, pred, rf_scores)
    })
threshold_results = pd.DataFrame(threshold_rows).set_index("threshold")
display(threshold_results[["false_positives", "false_negatives", "precision",
                           "recall", "f1", "f2", "mcc"]].style.format({
    "precision": "{:.3f}", "recall": "{:.3f}", "f1": "{:.3f}",
    "f2": "{:.3f}", "mcc": "{:.3f}"}))
""")

code(r"""
rf_pred = predictions["Random Forest"]
error_mask = rf_pred != y_test.to_numpy()
error_rows = X_test.loc[error_mask].copy()
error_rows["true_label"] = y_test.loc[error_mask]
error_rows["predicted_label"] = rf_pred[error_mask]
error_rows["phishing_probability"] = rf_scores[error_mask]

print("Total Random Forest errors:", len(error_rows))
display(error_rows.sort_values("phishing_probability").head(5))
display(error_rows.sort_values("phishing_probability", ascending=False).head(5))

error_profile = error_rows.groupby(["true_label", "predicted_label"])[FEATURES].mean().T
error_profile.columns = [f"true_{a}_pred_{b}" for a, b in error_profile.columns]
display(error_profile.head(12))
""")

md(r"""
False positives may block legitimate sites and create alert fatigue; false negatives leave phishing pages unblocked. Lowering the threshold generally catches more phishing pages but increases legitimate-site alerts. The table makes this policy choice explicit rather than presenting 0.5 as universally correct. The ambiguous duplicate feature patterns help explain why some errors are irreducible with these 30 predictors.
""")

md("### Feature importance and a feature-selection experiment")

code(r"""
rf = fitted_models["Random Forest"]
importance = pd.Series(rf.feature_importances_, index=FEATURES).sort_values(ascending=False)
display(importance.head(12).rename("Random Forest importance").to_frame())

importance.head(12).sort_values().plot(kind="barh", color="#457B9D")
plt.title("Random Forest impurity-based feature importance")
plt.xlabel("Importance")
plt.tight_layout()
plt.savefig(FIGURE_DIR / "feature_importance.png", dpi=180)
plt.show()
""")

code(r"""
selector_model = Pipeline([
    ("select", SelectKBest(mutual_info_classif, k=15)),
    ("scale", StandardScaler()),
    ("model", LogisticRegression(max_iter=2000, class_weight="balanced",
                                 random_state=RANDOM_STATE)),
])
selector_scores = cross_validate(
    selector_model, X_train, y_train, cv=cv,
    scoring={"f1": "f1", "mcc": scoring["mcc"], "roc_auc": "roc_auc"}, n_jobs=1
)
selection_comparison = pd.DataFrame({
    "All 30 features": {
        "cv_f1": cv_results.loc["Logistic Regression", "cv_f1_mean"],
        "cv_mcc": cv_results.loc["Logistic Regression", "cv_mcc_mean"],
        "cv_roc_auc": cv_results.loc["Logistic Regression", "cv_roc_auc_mean"],
    },
    "Top 15 mutual-information features": {
        "cv_f1": selector_scores["test_f1"].mean(),
        "cv_mcc": selector_scores["test_mcc"].mean(),
        "cv_roc_auc": selector_scores["test_roc_auc"].mean(),
    },
}).T
display(selection_comparison.style.format("{:.4f}"))
""")

md(r"""
Impurity importance describes how often a Random Forest used a feature to reduce impurity; it does not establish causality and can distribute credit unpredictably among correlated predictors. The mutual-information experiment tests whether redundancy removal helps a linear model. Any difference should be interpreted through cross-validation rather than the held-out test set, preserving the test set for final evaluation.
""")

md(r"""
## 6. Critical evaluation of the author's claims

**Claim 1: the decision tree reaches about 90.5% accuracy.** The current code behavior produces a similar accuracy, but this numerical agreement is accidental evidence at best: the current file has 11,055 rows, not the 2,456 described by the tutorial. Restricting the file to the documented 2,456 rows produces a materially different result. The claim is therefore only partially reproducible.

**Claim 2: logistic regression performs worse.** The improved comparison generally supports a tree-family advantage on this dataset, especially for Random Forest. However, the source gives no hyperparameters, uncertainty, cross-validation, or non-accuracy metrics, so its broad comparison is weak.

**Methodological limitations.** The source uses a fixed row-order split with no justification or stratification, reports accuracy alone, supplies no random seed, conducts no EDA or error analysis, and omits deployment prevalence. The code is Python 2 and fails unchanged on Python 3. The current repository is internally inconsistent about dataset size. Exact duplicates and conflicting labels are not analyzed. The raw URL-to-feature extraction pipeline and timestamps are missing, preventing full reproduction and temporal validity checks.

**What remains valuable.** The tutorial is concise, provides the data and core model code, and demonstrates an accessible supervised-learning baseline. Its 90.5% result is plausible for this benchmark. It should be treated as an educational demonstration, not evidence of production readiness.
""")

md(r"""
## 7. Conclusions

The original headline is approximately reproducible under the current code's slicing behavior, but the evaluation does not justify deploying the detector. After removing exact duplicates and using a stratified held-out split plus five-fold cross-validation, all three models retain useful signal and the Random Forest performs best on the selected metrics. That strengthens the conclusion that the hand-crafted features are predictive within this benchmark, while not validating real-world generalization.

The most important lesson is that a high accuracy number is not the same as a secure system. Dataset versioning, duplicate leakage, prevalence shift, temporal drift, missing extraction code, ambiguous labels, and the operational costs of false positives and false negatives all matter. A future study should collect timestamped raw URLs, group observations by domain/campaign, use an out-of-time test set, calibrate probabilities, evaluate under realistic prevalence, and monitor drift after deployment.

**Recommendation:** use this work as a classroom baseline or controlled benchmark, but do not use the tutorial's model unchanged for real phishing protection.
""")

code(r"""
summary = {
    "raw_rows": int(len(raw)),
    "raw_predictors": int(len(FEATURES)),
    "exact_duplicate_rows": int(raw.duplicated().sum()),
    "unique_rows": int(len(clean)),
    "conflicting_feature_patterns": conflicting_patterns,
    "class_counts": {str(k): int(v) for k, v in raw[TARGET].value_counts().items()},
    "source_current_behavior": {k: float(v) for k, v in reproduction.iloc[0].dropna().items()},
    "source_readme_interpretation": {k: float(v) for k, v in reproduction.iloc[1].dropna().items()},
    "test_results": {
        model: {metric: float(value) for metric, value in row.items()}
        for model, row in test_results.to_dict(orient="index").items()
    },
    "cv_results": {
        model: {metric: float(value) for metric, value in row.items()}
        for model, row in cv_results.to_dict(orient="index").items()
    },
    "threshold_results": {
        str(index): {metric: float(value) for metric, value in row.items()}
        for index, row in threshold_results.to_dict(orient="index").items()
    },
    "top_features": {k: float(v) for k, v in importance.head(12).items()},
}
(ROOT / "output").mkdir(exist_ok=True)
with open(ROOT / "output" / "results.json", "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)
print("Saved reproducible results to output/results.json")
""")

md(r"""
## References

1. Papernot, N. *Detecting phishing websites using a decision tree*. https://github.com/npapernot/phishing-detection
2. Mohammad, R., & McCluskey, L. (2012). *Phishing Websites* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C51W2X
3. Mohammad, R. M., Thabtah, F., & McCluskey, L. (2012). *An assessment of features related to phishing websites using an automated technique*.
4. scikit-learn documentation. https://scikit-learn.org/stable/
""")

nb["cells"] = cells
nbf.write(nb, NOTEBOOK)
print(f"Wrote {NOTEBOOK}")
