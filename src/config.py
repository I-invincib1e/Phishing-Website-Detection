"""Centralized project metadata, paths, and constants."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUTPUT_DIR = ROOT_DIR / "output"
FIGURES_DIR = OUTPUT_DIR / "figures"
PDF_DIR = OUTPUT_DIR / "pdf"
REPORT_DIR = OUTPUT_DIR / "report"
SYNOPSIS_DIR = OUTPUT_DIR / "synopsis"
PRESENTATION_DIR = OUTPUT_DIR / "presentation"
MODELS_DIR = OUTPUT_DIR / "models"

LEGACY_DATA_PATH = DATA_DIR / "dataset.csv"
PHIUSIIL_DATA_PATH = DATA_DIR / "phiusiil_urls.csv"
RESULTS_PATH = OUTPUT_DIR / "results.json"
MODEL_BUNDLE_PATH = MODELS_DIR / "modern_phishing_bundle.joblib"

RANDOM_STATE = 42

# Academic & Institutional Metadata
UNIVERSITY_NAME = "Dr. Babasaheb Ambedkar Marathwada University"
UNIVERSITY_LOCATION = "Chhatrapati Sambhajinagar, Maharashtra, India"
DEPARTMENT_NAME = "University Department of Management Science"
CLASS_NAME = "MCA 2nd Year (3rd Semester)"
ACADEMIC_YEAR = "2026–2027"
SYNOPSIS_DATE = "December 2026"
REPORT_DATE = "December 2026"

PROJECT_TITLE = (
    "Explainable Phishing Website Detection Using Gradient-Boosted Ensembles, "
    "Lexical URL Profiling, and Prevalence-Aware Calibration"
)
PROJECT_SUBTITLE = (
    "From Critical Legacy Benchmark Audit to Modern Raw-URL Detection "
    "with SHAP Interpretability and Deployment Realism"
)

TEAM_MEMBERS = [
    {"sr": 1, "name": "Deepali Goyal", "prn": "2025015201993046", "role": "Data Auditing, Feature Engineering & Track 2 Pipeline"},
    {"sr": 2, "name": "Abhi Kamboj", "prn": "2025015201992693", "role": "Baseline Reproduction, Gradient-Boosted Models & Tuning"},
    {"sr": 3, "name": "Jay Chavan", "prn": "2025015201993093", "role": "SHAP Explainability, Calibration, Prevalence Modeling & CLI"},
]

GUIDES = [
    "Dr. Sathish Bhalshankar",
    "Dr. Yashwant Waykar",
]

REFERENCES_IEEE = [
    "[1] N. Papernot, 'Detecting phishing websites using a decision tree,' GitHub repository. Available: https://github.com/npapernot/phishing-detection.",
    "[2] R. Mohammad and L. McCluskey, 'Phishing Websites,' UCI Machine Learning Repository, 2012. doi: 10.24432/C51W2X.",
    "[3] R. M. Mohammad, F. Thabtah, and L. McCluskey, 'An assessment of features related to phishing websites using an automated technique,' Int. Conf. Internet Technol. Secured Trans. (ICITST), 2012, pp. 492–497.",
    "[4] P. Maneriker, J. W. Stokes, E. G. Lazo, D. Carutasu, F. Tajaddodianfar, and A. Gururajan, 'URLTran: Improving phishing URL detection using transformers,' IEEE Military Communications Conference (MILCOM), 2021, pp. 197–204. doi: 10.48550/arXiv.2106.05256.",
    "[5] A. Prasad and S. Chandra, 'PhiUSIIL: A diverse security profile empowered phishing URL detection framework based on similarity index and incremental learning,' Computers & Security, vol. 136, p. 103545, 2024. doi: 10.1016/j.cose.2023.103545.",
    "[6] A. Prasad and S. Chandra, 'PhiUSIIL Phishing URL (Website),' UCI Machine Learning Repository (Dataset #967), Mar. 2024. Available: https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset.",
    "[7] S. M. Lundberg and S.-I. Lee, 'A unified approach to interpreting model predictions,' Advances in Neural Information Processing Systems (NeurIPS), vol. 30, 2017.",
    "[8] T. Chen and C. Guestrin, 'XGBoost: A scalable tree boosting system,' Proc. 22nd ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining, 2016, pp. 785–794.",
    "[9] G. Ke et al., 'LightGBM: A highly efficient gradient boosting decision tree,' Advances in Neural Information Processing Systems (NeurIPS), vol. 30, 2017.",
    "[10] L. Prokhorenkova, G. Gusev, A. Vorobev, A. V. Dorogush, and A. Gulin, 'CatBoost: unbiased boosting with categorical features,' Advances in Neural Information Processing Systems (NeurIPS), vol. 31, 2018.",
]
