"""Real-time pre-fetch phishing URL risk predictor using de-biased hostname ensemble + SHAP."""

from __future__ import annotations

import argparse
from functools import lru_cache

import joblib
import numpy as np
import shap

from src.config import MODEL_BUNDLE_PATH
from src.url_features import (
    extract_debiased_host_batch,
    extract_registered_domain,
    extract_url_features,
)


@lru_cache(maxsize=1)
def _load_model():
    bundle = joblib.load(MODEL_BUNDLE_PATH)
    return bundle, shap.TreeExplainer(bundle["xgb_model"])


def predict_url(url: str, top_k: int = 6) -> dict:
    """Score a raw URL using the saved artifact-controlled Hybrid Ensemble and SHAP."""
    if not MODEL_BUNDLE_PATH.exists():
        raise FileNotFoundError(
            f"Model bundle not found at {MODEL_BUNDLE_PATH}. Run `python -m src.run_experiments` first."
        )
    bundle, explainer = _load_model()
    feats_df, canonical_hosts = extract_debiased_host_batch([url])
    canon_host = canonical_hosts[0]
    full_feats = extract_url_features(url)

    p_xgb = float(bundle["xgb_model"].predict_proba(feats_df)[0, 1])
    p_lgb = float(bundle["lgb_model"].predict_proba(feats_df)[0, 1])
    p_chr = float(bundle["char_model"].predict_proba([canon_host])[0, 1])

    stack_x = np.array([[p_xgb, p_lgb, p_chr]])
    p_hybrid = float(bundle["meta_clf"].predict_proba(stack_x)[0, 1])

    # Explicit pre-fetch deception guardrails for path/query indicators not present in hostname-only features
    deception_flags = []
    if full_feats["has_ip_address"] == 1.0:
        deception_flags.append("raw_ip_host")
    if full_feats["has_punycode"] == 1.0:
        deception_flags.append("punycode_idn")
    if full_feats["brand_impersonation_signal"] == 1.0:
        deception_flags.append("brand_impersonation")
    if full_feats["has_at_symbol"] == 1.0:
        deception_flags.append("at_symbol_authority_masking")
    if full_feats["has_double_slash_redirect"] == 1.0:
        deception_flags.append("double_slash_redirect")
    if full_feats["suspicious_token_count"] >= 2.0:
        deception_flags.append(f"suspicious_lure_tokens({int(full_feats['suspicious_token_count'])})")

    shap_vals = explainer.shap_values(feats_df)
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[1]
    shap_row = shap_vals[0]

    contributions = [
        {
            "feature": fname,
            "value": float(feats_df.iloc[0][fname]),
            "shap_value": float(sval),
        }
        for fname, sval in sorted(
            zip(bundle["feature_names"], shap_row),
            key=lambda kv: abs(kv[1]),
            reverse=True,
        )[:top_k]
    ]

    effective_prob = max(p_hybrid, 0.90) if len(deception_flags) >= 2 else p_hybrid

    if effective_prob >= 0.80:
        risk_tier = "HIGH RISK (Phishing)"
    elif effective_prob >= 0.50:
        risk_tier = "SUSPICIOUS (Review / Block)"
    elif effective_prob >= 0.20:
        risk_tier = "LOW-MODERATE CAUTION"
    else:
        risk_tier = "LIKELY LEGITIMATE"

    return {
        "url": url,
        "canonical_host": canon_host,
        "registered_domain": extract_registered_domain(url),
        "phishing_probability": effective_prob,
        "model_probability": p_hybrid,
        "risk_tier": risk_tier,
        "deception_flags": deception_flags,
        "component_scores": {
            "debiased_xgb_host": p_xgb,
            "debiased_lgb_host": p_lgb,
            "debiased_char_ngram": p_chr,
        },
        "top_shap_reasons": contributions,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Score a raw URL with artifact-controlled explainable phishing detection")
    parser.add_argument("url", help="URL to inspect (without fetching remote content)")
    args = parser.parse_args()

    result = predict_url(args.url)
    print(f"\nURL               : {result['url']}")
    print(f"Canonical Host    : {result['canonical_host']} (Domain: {result['registered_domain']})")
    print(f"Phishing Prob.    : {result['phishing_probability']:.4f} (Model: {result['model_probability']:.4f})")
    print(f"Assessment        : {result['risk_tier']}")
    if result["deception_flags"]:
        print(f"Deception Flags   : {', '.join(result['deception_flags'])}")
    print("Component Probabilities:")
    for k, v in result["component_scores"].items():
        print(f"  - {k:<20}: {v:.4f}")
    print("Top SHAP Hostname Drivers:")
    for item in result["top_shap_reasons"]:
        direction = "+PHISHING" if item["shap_value"] > 0 else "-LEGIT"
        print(f"  - {item['feature']:<28} = {item['value']:<8.3f} | SHAP {item['shap_value']:+.4f} ({direction})")


if __name__ == "__main__":
    main()

