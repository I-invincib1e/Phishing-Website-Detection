"""Rebuild the inference-only Track 2B stack, preserving the domain holdout."""
import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from src.config import MODEL_BUNDLE_PATH, RANDOM_STATE
from src.fetch_phiusiil import fetch_phiusiil
from src.url_features import extract_debiased_host_batch, extract_registered_domain


def main():
    df = pd.read_csv(fetch_phiusiil(), usecols=["URL", "label"]).drop_duplicates("URL")
    if set(df.label.unique()) != {0, 1} or df.URL.isna().any():
        raise ValueError("Expected PhiUSIIL URL and binary label columns")
    y = (df.label == 0).astype(int).to_numpy()
    groups = df.URL.map(extract_registered_domain).to_numpy()
    features, hosts = extract_debiased_host_batch(df.URL)
    hosts = np.asarray(hosts)
    split = GroupShuffleSplit(n_splits=1, test_size=.2, random_state=RANDOM_STATE)
    train, test = next(split.split(features, y, groups))
    if set(groups[train]) & set(groups[test]):
        raise RuntimeError("Domain overlap in holdout")
    print(f"Training on {len(train)} URLs, holding out {len(test)}")
    weight = (y[train] == 0).sum() / (y[train] == 1).sum()
    opts = dict(n_estimators=250, learning_rate=.08, random_state=RANDOM_STATE, n_jobs=4)
    models = [
        XGBClassifier(**opts, max_depth=7, subsample=.85, colsample_bytree=.85,
                      scale_pos_weight=float(weight), eval_metric="logloss"),
        LGBMClassifier(**opts, num_leaves=63, class_weight="balanced", verbose=-1),
        Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                     min_df=5, max_features=30000, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, C=2., class_weight="balanced",
                                       random_state=RANDOM_STATE)),
        ]),
    ]

    def fit_predict(fit_rows, score_rows):
        fitted, scores = [], []
        for model, data in zip(models, (features, features, hosts)):
            fitted.append(clone(model).fit(data.take(fit_rows, axis=0), y[fit_rows]))
            scores.append(fitted[-1].predict_proba(data.take(score_rows, axis=0))[:, 1])
        return fitted, np.column_stack(scores)

    oof = np.zeros((len(train), 3))
    folds = StratifiedGroupKFold(n_splits=3).split(train, y[train], groups[train])
    for i, (tr, va) in enumerate(folds, 1):
        print(f"Training fold {i}/3", flush=True)
        oof[va] = fit_predict(train[tr], train[va])[1]
    meta = LogisticRegression(max_iter=1000, random_state=RANDOM_STATE).fit(oof, y[train])
    (xgb, lgb, char), scores = fit_predict(train, test)
    pred = meta.predict(scores)
    print("Hostname model accuracy", accuracy_score(y[test], pred), "F1", f1_score(y[test], pred))
    bundle = dict(xgb_model=xgb, lgb_model=lgb, char_model=char, meta_clf=meta,
                  feature_names=list(features.columns))
    MODEL_BUNDLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL_BUNDLE_PATH, compress=3)


if __name__ == "__main__":
    main()
