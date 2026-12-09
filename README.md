# Explainable Phishing Website Detection Using Gradient-Boosted Ensembles, Lexical URL Profiling, and Prevalence-Aware Calibration

**University:** Dr. Babasaheb Ambedkar Marathwada University (Chhatrapati Sambhajinagar, Maharashtra, India)  
**Department:** University Department of Management Science  
**Class:** MCA 2nd Year (3rd Semester) | **Academic Year:** 2026–2027  
**Team Members:** Deepali Goyal (PRN: `2025015201993046`), Abhi Kamboj (PRN: `2025015201992693`), Jay Chavan (PRN: `2025015201993093`)  
**Project Guides:** Dr. Sathish Bhalshankar, Dr. Yashwant Waykar  

---

## Overview

This repository upgrades an older 2012/2015 phishing website classification baseline into a dual-track, modern, explainable security research project:

1. **Track 1 — Legacy Benchmark Audit & Modern Upgrade (`UCI #327`, 11,055 rows):** Audits Nicolas Papernot's 2015 tutorial, identifies 5,206 exact duplicate rows (47.1%), 64 conflicting feature vectors, and an internal 2,456-vs-11,055 split mismatch, and benchmarks 8 classifiers (`LogisticRegression`, `DecisionTree`, `RandomForest`, `HistGradientBoosting`, `XGBoost`, `LightGBM`, `CatBoost`, `MLP`) with SHAP explainability and McNemar testing.
2. **Track 2 — Modern Pre-Fetch Raw-URL Pipeline (`PhiUSIIL UCI #967`, 2024, 235,795 URLs):** Resolves the legacy dataset's missing raw URLs using 28 deterministic pre-fetch lexical/entropy/deception features (`src/url_features.py`) fused with character `(3–5)`-gram TF-IDF features in a domain-grouped out-of-fold **Hybrid Stacking Ensemble** (`XGBoost + LightGBM + CatBoost + Char-Ngram LR`), evaluated under zero cross-split registered-domain overlap, SHAP explanations, Expected Calibration Error (`ECE`), and Bayesian prevalence-shift analysis (`50%` → `0.1%`).

---

## Key Experimental Results

### Track 1: Deduplicated Legacy UCI #327 (`n = 5,849` unique rows; `1,170` test)
- **Original Tutorial Reproduction:** `90.51%` accuracy on `[2000:]` (`9,055` rows) vs. `96.27%` on README slice `[2000:2456]` (`456` rows).
- **Best Upgraded Model (`XGBoost`):** Accuracy `0.9581`, F1 `0.9565`, MCC `0.9162`, ROC-AUC `0.9937`, Brier `0.0312` (McNemar vs. pruned Decision Tree: `p = 3.78e-05`).

### Track 2: Domain-Grouped Raw-URL PhiUSIIL UCI #967 (`n = 235,370` unique URLs across `170,313` domains; `49,342` test, `0` domain overlap)

| Model (Pre-Fetch Raw URL Only) | Accuracy | Precision | Recall | F1 | MCC | ROC-AUC | FPR | ECE |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Lexical Logistic Regression | 0.9949 | 0.9993 | 0.9893 | 0.9943 | 0.9897 | 0.9972 | 0.0006 | 0.0023 |
| Lexical Random Forest | 0.9959 | 0.9989 | 0.9920 | 0.9954 | 0.9917 | 0.9985 | 0.0009 | 0.0065 |
| Lexical LightGBM | 0.9960 | 0.9986 | 0.9925 | 0.9956 | 0.9919 | 0.9982 | 0.0011 | 0.0017 |
| Lexical XGBoost | 0.9960 | 0.9987 | 0.9925 | 0.9956 | 0.9920 | 0.9984 | 0.0010 | 0.0004 |
| Lexical CatBoost | 0.9961 | 0.9991 | 0.9922 | 0.9956 | 0.9921 | 0.9986 | 0.0007 | 0.0012 |
| Char-Ngram TF-IDF | 0.9972 | 1.0000 | 0.9937 | 0.9968 | 0.9943 | 0.9990 | 0.0000 | 0.0062 |
| **Hybrid Stacking Ensemble** | **0.9981** | **0.9998** | **0.9960** | **0.9979** | **0.9962** | **0.9990** | **0.0001** | **0.0002** |

### Track 2B: Collection-Artifact Audit (De-Biased Hostname-Only on PhiUSIIL)
Auditing `PhiUSIIL` reveals that **100.0%** (`134,850 / 134,850`) of legitimate URLs are formatted as bare `https://www.<domain>` root links (`path == ""`), versus **0.62%** of phishing URLs. Stripping scheme, `www.`, and path artifacts isolates true hostname signal under zero domain overlap:
- **Debiased Host Hybrid:** Accuracy `0.8771`, F1 `0.8549`, MCC `0.7536`, ROC-AUC `0.9284`.

---

## Academic Submission Deliverables

1. **Project Synopsis:**
   - [output/synopsis/project_synopsis.docx](output/synopsis/project_synopsis.docx)
   - [output/synopsis/project_synopsis.pdf](output/synopsis/project_synopsis.pdf)
2. **Final Research Project (Code, Notebook & Reports):**
   - [phishing_detection_reproduction.ipynb](phishing_detection_reproduction.ipynb)
   - [output/pdf/phishing_detection_report.pdf](output/pdf/phishing_detection_report.pdf)
   - [output/report/final_research_report.docx](output/report/final_research_report.docx)
3. **Final Presentation:**
   - [output/presentation/phishing_detection_presentation.pptx](output/presentation/phishing_detection_presentation.pptx)

---

## Repository Structure

```text
├── data/
│   ├── dataset.csv                      # Legacy UCI #327 dataset (11,055 rows)
│   └── phiusiil_urls.csv                # Downloaded by src/fetch_phiusiil.py (gitignored)
├── src/
│   ├── config.py                        # Institutional metadata, paths & IEEE references
│   ├── url_features.py                  # Deterministic 28-feature pre-fetch URL extractor
│   ├── fetch_phiusiil.py                # UCI #967 PhiUSIIL downloader & validator
│   ├── run_experiments.py               # Track 1 & Track 2 experiments, SHAP & figures
│   └── predict_url.py                   # Live zero-fetch CLI URL predictor + SHAP reasons
├── scripts/
│   ├── generate_arch_diagram.py         # Dual-track architecture diagram builder
│   ├── generate_synopsis.py             # Synopsis builder (DOCX + PDF)
│   ├── generate_report_docx.py          # Final report builder (DOCX)
│   └── generate_presentation.py         # 15-slide presentation builder (PPTX)
├── tests/
│   └── test_url_features.py             # Unit tests for URL feature extraction
├── output/
│   ├── figures/                         # Generated charts & SHAP/calibration figures
│   ├── synopsis/                        # Project Synopsis (DOCX & PDF)
│   ├── pdf/                             # Final Research Report (PDF)
│   ├── report/                          # Final Research Report (DOCX)
│   ├── presentation/                    # Defense Slide Deck (PPTX)
│   └── results.json                     # Machine-readable experimental metrics
├── build_notebook.py                    # Programmatic notebook builder
├── execute_notebook.py                  # Non-interactive notebook runner
├── generate_report.py                   # Final report builder (PDF)
├── render_pdf.py                        # PDF-to-PNG page inspection utility
└── requirements.txt                     # Pinned dependency specification
```

---

## Quick Start & Full Verification

Use Python 3.11+ from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt

# 1. Run unit tests & download PhiUSIIL UCI #967
python -m unittest tests/test_url_features.py -v
python -m src.fetch_phiusiil

# 2. Run Track 1 + Track 2 experiments, SHAP, and generate figures/bundle
python -m scripts.generate_arch_diagram
python -m src.run_experiments

# 3. Rebuild & execute the notebook (or open interactively in Jupyter)
python build_notebook.py
python execute_notebook.py

# 4. Build all three academic deliverables
python -m scripts.generate_synopsis
python generate_report.py
python -m scripts.generate_report_docx
python -m scripts.generate_presentation

# 5. Live pre-fetch URL inference demo
python -m src.predict_url "https://www.bamu.ac.in/"
python -m src.predict_url "http://paypal.login.verify-account.xn--p1ai/webscr?cmd=1&id=2"
```

---

## Reproducibility & Scope Note

All experiments fix `RANDOM_STATE = 42`. Because the 2012 legacy UCI dataset lacks raw URLs, extraction code, and timestamps, Track 1 reproduces and diagnoses the legacy benchmark while Track 2 provides a reproducible, zero-fetch raw-URL pipeline on the 2024 PhiUSIIL corpus (`UCI #967`). Pre-fetch URL features operate without loading remote HTML or JavaScript; production deployments should complement pre-fetch lexical classifiers with passive DNS/WHOIS telemetry and continuous temporal drift monitoring.
