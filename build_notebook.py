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


def md(text: str) -> None:
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(text: str) -> None:
    cells.append(nbf.v4.new_code_cell(text.strip()))


md(r"""
# Explainable Phishing Website Detection Using Gradient-Boosted Ensembles, Lexical URL Profiling, and Prevalence-Aware Calibration

**University:** Dr. Babasaheb Ambedkar Marathwada University (Chhatrapati Sambhajinagar)  
**Department:** University Department of Management Science  
**Class:** MCA 2nd Year (3rd Semester) | **Academic Year:** 2026–2027  
**Submitted By:** Deepali Goyal (`2025015201993046`), Abhi Kamboj (`2025015201992693`), Jay Chavan (`2025015201993093`)  
**Under the Guidance of:** Dr. Sathish Bhalshankar, Dr. Yashwant Waykar  

## Research Overview

This notebook upgrades the legacy phishing detection reproduction into a dual-track, publication-grade security study:

1. **Track 1 — Legacy Benchmark Audit (`UCI #327`, 11,055 rows):** Audits Nicolas Papernot's 2015 decision-tree tutorial, uncovers 5,206 exact duplicates and 64 conflicting feature patterns, and benchmarks 8 model families (`LogisticRegression`, `DecisionTree`, `RandomForest`, `HistGradientBoosting`, `XGBoost`, `LightGBM`, `CatBoost`, `MLP`) with SHAP explainability and McNemar testing.
2. **Track 2 — Modern Pre-Fetch Raw-URL Pipeline (`PhiUSIIL UCI #967`, 235,795 URLs):** Resolves the legacy dataset's missing URLs by engineering 28 deterministic pre-fetch lexical, entropy, and deception features (`src/url_features.py`) combined with character (3–5)-gram TF-IDF features in a domain-grouped out-of-fold **Hybrid Stacking Ensemble**, evaluated via SHAP attributions, calibration (`ECE` / `Brier`), low-FPR policies, and Bayesian prevalence-shift modeling.
""")

code(r"""
import json
from pathlib import Path
import sys

import pandas as pd
from IPython.display import Image, display

ROOT = Path.cwd()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import FIGURES_DIR, RESULTS_PATH
from src.predict_url import predict_url
from src.run_experiments import (
    generate_figures,
    run_track1_legacy,
    run_track2_modern,
)
from scripts.generate_arch_diagram import generate_architecture_diagram

print(f"Working directory: {ROOT}")
""")

md(r"""
## 1. System Architecture

The end-to-end dual-track research workflow enforces strict duplicate and domain-group leakage controls across both benchmarks.
""")

code(r"""
arch_path = generate_architecture_diagram()
display(Image(filename=str(arch_path), width=900))
""")

md(r"""
## 2. Track 1 — Legacy Benchmark Audit & Modern GBDT Upgrade (`UCI #327`)

We first verify the legacy dataset integrity, reproduce both slicing interpretations of the original 2015 tutorial, and benchmark modern gradient-boosted and neural classifiers after exact deduplication.
""")

code(r"""
track1 = run_track1_legacy()

audit_df = pd.Series(track1["audit"], name="count").to_frame()
display(audit_df)

repro_df = pd.DataFrame({
    "Current code slice ([2000:], n=9,055)": track1["source_current_behavior"],
    "README slice ([2000:2456], n=456)": track1["source_readme_interpretation"],
}).T[["accuracy", "precision", "recall", "f1", "f2", "mcc"]]
display(repro_df.style.format("{:.4f}"))
""")

code(r"""
t1_test_df = pd.DataFrame(track1["test_results"]).T[
    ["accuracy", "precision", "recall", "f1", "f2", "mcc", "roc_auc", "pr_auc", "brier"]
].sort_values("f1", ascending=False)
display(t1_test_df.style.format("{:.4f}").highlight_max(
    subset=["accuracy", "precision", "recall", "f1", "f2", "mcc", "roc_auc", "pr_auc"],
    color="#d8f3dc",
))

print("McNemar Test (Decision Tree vs. XGBoost):", track1["mcnemar_dt_vs_xgb"])
display(pd.Series(track1["shap_top_features"], name="Mean |SHAP|").to_frame())
""")

md(r"""
## 3. Track 2 — Modern Raw-URL Detection (`PhiUSIIL UCI #967`, 2024)

In PhiUSIIL, raw `label == 1` denotes legitimate URLs and `label == 0` denotes phishing URLs; we normalize the target so `1` consistently represents **Phishing**. All splits are grouped strictly by registered domain (`GroupShuffleSplit` and `StratifiedGroupKFold`) so zero domains appear in both training and test sets. Features are computed strictly pre-fetch from raw URL strings alone.
""")

code(r"""
track2, t2_artifacts = run_track2_modern()

display(pd.Series({k: v for k, v in track2["audit"].items() if k != "top_abused_domains"}, name="value").to_frame())
display(pd.Series(track2["audit"]["top_abused_domains"], name="phishing_url_count").to_frame())
print(
    f"PhiUSIIL https://www.<root> artifact rate -> "
    f"Legitimate: {track2['audit']['legitimate_https_www_root_pct']:.2%}, "
    f"Phishing: {track2['audit']['phishing_https_www_root_pct']:.2%}"
)
""")

code(r"""
t2_test_df = pd.DataFrame(track2["test_results"]).T[
    ["accuracy", "precision", "recall", "f1", "f2", "mcc", "roc_auc", "pr_auc", "fpr", "brier", "ece"]
].sort_values("f1", ascending=False)
display(t2_test_df.style.format("{:.4f}").highlight_max(
    subset=["accuracy", "precision", "recall", "f1", "f2", "mcc", "roc_auc", "pr_auc"],
    color="#d8f3dc",
))
print("McNemar Test (Lexical LR vs. Hybrid Stacking Ensemble):", track2["mcnemar_lr_vs_hybrid"])

print("\nTrack 2B — De-Biased Hostname-Only Results (scheme, www., and path stripped):")
t2b_df = pd.DataFrame(track2["debiased_test_results"]).T[
    ["accuracy", "precision", "recall", "f1", "f2", "mcc", "roc_auc", "pr_auc", "fpr", "ece"]
].sort_values("f1", ascending=False)
display(t2b_df.style.format("{:.4f}"))
""")

md(r"""
## 4. Explainability (SHAP), Calibration & Bayesian Prevalence-Shift

A high accuracy score on a 50/50 benchmark can still overwhelm a security operations center (SOC) when real-world phishing prevalence is 0.1%–1%. Below we inspect operating points under 1.0% and 0.1% false-positive rate targets, followed by global and local SHAP feature attributions and all publication figures.
""")

code(r"""
ops_df = pd.DataFrame(track2["operating_points"]).T
display(ops_df.style.format({
    "threshold": "{:.4f}",
    "tpr": "{:.4f}",
    "fpr": "{:.4f}",
    "precision_50pct": "{:.4f}",
    "precision_10pct": "{:.4f}",
    "precision_1pct": "{:.4f}",
    "precision_0.1pct": "{:.4f}",
    "alerts_per_10k_at_0.1pct": "{:.1f}",
}))

display(pd.DataFrame(track2["sample_local_explanation"]["contributions"]))
""")

code(r"""
generate_figures(track1, track2, t2_artifacts)

results_payload = {"track1_legacy": track1, "track2_modern": track2}
RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
RESULTS_PATH.write_text(json.dumps(results_payload, indent=2), encoding="utf-8")
print(f"Saved updated results to {RESULTS_PATH}")

for fig_name in [
    "fig1_dataset_audit.png",
    "fig2_track1_model_comparison.png",
    "fig3_track2_roc_pr_curves.png",
    "fig4_track2_confusion_matrices.png",
    "fig5_shap_explainability.png",
    "fig6_calibration_and_prevalence.png",
]:
    print(f"\n--- {fig_name} ---")
    display(Image(filename=str(FIGURES_DIR / fig_name), width=900))
""")

md(r"""
## 5. Live Pre-Fetch URL Inference Demo

Finally, we demonstrate real-time zero-fetch scoring with per-URL SHAP risk drivers using the saved calibrated Hybrid Stacking Ensemble (`output/models/modern_phishing_bundle.joblib`).
""")

code(r"""
demo_urls = [
    "https://www.bamu.ac.in/",
    "http://paypal.login.verify-account.xn--p1ai/webscr?cmd=1&id=2",
    "http://192.168.10.22:8080/secure-banking/update//login",
]
for u in demo_urls:
    res = predict_url(u, top_k=4)
    print(f"{res['url']}\n  -> Canonical Host: {res['canonical_host']} | Domain: {res['registered_domain']} | Prob: {res['phishing_probability']:.4f} | {res['risk_tier']}")
    if res["deception_flags"]:
        print(f"     Flags: {', '.join(res['deception_flags'])}")
    for r in res["top_shap_reasons"]:
        print(f"     * {r['feature']}={r['value']:.2f} (SHAP {r['shap_value']:+.3f})")
""")

md(r"""
## References

1. N. Papernot, *Detecting phishing websites using a decision tree*, GitHub repository. https://github.com/npapernot/phishing-detection
2. R. Mohammad and L. McCluskey, *Phishing Websites* [Dataset #327], UCI Machine Learning Repository, 2012. https://doi.org/10.24432/C51W2X
3. R. M. Mohammad, F. Thabtah, and L. McCluskey, *An assessment of features related to phishing websites using an automated technique*, ICITST, 2012.
4. P. Maneriker et al., *URLTran: Improving Phishing URL Detection Using Transformers*, IEEE MILCOM, 2021. https://doi.org/10.48550/arXiv.2106.05256
5. A. Prasad and S. Chandra, *PhiUSIIL: A diverse security profile empowered phishing URL detection framework based on similarity index and incremental learning*, *Computers & Security*, vol. 136, 103545, 2024. https://doi.org/10.1016/j.cose.2023.103545
6. S. M. Lundberg and S.-I. Lee, *A Unified Approach to Interpreting Model Predictions*, NeurIPS, 2017.
""")

nb["cells"] = cells
nbf.write(nb, NOTEBOOK)
print(f"Wrote {NOTEBOOK}")
