"""Dual-track experimental pipeline for legacy benchmark audit and modern raw-URL phishing detection."""

from __future__ import annotations

import json
import math
import time
import warnings
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from scipy.stats import chi2
from sklearn.base import clone
from sklearn.calibration import calibration_curve
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    PrecisionRecallDisplay,
    RocCurveDisplay,
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    fbeta_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import (
    GroupShuffleSplit,
    StratifiedGroupKFold,
    StratifiedKFold,
    cross_validate,
    train_test_split,
)
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from src.config import (
    FIGURES_DIR,
    LEGACY_DATA_PATH,
    MODEL_BUNDLE_PATH,
    MODELS_DIR,
    OUTPUT_DIR,
    PHIUSIIL_DATA_PATH,
    RANDOM_STATE,
    RESULTS_PATH,
)
from src.fetch_phiusiil import fetch_phiusiil
from src.url_features import (
    DEBIASED_HOST_FEATURE_NAMES,
    URL_FEATURE_NAMES,
    extract_debiased_host_batch,
    extract_registered_domain,
    extract_url_features_batch,
)

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)
sns.set_theme(style="whitegrid", context="notebook")

LEGACY_FEATURES = [
    "having_IP_Address", "URL_Length", "Shortening_Service", "having_At_Symbol",
    "double_slash_redirecting", "Prefix_Suffix", "having_Sub_Domain", "SSLfinal_State",
    "Domain_registration_length", "Favicon", "port", "HTTPS_token", "Request_URL",
    "URL_of_Anchor", "Links_in_tags", "SFH", "Submitting_to_email", "Abnormal_URL",
    "Redirect", "on_mouseover", "RightClick", "popUpWindow", "Iframe", "age_of_domain",
    "DNSRecord", "web_traffic", "Page_Rank", "Google_Index",
    "Links_pointing_to_page", "Statistical_report",
]


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray | None = None) -> dict[str, float]:
    """Compute binary classification metrics with phishing (1) as positive class."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    fpr = float(fp / max(fp + tn, 1))
    out = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "f2": float(fbeta_score(y_true, y_pred, beta=2, zero_division=0)),
        "mcc": float(matthews_corrcoef(y_true, y_pred)),
        "fpr": fpr,
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }
    if y_prob is not None:
        out["roc_auc"] = float(roc_auc_score(y_true, y_prob))
        out["pr_auc"] = float(average_precision_score(y_true, y_prob))
        out["brier"] = float(brier_score_loss(y_true, y_prob))
    return out


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error across equal-width probability bins."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for idx in range(n_bins):
        lo, hi = bins[idx], bins[idx + 1]
        if idx == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        if np.any(mask):
            acc_bin = y_true[mask].mean()
            conf_bin = y_prob[mask].mean()
            ece += (mask.sum() / n) * abs(acc_bin - conf_bin)
    return float(ece)


def mcnemar_test(y_true: np.ndarray, pred_a: np.ndarray, pred_b: np.ndarray) -> dict[str, float]:
    """Compute continuity-corrected McNemar chi-squared test between two classifiers."""
    correct_a = pred_a == y_true
    correct_b = pred_b == y_true
    n01 = int(np.sum((~correct_a) & correct_b))
    n10 = int(np.sum(correct_a & (~correct_b)))
    denom = n01 + n10
    if denom == 0:
        return {"n01": n01, "n10": n10, "statistic": 0.0, "p_value": 1.0}
    stat = ((abs(n01 - n10) - 1) ** 2) / denom
    pval = float(chi2.sf(stat, df=1))
    return {"n01": n01, "n10": n10, "statistic": float(stat), "p_value": pval}


def prevalence_adjusted_precision(tpr: float, fpr: float, prevalence: float) -> float:
    """Apply Bayes theorem to project alert precision under deployment prevalence."""
    tp_rate = tpr * prevalence
    fp_rate = fpr * (1.0 - prevalence)
    denom = tp_rate + fp_rate
    return float(tp_rate / denom) if denom > 0 else 0.0


def run_track1_legacy() -> dict:
    """Audit UCI #327 (11,055 rows) and benchmark legacy + modern GBDT/MLP models."""
    print("\n=== Running Track 1: Legacy UCI #327 Benchmark Audit & Upgrade ===")
    raw = pd.read_csv(LEGACY_DATA_PATH, header=None, names=LEGACY_FEATURES + ["Result"])
    y_raw_bin = (raw["Result"] == 1).astype(int)
    exact_dups = int(raw.duplicated().sum())
    conflicts = int((raw.groupby(LEGACY_FEATURES, dropna=False)["Result"].nunique() > 1).sum())

    # Source tutorial reproduction (current slice vs README slice)
    X_raw = raw[LEGACY_FEATURES]
    dt_all = DecisionTreeClassifier(random_state=RANDOM_STATE).fit(X_raw.iloc[:2000], y_raw_bin.iloc[:2000])
    src_current = compute_metrics(y_raw_bin.iloc[2000:].to_numpy(), dt_all.predict(X_raw.iloc[2000:]))
    dt_2456 = DecisionTreeClassifier(random_state=RANDOM_STATE).fit(X_raw.iloc[:2000], y_raw_bin.iloc[:2000])
    src_readme = compute_metrics(y_raw_bin.iloc[2000:2456].to_numpy(), dt_2456.predict(X_raw.iloc[2000:2456]))

    clean = raw.drop_duplicates().reset_index(drop=True)
    X = clean[LEGACY_FEATURES]
    y = (clean["Result"] == 1).astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE
    )

    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    scale_pos = neg_count / max(pos_count, 1)

    models = {
        "Logistic Regression": Pipeline([
            ("scale", StandardScaler()),
            ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE)),
        ]),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=8, min_samples_leaf=5, class_weight="balanced", random_state=RANDOM_STATE
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=250, learning_rate=0.06, max_leaf_nodes=31, random_state=RANDOM_STATE
        ),
        "XGBoost": XGBClassifier(
            n_estimators=300, max_depth=6, learning_rate=0.06, subsample=0.9,
            colsample_bytree=0.9, scale_pos_weight=scale_pos, eval_metric="logloss",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
        "LightGBM": LGBMClassifier(
            n_estimators=300, num_leaves=31, learning_rate=0.06, class_weight="balanced",
            n_jobs=-1, random_state=RANDOM_STATE, verbose=-1,
        ),
        "CatBoost": CatBoostClassifier(
            iterations=350, depth=6, learning_rate=0.06, auto_class_weights="Balanced",
            random_seed=RANDOM_STATE, verbose=0, thread_count=-1, allow_writing_files=False,
        ),
        "MLP Neural Net": Pipeline([
            ("scale", StandardScaler()),
            ("clf", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=500, early_stopping=True, random_state=RANDOM_STATE)),
        ]),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    cv_summary = {}
    test_summary = {}
    predictions = {}
    fitted_models = {}

    for name, model in models.items():
        scores = cross_validate(
            model, X_train, y_train, cv=cv,
            scoring={"f1": "f1", "roc_auc": "roc_auc", "accuracy": "accuracy"},
            n_jobs=1,
        )
        cv_summary[name] = {
            "cv_accuracy_mean": float(scores["test_accuracy"].mean()),
            "cv_accuracy_sd": float(scores["test_accuracy"].std()),
            "cv_f1_mean": float(scores["test_f1"].mean()),
            "cv_f1_sd": float(scores["test_f1"].std()),
            "cv_roc_auc_mean": float(scores["test_roc_auc"].mean()),
            "cv_roc_auc_sd": float(scores["test_roc_auc"].std()),
        }
        fitted = clone(model).fit(X_train, y_train)
        pred = fitted.predict(X_test)
        prob = fitted.predict_proba(X_test)[:, 1]
        predictions[name] = (pred, prob)
        fitted_models[name] = fitted
        test_summary[name] = compute_metrics(y_test.to_numpy(), pred, prob)
        print(f"  [Track 1] {name:<22} Acc={test_summary[name]['accuracy']:.4f} "
              f"F1={test_summary[name]['f1']:.4f} MCC={test_summary[name]['mcc']:.4f} "
              f"AUC={test_summary[name]['roc_auc']:.4f}")

    # SHAP on Track 1 XGBoost
    xgb_t1 = fitted_models["XGBoost"]
    explainer_t1 = shap.TreeExplainer(xgb_t1)
    shap_vals_t1 = explainer_t1.shap_values(X_test)
    if isinstance(shap_vals_t1, list):
        shap_vals_t1 = shap_vals_t1[1]
    mean_abs_shap_t1 = np.abs(shap_vals_t1).mean(axis=0)
    shap_top_t1 = {
        feat: float(val)
        for feat, val in sorted(zip(LEGACY_FEATURES, mean_abs_shap_t1), key=lambda kv: kv[1], reverse=True)[:12]
    }

    mcnemar_dt_vs_xgb = mcnemar_test(
        y_test.to_numpy(), predictions["Decision Tree"][0], predictions["XGBoost"][0]
    )

    return {
        "audit": {
            "raw_rows": int(len(raw)),
            "raw_predictors": len(LEGACY_FEATURES),
            "exact_duplicate_rows": exact_dups,
            "unique_rows": int(len(clean)),
            "conflicting_feature_patterns": conflicts,
            "class_counts_raw": {"phishing_1": int((y_raw_bin == 1).sum()), "legitimate_0": int((y_raw_bin == 0).sum())},
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
        },
        "source_current_behavior": src_current,
        "source_readme_interpretation": src_readme,
        "cv_results": cv_summary,
        "test_results": test_summary,
        "mcnemar_dt_vs_xgb": mcnemar_dt_vs_xgb,
        "shap_top_features": shap_top_t1,
    }


def run_track2_modern() -> tuple[dict, dict]:
    """Run domain-grouped raw-URL experiments on 2024 PhiUSIIL UCI #967."""
    print("\n=== Running Track 2: Modern PhiUSIIL Raw-URL Pipeline (UCI #967) ===")
    fetch_phiusiil(PHIUSIIL_DATA_PATH)
    df = pd.read_csv(PHIUSIIL_DATA_PATH, usecols=["URL", "Domain", "label"])
    raw_rows = int(len(df))
    exact_url_dups = int(df["URL"].duplicated().sum())

    # Normalize label: PhiUSIIL label==0 is Phishing (1), label==1 is Legitimate (0)
    df = df.drop_duplicates(subset=["URL"]).reset_index(drop=True)
    df["target"] = (df["label"] == 0).astype(int)
    df["reg_domain"] = df["URL"].map(extract_registered_domain)

    print(f"  Deduplicated URLs: {len(df):,} (removed {exact_url_dups} exact URL duplicates); "
          f"unique registered domains: {df['reg_domain'].nunique():,}")

    t0 = time.perf_counter()
    X_lex = extract_url_features_batch(df["URL"])
    X_deb, hosts_canon = extract_debiased_host_batch(df["URL"])
    hosts_arr = np.array(hosts_canon)
    print(f"  Extracted {X_lex.shape[1]} raw-URL + {X_deb.shape[1]} de-biased host features in {time.perf_counter() - t0:.2f}s")

    # Quantify PhiUSIIL collection artifact: https://www.<domain> with empty path
    is_https_www_root = (
        df["URL"].str.startswith("https://www.") & (df["URL"].str.count("/") == 2)
    ).to_numpy()
    y = df["target"].to_numpy()
    legit_artifact_pct = float(is_https_www_root[y == 0].mean())
    phish_artifact_pct = float(is_https_www_root[y == 1].mean())
    print(f"  PhiUSIIL collection artifact (https://www.<root>): Legit={legit_artifact_pct:.2%}, Phish={phish_artifact_pct:.2%}")
    groups = df["reg_domain"].to_numpy()
    urls = df["URL"].to_numpy()

    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=RANDOM_STATE)
    train_idx, test_idx = next(gss.split(X_lex, y, groups))

    X_train_lex, X_test_lex = X_lex.iloc[train_idx].reset_index(drop=True), X_lex.iloc[test_idx].reset_index(drop=True)
    y_train, y_test = y[train_idx], y[test_idx]
    urls_train, urls_test = urls[train_idx], urls[test_idx]
    groups_train = groups[train_idx]

    overlap_domains = set(groups[train_idx]) & set(groups[test_idx])
    print(f"  Domain-grouped split -> Train: {len(y_train):,}, Test: {len(y_test):,}, "
          f"Cross-split domain overlap: {len(overlap_domains)}")

    scale_pos = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    lexical_models = {
        "Lexical Logistic Reg.": Pipeline([
            ("scale", StandardScaler()),
            ("clf", LogisticRegression(max_iter=1500, class_weight="balanced", random_state=RANDOM_STATE)),
        ]),
        "Lexical Random Forest": RandomForestClassifier(
            n_estimators=200, max_depth=24, min_samples_leaf=2,
            class_weight="balanced_subsample", n_jobs=-1, random_state=RANDOM_STATE,
        ),
        "Lexical XGBoost": XGBClassifier(
            n_estimators=300, max_depth=7, learning_rate=0.08, subsample=0.85,
            colsample_bytree=0.85, scale_pos_weight=scale_pos, eval_metric="logloss",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
        "Lexical LightGBM": LGBMClassifier(
            n_estimators=300, num_leaves=63, learning_rate=0.08, class_weight="balanced",
            n_jobs=-1, random_state=RANDOM_STATE, verbose=-1,
        ),
        "Lexical CatBoost": CatBoostClassifier(
            iterations=400, depth=6, learning_rate=0.08, auto_class_weights="Balanced",
            random_seed=RANDOM_STATE, verbose=0, thread_count=-1, allow_writing_files=False,
        ),
    }

    char_ngram_pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=5, max_features=30000, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, C=2.0, class_weight="balanced", random_state=RANDOM_STATE)),
    ])

    test_results = {}
    probs_test = {}
    preds_test = {}
    fitted_lex = {}

    for name, model in lexical_models.items():
        fitted = clone(model).fit(X_train_lex, y_train)
        prob = fitted.predict_proba(X_test_lex)[:, 1]
        pred = (prob >= 0.50).astype(int)
        fitted_lex[name] = fitted
        probs_test[name] = prob
        preds_test[name] = pred
        test_results[name] = compute_metrics(y_test, pred, prob)
        test_results[name]["ece"] = compute_ece(y_test, prob)
        print(f"  [Track 2] {name:<24} Acc={test_results[name]['accuracy']:.4f} "
              f"F1={test_results[name]['f1']:.4f} MCC={test_results[name]['mcc']:.4f} "
              f"AUC={test_results[name]['roc_auc']:.4f}")

    # Char N-gram TF-IDF URL sequence model
    fitted_char = clone(char_ngram_pipeline).fit(urls_train, y_train)
    prob_char = fitted_char.predict_proba(urls_test)[:, 1]
    pred_char = (prob_char >= 0.50).astype(int)
    probs_test["Char-Ngram TF-IDF"] = prob_char
    preds_test["Char-Ngram TF-IDF"] = pred_char
    test_results["Char-Ngram TF-IDF"] = compute_metrics(y_test, pred_char, prob_char)
    test_results["Char-Ngram TF-IDF"]["ece"] = compute_ece(y_test, prob_char)
    print(f"  [Track 2] {'Char-Ngram TF-IDF':<24} Acc={test_results['Char-Ngram TF-IDF']['accuracy']:.4f} "
          f"F1={test_results['Char-Ngram TF-IDF']['f1']:.4f} MCC={test_results['Char-Ngram TF-IDF']['mcc']:.4f} "
          f"AUC={test_results['Char-Ngram TF-IDF']['roc_auc']:.4f}")

    # 3-fold StratifiedGroupKFold OOF stacking for Hybrid Ensemble (XGB + LGBM + CatBoost + Char-Ngram)
    print("  Building domain-grouped 3-fold OOF Hybrid Stacking Ensemble...")
    sgkf = StratifiedGroupKFold(n_splits=3)
    oof_xgb = np.zeros(len(y_train))
    oof_lgb = np.zeros(len(y_train))
    oof_cat = np.zeros(len(y_train))
    oof_chr = np.zeros(len(y_train))

    for fold_idx, (tr, va) in enumerate(sgkf.split(X_train_lex, y_train, groups_train), 1):
        m_xgb = clone(lexical_models["Lexical XGBoost"]).fit(X_train_lex.iloc[tr], y_train[tr])
        m_lgb = clone(lexical_models["Lexical LightGBM"]).fit(X_train_lex.iloc[tr], y_train[tr])
        m_cat = clone(lexical_models["Lexical CatBoost"]).fit(X_train_lex.iloc[tr], y_train[tr])
        m_chr = clone(char_ngram_pipeline).fit(urls_train[tr], y_train[tr])

        oof_xgb[va] = m_xgb.predict_proba(X_train_lex.iloc[va])[:, 1]
        oof_lgb[va] = m_lgb.predict_proba(X_train_lex.iloc[va])[:, 1]
        oof_cat[va] = m_cat.predict_proba(X_train_lex.iloc[va])[:, 1]
        oof_chr[va] = m_chr.predict_proba(urls_train[va])[:, 1]
        print(f"    Fold {fold_idx}/3 complete")

    oof_stack = np.column_stack([oof_xgb, oof_lgb, oof_cat, oof_chr])
    meta_clf = LogisticRegression(max_iter=1000, random_state=RANDOM_STATE).fit(oof_stack, y_train)

    test_stack = np.column_stack([
        probs_test["Lexical XGBoost"],
        probs_test["Lexical LightGBM"],
        probs_test["Lexical CatBoost"],
        probs_test["Char-Ngram TF-IDF"],
    ])
    prob_hybrid = meta_clf.predict_proba(test_stack)[:, 1]
    pred_hybrid = (prob_hybrid >= 0.50).astype(int)
    probs_test["Hybrid Stacking Ensemble"] = prob_hybrid
    preds_test["Hybrid Stacking Ensemble"] = pred_hybrid
    test_results["Hybrid Stacking Ensemble"] = compute_metrics(y_test, pred_hybrid, prob_hybrid)
    test_results["Hybrid Stacking Ensemble"]["ece"] = compute_ece(y_test, prob_hybrid)
    print(f"  [Track 2] {'Hybrid Stacking Ensemble':<24} Acc={test_results['Hybrid Stacking Ensemble']['accuracy']:.4f} "
          f"F1={test_results['Hybrid Stacking Ensemble']['f1']:.4f} MCC={test_results['Hybrid Stacking Ensemble']['mcc']:.4f} "
          f"AUC={test_results['Hybrid Stacking Ensemble']['roc_auc']:.4f} "
          f"ECE={test_results['Hybrid Stacking Ensemble']['ece']:.4f}")

    # Low-FPR operating points & Bayesian prevalence-shift evaluation on Hybrid Ensemble
    fpr_curve, tpr_curve, thr_curve = roc_curve(y_test, prob_hybrid)
    operating_points = {}
    for label_op, target_fpr in [("default_0.50", None), ("fpr_1pct", 0.01), ("fpr_0.1pct", 0.001)]:
        if target_fpr is None:
            thr = 0.50
        else:
            valid = np.where(fpr_curve <= target_fpr)[0]
            best_i = valid[-1] if len(valid) else 0
            thr = float(thr_curve[best_i])
        op_pred = (prob_hybrid >= thr).astype(int)
        op_metrics = compute_metrics(y_test, op_pred, prob_hybrid)
        operating_points[label_op] = {
            "threshold": float(thr),
            "tpr": op_metrics["recall"],
            "fpr": op_metrics["fpr"],
            "precision_50pct": prevalence_adjusted_precision(op_metrics["recall"], op_metrics["fpr"], 0.50),
            "precision_10pct": prevalence_adjusted_precision(op_metrics["recall"], op_metrics["fpr"], 0.10),
            "precision_1pct": prevalence_adjusted_precision(op_metrics["recall"], op_metrics["fpr"], 0.01),
            "precision_0.1pct": prevalence_adjusted_precision(op_metrics["recall"], op_metrics["fpr"], 0.001),
            "alerts_per_10k_at_0.1pct": float(10000 * (op_metrics["recall"] * 0.001 + op_metrics["fpr"] * 0.999)),
        }

    # SHAP on Track 2 XGBoost (stratified 3,000-row sample of held-out test for speed + fidelity)
    _, X_shap, _, y_shap = train_test_split(
        X_test_lex, y_test, test_size=min(3000, len(y_test)), stratify=y_test, random_state=RANDOM_STATE
    )
    explainer_t2 = shap.TreeExplainer(fitted_lex["Lexical XGBoost"])
    shap_vals_t2 = explainer_t2.shap_values(X_shap)
    if isinstance(shap_vals_t2, list):
        shap_vals_t2 = shap_vals_t2[1]
    mean_abs_t2 = np.abs(shap_vals_t2).mean(axis=0)
    shap_top_t2 = {
        feat: float(val)
        for feat, val in sorted(zip(URL_FEATURE_NAMES, mean_abs_t2), key=lambda kv: kv[1], reverse=True)[:12]
    }

    # Local SHAP explanation for a realistic synthetic phishing URL
    sample_phish_url = "http://paypal.login.verify-account.xn--p1ai/webscr?cmd=1&id=2"
    sample_phish_df = extract_url_features_batch([sample_phish_url])
    sample_shap = explainer_t2.shap_values(sample_phish_df)
    if isinstance(sample_shap, list):
        sample_shap = sample_shap[1]
    sample_shap_vec = sample_shap[0]
    sample_local_top = [
        {"feature": f, "value": float(sample_phish_df.iloc[0][f]), "shap_value": float(s)}
        for f, s in sorted(zip(URL_FEATURE_NAMES, sample_shap_vec), key=lambda kv: abs(kv[1]), reverse=True)[:8]
    ]

    mcnemar_lr_vs_hybrid = mcnemar_test(y_test, preds_test["Lexical Logistic Reg."], pred_hybrid)

    # Track 2B: De-Biased Hostname-Only Evaluation (scheme, www., and path stripped)
    print("\n  Running Track 2B: De-Biased Hostname-Only Audit (Artifact-Controlled)...")
    X_deb_tr, X_deb_te = X_deb.iloc[train_idx].reset_index(drop=True), X_deb.iloc[test_idx].reset_index(drop=True)
    hosts_tr, hosts_te = hosts_arr[train_idx], hosts_arr[test_idx]

    deb_models = {
        "Debiased Host XGBoost": XGBClassifier(
            n_estimators=250, max_depth=7, learning_rate=0.08, subsample=0.85,
            colsample_bytree=0.85, scale_pos_weight=scale_pos, eval_metric="logloss",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
        "Debiased Host LightGBM": LGBMClassifier(
            n_estimators=250, num_leaves=63, learning_rate=0.08, class_weight="balanced",
            n_jobs=-1, random_state=RANDOM_STATE, verbose=-1,
        ),
    }
    deb_char_pipe = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=5, max_features=30000, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, C=2.0, class_weight="balanced", random_state=RANDOM_STATE)),
    ])
    deb_results = {}
    deb_probs = {}
    deb_fitted = {}
    for dname, dmod in deb_models.items():
        dfit = clone(dmod).fit(X_deb_tr, y_train)
        dprob = dfit.predict_proba(X_deb_te)[:, 1]
        dpred = (dprob >= 0.50).astype(int)
        deb_fitted[dname] = dfit
        deb_probs[dname] = dprob
        deb_results[dname] = compute_metrics(y_test, dpred, dprob)
        deb_results[dname]["ece"] = compute_ece(y_test, dprob)
        print(f"  [Track 2B] {dname:<24} Acc={deb_results[dname]['accuracy']:.4f} "
              f"F1={deb_results[dname]['f1']:.4f} MCC={deb_results[dname]['mcc']:.4f} "
              f"AUC={deb_results[dname]['roc_auc']:.4f}")

    deb_char_fit = clone(deb_char_pipe).fit(hosts_tr, y_train)
    deb_char_prob = deb_char_fit.predict_proba(hosts_te)[:, 1]
    deb_char_pred = (deb_char_prob >= 0.50).astype(int)
    deb_probs["Debiased Host Char-Ngram"] = deb_char_prob
    deb_results["Debiased Host Char-Ngram"] = compute_metrics(y_test, deb_char_pred, deb_char_prob)
    deb_results["Debiased Host Char-Ngram"]["ece"] = compute_ece(y_test, deb_char_prob)
    print(f"  [Track 2B] {'Debiased Host Char-Ngram':<24} Acc={deb_results['Debiased Host Char-Ngram']['accuracy']:.4f} "
          f"F1={deb_results['Debiased Host Char-Ngram']['f1']:.4f} MCC={deb_results['Debiased Host Char-Ngram']['mcc']:.4f} "
          f"AUC={deb_results['Debiased Host Char-Ngram']['roc_auc']:.4f}")

    oof_dx = np.zeros(len(y_train))
    oof_dl = np.zeros(len(y_train))
    oof_dc = np.zeros(len(y_train))
    for tr, va in sgkf.split(X_deb_tr, y_train, groups_train):
        mx = clone(deb_models["Debiased Host XGBoost"]).fit(X_deb_tr.iloc[tr], y_train[tr])
        ml = clone(deb_models["Debiased Host LightGBM"]).fit(X_deb_tr.iloc[tr], y_train[tr])
        mc = clone(deb_char_pipe).fit(hosts_tr[tr], y_train[tr])
        oof_dx[va] = mx.predict_proba(X_deb_tr.iloc[va])[:, 1]
        oof_dl[va] = ml.predict_proba(X_deb_tr.iloc[va])[:, 1]
        oof_dc[va] = mc.predict_proba(hosts_tr[va])[:, 1]

    deb_meta = LogisticRegression(max_iter=1000, random_state=RANDOM_STATE).fit(
        np.column_stack([oof_dx, oof_dl, oof_dc]), y_train
    )
    deb_hyb_prob = deb_meta.predict_proba(np.column_stack([
        deb_probs["Debiased Host XGBoost"],
        deb_probs["Debiased Host LightGBM"],
        deb_probs["Debiased Host Char-Ngram"],
    ]))[:, 1]
    deb_hyb_pred = (deb_hyb_prob >= 0.50).astype(int)
    deb_results["Debiased Host Hybrid"] = compute_metrics(y_test, deb_hyb_pred, deb_hyb_prob)
    deb_results["Debiased Host Hybrid"]["ece"] = compute_ece(y_test, deb_hyb_prob)
    print(f"  [Track 2B] {'Debiased Host Hybrid':<24} Acc={deb_results['Debiased Host Hybrid']['accuracy']:.4f} "
          f"F1={deb_results['Debiased Host Hybrid']['f1']:.4f} MCC={deb_results['Debiased Host Hybrid']['mcc']:.4f} "
          f"AUC={deb_results['Debiased Host Hybrid']['roc_auc']:.4f}")

    _, X_deb_shap, _, _ = train_test_split(
        X_deb_te, y_test, test_size=min(3000, len(y_test)), stratify=y_test, random_state=RANDOM_STATE
    )
    explainer_deb = shap.TreeExplainer(deb_fitted["Debiased Host XGBoost"])
    shap_deb_vals = explainer_deb.shap_values(X_deb_shap)
    if isinstance(shap_deb_vals, list):
        shap_deb_vals = shap_deb_vals[1]
    shap_top_deb = {
        feat: float(val)
        for feat, val in sorted(zip(DEBIASED_HOST_FEATURE_NAMES, np.abs(shap_deb_vals).mean(axis=0)), key=lambda kv: kv[1], reverse=True)[:12]
    }

    # Save inference bundle for src/predict_url.py (using artifact-free Debiased Hybrid + SHAP)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    bundle = {
        "xgb_model": deb_fitted["Debiased Host XGBoost"],
        "lgb_model": deb_fitted["Debiased Host LightGBM"],
        "char_model": deb_char_fit,
        "meta_clf": deb_meta,
        "feature_names": DEBIASED_HOST_FEATURE_NAMES,
        "raw_hybrid_reference": {
            "xgb_model": fitted_lex["Lexical XGBoost"],
            "char_model": fitted_char,
        },
    }
    joblib.dump(bundle, MODEL_BUNDLE_PATH, compress=3)
    print(f"  Saved artifact-controlled inference bundle to {MODEL_BUNDLE_PATH}")

    track2_data = {
        "audit": {
            "raw_rows": raw_rows,
            "exact_url_duplicates": exact_url_dups,
            "unique_urls": int(len(df)),
            "unique_registered_domains": int(df["reg_domain"].nunique()),
            "phishing_urls": int((y == 1).sum()),
            "legitimate_urls": int((y == 0).sum()),
            "train_rows": int(len(y_train)),
            "test_rows": int(len(y_test)),
            "cross_split_domain_overlap": len(overlap_domains),
            "lexical_feature_count": len(URL_FEATURE_NAMES),
            "debiased_host_feature_count": len(DEBIASED_HOST_FEATURE_NAMES),
            "legitimate_https_www_root_pct": legit_artifact_pct,
            "phishing_https_www_root_pct": phish_artifact_pct,
            "top_abused_domains": df[df["target"] == 1]["reg_domain"].value_counts().head(6).to_dict(),
        },
        "test_results": test_results,
        "debiased_test_results": deb_results,
        "operating_points": operating_points,
        "mcnemar_lr_vs_hybrid": mcnemar_lr_vs_hybrid,
        "shap_top_features": shap_top_t2,
        "shap_top_debiased_features": shap_top_deb,
        "sample_local_explanation": {
            "url": sample_phish_url,
            "contributions": sample_local_top,
        },
    }
    artifacts = {
        "y_test": y_test,
        "probs_test": probs_test,
        "preds_test": preds_test,
        "shap_top_t2": shap_top_t2,
        "shap_top_deb": shap_top_deb,
        "sample_local_top": sample_local_top,
        "sample_url": sample_phish_url,
    }
    return track2_data, artifacts


def generate_figures(track1: dict, track2: dict, t2_artifacts: dict) -> None:
    """Create all 6 publication-quality figures under output/figures/."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    y_test = t2_artifacts["y_test"]
    probs_test = t2_artifacts["probs_test"]
    preds_test = t2_artifacts["preds_test"]

    # Fig 1: Dataset Audit (Legacy UCI #327 vs Modern PhiUSIIL #967)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    t1_a = track1["audit"]
    t2_a = track2["audit"]

    bars1 = axes[0].bar(
        ["Raw Rows", "Exact Duplicates", "Unique Rows", "Conflict Patterns"],
        [t1_a["raw_rows"], t1_a["exact_duplicate_rows"], t1_a["unique_rows"], t1_a["conflicting_feature_patterns"]],
        color=["#17324D", "#E76F51", "#2A9D8F", "#E9C46A"],
    )
    axes[0].set_title("Track 1 Audit: Legacy UCI #327 (2012)")
    axes[0].set_ylabel("Count")
    axes[0].bar_label(bars1, fmt="%d")
    axes[0].tick_params(axis="x", rotation=15)

    bars2 = axes[1].bar(
        ["Unique URLs", "Legitimate", "Phishing", "Reg. Domains"],
        [t2_a["unique_urls"], t2_a["legitimate_urls"], t2_a["phishing_urls"], t2_a["unique_registered_domains"]],
        color=["#17324D", "#2A9D8F", "#E76F51", "#457B9D"],
    )
    axes[1].set_title("Track 2 Audit: Modern PhiUSIIL UCI #967 (2024)")
    axes[1].set_ylabel("Count")
    axes[1].bar_label(bars2, fmt="%d")
    axes[1].tick_params(axis="x", rotation=15)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "fig1_dataset_audit.png", dpi=180)
    plt.close(fig)

    # Fig 2: Track 1 8-Model Comparison
    t1_df = pd.DataFrame(track1["test_results"]).T[["accuracy", "f1", "mcc", "roc_auc"]]
    t1_df = t1_df.sort_values("f1")
    fig, ax = plt.subplots(figsize=(11, 5.2))
    y_pos = np.arange(len(t1_df))
    h = 0.25
    ax.barh(y_pos - h, t1_df["f1"], height=h, label="F1 Score", color="#2A9D8F")
    ax.barh(y_pos, t1_df["mcc"], height=h, label="MCC", color="#E76F51")
    ax.barh(y_pos + h, t1_df["roc_auc"], height=h, label="ROC-AUC", color="#17324D")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(t1_df.index)
    ax.set_xlim(0.75, 1.01)
    ax.set_xlabel("Score on Held-Out Deduplicated Test Set (n = 1,170)")
    ax.set_title("Track 1 (UCI #327): Legacy Baselines vs. Modern GBDTs & MLP")
    ax.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "fig2_track1_model_comparison.png", dpi=180)
    plt.close(fig)

    # Fig 3: Track 2 ROC and PR Curves
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    curve_models = [
        "Lexical Logistic Reg.",
        "Lexical Random Forest",
        "Lexical XGBoost",
        "Lexical LightGBM",
        "Char-Ngram TF-IDF",
        "Hybrid Stacking Ensemble",
    ]
    for name in curve_models:
        RocCurveDisplay.from_predictions(y_test, probs_test[name], name=name, ax=axes[0])
        PrecisionRecallDisplay.from_predictions(y_test, probs_test[name], name=name, ax=axes[1])
    axes[0].set_title("Track 2 (PhiUSIIL Domain-Grouped): ROC Curves")
    axes[1].set_title("Track 2 (PhiUSIIL Domain-Grouped): Precision-Recall Curves")
    axes[0].legend(fontsize=8, loc="lower right")
    axes[1].legend(fontsize=8, loc="lower left")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "fig3_track2_roc_pr_curves.png", dpi=180)
    plt.close(fig)

    # Fig 4: Track 2 Confusion Matrices (grid disabled cleanly)
    cm_models = [
        "Lexical Logistic Reg.",
        "Lexical XGBoost",
        "Char-Ngram TF-IDF",
        "Hybrid Stacking Ensemble",
    ]
    fig, axes = plt.subplots(1, 4, figsize=(16, 4.0))
    for ax, name in zip(axes, cm_models):
        ConfusionMatrixDisplay.from_predictions(
            y_test, preds_test[name], labels=[0, 1],
            display_labels=["Legitimate", "Phishing"],
            cmap="Blues", colorbar=False, ax=ax,
        )
        ax.grid(False)
        ax.set_title(name, fontsize=10)
    fig.suptitle("Track 2 Domain-Grouped Held-Out Confusion Matrices (PhiUSIIL Raw-URL Only)", y=1.03)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "fig4_track2_confusion_matrices.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Fig 5: SHAP Explainability — Raw URL (exposing collection bias) vs. De-Biased Hostname
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
    s_global = pd.Series(t2_artifacts["shap_top_t2"]).sort_values()
    s_global.plot(kind="barh", color="#E76F51", ax=axes[0])
    axes[0].set_title("Track 2A Raw-URL SHAP (Exposes is_https / Slash Bias)")
    axes[0].set_xlabel("Mean |SHAP value| (log-odds impact)")

    s_deb = pd.Series(t2_artifacts["shap_top_deb"]).sort_values()
    s_deb.plot(kind="barh", color="#2A9D8F", ax=axes[1])
    axes[1].set_title("Track 2B De-Biased Hostname SHAP (True Structural Drivers)")
    axes[1].set_xlabel("Mean |SHAP value| (log-odds impact)")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "fig5_shap_explainability.png", dpi=180)
    plt.close(fig)

    # Fig 6: Calibration Reliability & Prevalence Shift
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.0))
    for name in ["Lexical Logistic Reg.", "Lexical XGBoost", "Char-Ngram TF-IDF", "Hybrid Stacking Ensemble"]:
        frac_pos, mean_pred = calibration_curve(y_test, probs_test[name], n_bins=10)
        ece = track2["test_results"][name]["ece"]
        axes[0].plot(mean_pred, frac_pos, marker="o", linewidth=1.8, label=f"{name} (ECE={ece:.3f})")
    axes[0].plot([0, 1], [0, 1], linestyle="--", color="#555555", label="Perfect calibration")
    axes[0].set_title("Probability Calibration Reliability Curve (Track 2)")
    axes[0].set_xlabel("Mean Predicted Phishing Probability")
    axes[0].set_ylabel("Observed Phishing Fraction")
    axes[0].legend(fontsize=8)

    prevalences = [0.50, 0.25, 0.10, 0.05, 0.01, 0.005, 0.001]
    prev_labels = ["50%", "25%", "10%", "5%", "1%", "0.5%", "0.1%"]
    ops = track2["operating_points"]
    for op_key, label_txt, col in [
        ("default_0.50", "Threshold 0.50", "#E76F51"),
        ("fpr_1pct", "1.0% FPR Policy", "#2F6690"),
        ("fpr_0.1pct", "0.1% FPR Policy", "#2A9D8F"),
    ]:
        tpr_v, fpr_v = ops[op_key]["tpr"], ops[op_key]["fpr"]
        precs = [prevalence_adjusted_precision(tpr_v, fpr_v, p) for p in prevalences]
        axes[1].plot(prev_labels, precs, marker="s", linewidth=2.0, color=col,
                     label=f"{label_txt} (TPR={tpr_v:.1%}, FPR={fpr_v:.2%})")
    axes[1].set_title("Bayesian Prevalence-Shift: Precision Under Real Traffic")
    axes[1].set_xlabel("True Phishing Base Rate in Production Traffic")
    axes[1].set_ylabel("Expected Alert Precision (PPV)")
    axes[1].set_ylim(0, 1.05)
    axes[1].legend(fontsize=8, loc="lower left")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "fig6_calibration_and_prevalence.png", dpi=180)
    plt.close(fig)
    print(f"  Generated 6 publication figures in {FIGURES_DIR}")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    track1 = run_track1_legacy()
    track2, t2_artifacts = run_track2_modern()
    generate_figures(track1, track2, t2_artifacts)

    results = {
        "track1_legacy": track1,
        "track2_modern": track2,
    }
    RESULTS_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved complete dual-track results to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
