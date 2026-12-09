from pathlib import Path
import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    Image, KeepTogether, ListFlowable, ListItem
)


ROOT = Path(__file__).resolve().parent
RESULTS = json.loads((ROOT / "output" / "results.json").read_text(encoding="utf-8"))
OUT = ROOT / "output" / "pdf" / "phishing_detection_report.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)
FIG = ROOT / "output" / "figures"

NAVY = colors.HexColor("#17324D")
BLUE = colors.HexColor("#2F6690")
TEAL = colors.HexColor("#3A8D8C")
PALE = colors.HexColor("#EAF2F8")
LIGHT = colors.HexColor("#F5F7FA")
ORANGE = colors.HexColor("#E76F51")
GREY = colors.HexColor("#5D6D7E")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold",
    fontSize=24, leading=29, textColor=NAVY, alignment=TA_CENTER, spaceAfter=18
))
styles.add(ParagraphStyle(
    name="Subtitle", parent=styles["Normal"], fontSize=12, leading=17,
    textColor=GREY, alignment=TA_CENTER, spaceAfter=10
))
styles.add(ParagraphStyle(
    name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold",
    fontSize=17, leading=21, textColor=NAVY, spaceBefore=8, spaceAfter=10
))
styles.add(ParagraphStyle(
    name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold",
    fontSize=12.5, leading=16, textColor=BLUE, spaceBefore=10, spaceAfter=6
))
styles.add(ParagraphStyle(
    name="Bodyx", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=9.5, leading=14, alignment=TA_JUSTIFY, textColor=colors.HexColor("#263238"),
    spaceAfter=7
))
styles.add(ParagraphStyle(
    name="Smallx", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=8, leading=11, textColor=GREY, spaceAfter=4
))
styles.add(ParagraphStyle(
    name="Callout", parent=styles["BodyText"], fontName="Helvetica-Bold",
    fontSize=10, leading=15, textColor=NAVY, backColor=PALE,
    borderColor=BLUE, borderWidth=0.6, borderPadding=9, spaceBefore=14, spaceAfter=10
))
styles.add(ParagraphStyle(
    name="TableText", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=7.7, leading=10, alignment=TA_LEFT
))
styles.add(ParagraphStyle(
    name="TableHeader", parent=styles["BodyText"], fontName="Helvetica-Bold",
    fontSize=7.7, leading=10, alignment=TA_LEFT, textColor=colors.white
))


def P(text, style="Bodyx"):
    return Paragraph(text, styles[style])


def bullets(items):
    return ListFlowable(
        [ListItem(P(item), leftIndent=12) for item in items],
        bulletType="bullet", start="circle", leftIndent=18, bulletFontSize=6,
        spaceAfter=6
    )


def table(data, widths=None, header=True, font_size=7.5):
    cooked = [
        [
            cell if hasattr(cell, "wrap")
            else P(str(cell), "TableHeader" if (header and r_idx == 0) else "TableText")
            for cell in row
        ]
        for r_idx, row in enumerate(data)
    ]
    t = Table(cooked, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, LIGHT]),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
    ]
    if header:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ])
    t.setStyle(TableStyle(commands))
    return t


def fig(filename, caption, width=16.4*cm, max_height=10.5*cm):
    path = FIG / filename
    iw, ih = ImageReader(str(path)).getSize()
    scale = min(width / iw, max_height / ih)
    image = Image(str(path), width=iw * scale, height=ih * scale, hAlign="CENTER")
    return KeepTogether([image, Spacer(1, 4), P(caption, "Smallx"), Spacer(1, 6)])


def metric_table():
    rows = [["Model", "Accuracy", "Precision", "Recall", "F1", "F2", "MCC", "ROC-AUC"]]
    for model, values in RESULTS["test_results"].items():
        rows.append([model] + [f"{values[key]:.3f}" for key in
                              ["accuracy", "precision", "recall", "f1", "f2", "mcc", "roc_auc"]])
    return table(rows, widths=[3.0*cm] + [1.8*cm]*7)


def footer(canvas, doc):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#D5DCE3"))
    canvas.line(2*cm, 1.45*cm, width-2*cm, 1.45*cm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GREY)
    canvas.drawString(2*cm, 1.0*cm, "Data Science in Cybersecurity - Phishing Detection Reproduction")
    canvas.drawRightString(width-2*cm, 1.0*cm, f"Page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(
    str(OUT), pagesize=A4, rightMargin=2*cm, leftMargin=2*cm,
    topMargin=1.8*cm, bottomMargin=1.8*cm,
    title="Reproducing and Critically Evaluating a Phishing Website Detector",
    author="Galia Faour"
)

story = []

# Cover
story += [Spacer(1, 2.0*cm), P("FINAL PROJECT", "Subtitle"),
          P("Reproducing and Critically Evaluating<br/>a Phishing Website Detector", "ReportTitle"),
          Spacer(1, 0.4*cm),
          P("A reproduction study of Nicolas Papernot's decision-tree tutorial", "Subtitle"),
          Spacer(1, 1.0*cm)]
cover_data = [
    ["Course", "Data Science in Cybersecurity"],
    ["Student", "GALIA FAOUR"],
    ["Student ID", "214673840"],
    ["Selected source", "github.com/npapernot/phishing-detection"],
    ["Dataset", "UCI Phishing Websites (DOI: 10.24432/C51W2X)"],
    ["Date", "July 2026"],
]
story += [table(cover_data, widths=[3.5*cm, 10.5*cm], header=False), Spacer(1, 1.1*cm),
          P("Research question", "H2x"),
          P("Can the tutorial's claim of approximately 90.5% accuracy be reproduced, and does that number provide enough evidence that the detector would be useful in a cybersecurity setting?", "Callout"),
          Spacer(1, 1.4*cm),
          P("Prepared as an individual critical reproduction study. All experiments use a fixed random seed and an executable notebook.", "Subtitle"),
          PageBreak()]

# Executive summary
story += [P("Executive Summary", "H1x")]
story += [P(
    "This project reproduces and critically evaluates Nicolas Papernot's tutorial <i>Detecting phishing websites using a decision tree</i>. The tutorial presents phishing detection as a binary classification problem using 30 hand-crafted URL, webpage, domain, and reputation indicators. It claims that a decision tree achieves approximately 90.5% accuracy and that logistic regression performs worse. The supplied data originates from the UCI Phishing Websites benchmark."
), P(
    f"The central reproducibility finding is an internal version mismatch. The README describes 2,456 websites, 2,000 training examples, and 456 test examples. The current repository CSV actually contains {RESULTS['raw_rows']:,} rows, consistent with UCI's current metadata. Because the script tests every row after index 2,000, it now evaluates {RESULTS['raw_rows']-2000:,} examples. The unchanged Python 2 script also fails under modern Python 3. A modern reimplementation of the current slicing behavior obtains {RESULTS['source_current_behavior']['accuracy']:.1%} accuracy, close to the headline claim. Restricting the file to the 2,456 rows documented by the README instead gives {RESULTS['source_readme_interpretation']['accuracy']:.1%}, demonstrating that the claimed protocol is no longer uniquely reproducible."
), P(
    f"The data audit found {RESULTS['exact_duplicate_rows']:,} exact duplicate rows ({RESULTS['exact_duplicate_rows']/RESULTS['raw_rows']:.1%} of the file) and {RESULTS['conflicting_feature_patterns']} feature patterns associated with both labels. Exact duplicates were removed before the improved experiment, leaving {RESULTS['unique_rows']:,} rows. A stratified 80/20 split, five-fold stratified cross-validation, and three model families were then used. On the held-out deduplicated test set, Random Forest achieved {RESULTS['test_results']['Random Forest']['accuracy']:.1%} accuracy, {RESULTS['test_results']['Random Forest']['recall']:.1%} phishing recall, {RESULTS['test_results']['Random Forest']['f1']:.1%} F1, {RESULTS['test_results']['Random Forest']['mcc']:.3f} MCC, and {RESULTS['test_results']['Random Forest']['roc_auc']:.3f} ROC-AUC. It outperformed the Decision Tree and Logistic Regression on the selected metrics."
), P(
    "The results support the narrow conclusion that the engineered features contain useful predictive signal within this benchmark. They do not support production deployment. The source reports accuracy alone, uses an unjustified row-order split, supplies no random seed, ignores duplicates and label ambiguity, and provides neither raw URLs nor the feature-extraction pipeline. It also lacks timestamps, making temporal validation and drift analysis impossible. The benchmark's near-balanced class distribution does not represent deployment, where legitimate pages dominate and even a modest false-positive rate can overwhelm users or analysts."
), P(
    "Recommendation: retain the tutorial as an educational baseline, not as an operational phishing detector. A deployment-oriented study should collect timestamped raw URLs, group observations by domain or campaign, evaluate on future data, calibrate probabilities, test realistic prevalence, document feature extraction, and choose the alert threshold using explicit false-positive and false-negative costs."
), PageBreak()]

# Source summary
story += [P("1. Summary of the Source", "H1x"), P("Problem and importance", "H2x"), P(
    "Phishing pages imitate trusted services to steal credentials, payment information, or other sensitive data. Automated detection matters because malicious campaigns can be created and moved faster than manual blocklists are updated. In this formulation, each website is classified as phishing (1) or legitimate (-1). A false negative exposes users; a false positive blocks or escalates a legitimate page."
), P("Proposed solution", "H2x"), P(
    "The tutorial trains a scikit-learn DecisionTreeClassifier on the first 2,000 CSV rows and predicts all remaining rows. It describes 30 indicators, including URL length, use of an IP address, subdomains, SSL state, anchors, domain age, web traffic, page rank, iframe use, and statistical reports. A second script trains Logistic Regression and states that it performs worse. The principal reported evidence is a single accuracy value of about 90.5%."
), P("Dataset", "H2x"), P(
    "The repository attributes the data to UCI. UCI describes 11,055 instances, 30 integer predictors, no missing values, and collection mainly from PhishTank, MillerSmiles, and Google search operators [2]. The repository's README instead describes 2,456 websites. The current CSV matches UCI's 11,055-row size, showing that the data changed without corresponding documentation or a versioned experimental protocol."
), fig("class_distribution.png", "Figure 1. Repository class distribution. The benchmark is comparatively balanced and should not be confused with deployment prevalence."), PageBreak()]

# Critical evaluation
story += [P("2. Critical Evaluation", "H1x"), P("Claims and evidential support", "H2x")]
claims = [
    ["Claim", "Finding", "Assessment"],
    ["Decision tree reaches about 90.5% accuracy.",
     f"Current slicing gives {RESULTS['source_current_behavior']['accuracy']:.1%}; the README-sized interpretation gives {RESULTS['source_readme_interpretation']['accuracy']:.1%}.",
     "Partially supported, but the protocol is ambiguous and accuracy alone is insufficient."],
    ["Logistic regression performs worse.",
     f"On the improved deduplicated test, Logistic Regression F1 is {RESULTS['test_results']['Logistic Regression']['f1']:.3f}, versus {RESULTS['test_results']['Decision Tree']['f1']:.3f} for Decision Tree and {RESULTS['test_results']['Random Forest']['f1']:.3f} for Random Forest.",
     "Supported on this benchmark, but the source lacks a controlled comparison."],
    ["The model detects phishing websites successfully.",
     "Benchmark performance is strong, but time, campaign groups, raw URLs, realistic prevalence, and external validation are absent.",
     "Not justified as a production or generalization claim."],
]
story += [table(claims, widths=[4.2*cm, 7.0*cm, 5.0*cm]), P("Methodological weaknesses", "H2x"), bullets([
    "Hard-coded row-order split with no explanation, randomization, stratification, or cross-validation.",
    "Accuracy is the only reported metric; false positives and false negatives are not examined.",
    "No fixed random seed, confidence interval, variance estimate, or hyperparameter-selection protocol.",
    "The code uses Python 2 syntax and fails unchanged in a current Python 3 environment.",
    "The README and included data disagree about the number of rows and test cases.",
    f"{RESULTS['exact_duplicate_rows']:,} exact duplicates and {RESULTS['conflicting_feature_patterns']} contradictory feature patterns are ignored.",
    "The feature extractor, raw URLs, timestamps, and collection protocol needed for end-to-end reproduction are unavailable.",
    "No discussion of concept drift, adversarial adaptation, prevalence shift, probability calibration, or operational costs."
]), P(
    "The source remains useful as a compact educational baseline. It provides public code and data, defines a clear problem, and produces a plausible benchmark result. Its weakness is not simplicity itself; it is that the 90.5% number is presented without the validity checks required to interpret it."
), PageBreak()]

# Feature engineering
story += [P("3. Feature Engineering Analysis", "H1x"), P("What the source does", "H2x"), P(
    "The scripts perform no explicit encoding, normalization, scaling, aggregation, feature creation, or selection. However, substantial engineering occurred before the CSV was published: raw websites were transformed into 30 hand-crafted rules with values -1, 0, or 1. This hidden preprocessing is the core of the system. Without the original URLs and extraction implementation, feature correctness, latency, safety, and train-serving consistency cannot be audited."
), P("Transformations in the reproduction", "H2x"), bullets([
    "Exact full-row duplicates are removed before splitting to reduce direct leakage.",
    "The semantic -1/0/1 codes are retained. One-hot encoding was not required for the chosen benchmark comparison; the codes carry rule-defined ordering, though the exact spacing remains an assumption.",
    "Standardization is applied only inside the Logistic Regression pipeline. It centers and scales predictors so coefficient fitting is numerically stable. Tree models use split order and do not require scaling.",
    "Stratification preserves class prevalence in train and test sets. Every transformation is fitted only on training data.",
    "Mutual-information selection of 15 predictors is tested under cross-validation rather than assumed to help."
]), P("Redundancy and ambiguity", "H2x"), P(
    "No two predictor columns are identical and no predictor is constant. Spearman correlation is used to screen monotonic redundancy among ordinal codes. Highly associated features can duplicate information, destabilize linear coefficients, or divide tree importance. A practical response is to inspect pairs, test ablation or mutual-information selection inside cross-validation, and preserve cybersecurity meaning when choosing among correlated features. More seriously, 64 identical feature vectors have opposite labels. No deterministic model using only these predictors can perfectly separate such cases."
), fig("feature_distributions.png", "Figure 2. Predictor-value distributions. Classical continuous outlier rules are inappropriate because all predictors are bounded encoded categories."), PageBreak(),
P("Correlation methodology", "H2x"), P(
    "Spearman rho is Pearson correlation applied to ranks. It is suitable here as an exploratory measure because relationships may be monotonic rather than linear and the predictors are ordered codes. It is more robust than Pearson to unequal scaling and outliers. Kendall tau offers an intuitive concordance measure and is attractive for small samples, but the many ties and larger computation make Spearman a practical choice. All three remain limited because the code meanings vary by feature, ties are common, and correlation does not establish causality or deployment value."
), fig("spearman_heatmap.png", "Figure 3. Spearman correlation matrix used as a redundancy screen, not as causal evidence."), P("Additional features", "H2x"), P(
    "Useful extensions include lexical URL entropy, suspicious token counts, edit distance to protected brands, domain and certificate age in days, registrar and ASN reputation, redirect-chain depth, DNS volatility, form-action destinations, JavaScript obfuscation indicators, and campaign-level graph features. Timestamp and collection-source fields are especially important for out-of-time evaluation. Features must be obtainable safely at prediction time and resistant to attacker manipulation."
), PageBreak()]

# Reproducibility
story += [P("4. Reproducibility Analysis", "H1x")]
repro_rows = [
    ["Requirement", "Observation", "Status"],
    ["Code executes unchanged", "Python 2 print statements raise a SyntaxError under Python 3.", "No"],
    ["Data available", "CSV is included, but its current 11,055 rows contradict the README's 2,456.", "Partial"],
    ["Dependencies specified", "Only scikit-learn installation is mentioned; versions are unpinned.", "Partial"],
    ["Feature extraction reproducible", "Raw URLs and extraction implementation are absent.", "No"],
    ["Split defined", "Slicing is visible, but documentation and current behavior disagree.", "Partial"],
    ["Randomness controlled", "No random seed is set.", "No"],
    ["Metrics reproducible", "Accuracy formula is standard, but the exact data version is unclear.", "Partial"],
]
story += [table(repro_rows, widths=[3.7*cm, 9.2*cm, 2.2*cm]), Spacer(1, 8), P(
    f"A modernized reproduction of the current code's actual slice yields {RESULTS['source_current_behavior']['accuracy']:.4f} accuracy on {RESULTS['raw_rows']-2000:,} test rows. Applying the README's stated 456-row test interpretation yields {RESULTS['source_readme_interpretation']['accuracy']:.4f}. This large protocol-dependent difference means a future reader cannot identify one authoritative experiment from the repository alone."
), P(
    "The submitted notebook resolves these weaknesses for the benchmark experiment: it records feature names, validates values, uses fixed seeds, removes exact duplicates, keeps preprocessing in pipelines, reports environment requirements, performs stratified cross-validation, preserves a held-out test set, saves all outputs, and documents every methodological decision. It cannot reconstruct raw URL processing or temporal validity because the necessary source data do not exist."
), PageBreak()]

# Experiments
story += [P("5. Experimental Results", "H1x"), P("Experimental design", "H2x"), bullets([
    f"Data audit on {RESULTS['raw_rows']:,} rows and 30 predictors; removal of {RESULTS['exact_duplicate_rows']:,} exact duplicates leaves {RESULTS['unique_rows']:,} rows.",
    "Stratified 80/20 train-test split with random_state=42.",
    "Five-fold shuffled StratifiedKFold on the training partition for model comparison.",
    "Logistic Regression with scaling and balanced class weights; pruned Decision Tree; Random Forest with balanced subsample weights.",
    "Final evaluation on one untouched test partition using Accuracy, Precision, Recall, F1, F2, MCC, ROC-AUC, and confusion matrices."
]), P("Held-out results", "H2x"), metric_table(), Spacer(1, 8), P(
    f"Random Forest is the strongest tested model: F1={RESULTS['test_results']['Random Forest']['f1']:.3f}, MCC={RESULTS['test_results']['Random Forest']['mcc']:.3f}, and ROC-AUC={RESULTS['test_results']['Random Forest']['roc_auc']:.3f}. Its five-fold mean F1 is {RESULTS['cv_results']['Random Forest']['cv_f1_mean']:.3f} with standard deviation {RESULTS['cv_results']['Random Forest']['cv_f1_sd']:.3f}, suggesting the held-out result is not an isolated lucky split. Logistic Regression remains a useful interpretable baseline, while tree models better capture interactions and nonlinearity in the rule-based features."
), fig("confusion_matrices.png", "Figure 4. Confusion matrices on the deduplicated held-out test set. Positive class: phishing."), PageBreak(),
fig("roc_pr_curves.png", "Figure 5. ROC and precision-recall curves. Threshold-free discrimination is strong within the benchmark, but deployment precision will change with prevalence."), P("Feature importance", "H2x"), P(
    "Random Forest importance concentrates on SSLfinal_State and URL_of_Anchor, followed by subdomain, prefix/suffix, web-traffic, link-tag, and server-form-handler indicators. These are plausible security signals, but impurity importance is not causal and may split credit among correlated variables. Valid certificates are now easy for attackers to obtain, illustrating why feature relevance can decay."
), fig("feature_importance.png", "Figure 6. Top Random Forest impurity-based feature importances."), PageBreak()]

# Metrics + error
story += [P("6. Evaluation Metrics and Error Analysis", "H1x"), P("Metric definitions and cybersecurity meaning", "H2x")]
metric_rows = [
    ["Metric", "Definition", "Cybersecurity interpretation"],
    ["Accuracy", "(TP + TN) / N", "Overall correctness; misleading when legitimate traffic dominates."],
    ["Precision", "TP / (TP + FP)", "Fraction of phishing alerts that are genuine; low values create alert fatigue and block legitimate pages."],
    ["Recall", "TP / (TP + FN)", "Fraction of phishing pages detected; false negatives expose users."],
    ["F1", "2PR / (P + R)", "Harmonic balance when precision and recall have similar importance."],
    ["F2", "5PR / (4P + R)", "Recall-weighted balance when missed phishing is considered costlier."],
    ["MCC", "Correlation of observed and predicted binary labels", "Balanced summary using all four confusion cells; robust to unequal class sizes."],
    ["ROC-AUC", "P(score(phish) > score(legitimate))", "Ranking quality across thresholds; can look optimistic at very low prevalence."],
]
story += [table(metric_rows, widths=[2.1*cm, 4.3*cm, 9.4*cm]), P("Threshold policy", "H2x")]
th_rows = [["Threshold", "False positives", "False negatives", "Precision", "Recall", "F2", "MCC"]]
for threshold, vals in RESULTS["threshold_results"].items():
    th_rows.append([threshold, int(vals["false_positives"]), int(vals["false_negatives"]),
                    f"{vals['precision']:.3f}", f"{vals['recall']:.3f}",
                    f"{vals['f2']:.3f}", f"{vals['mcc']:.3f}"])
story += [table(th_rows, widths=[2.2*cm]*7), Spacer(1, 8), P(
    "At threshold 0.30, phishing recall rises but false positives increase. At threshold 0.70, precision rises while many more phishing pages are missed. The default 0.50 is a convention, not a security policy. A browser interstitial, an email quarantine system, and a SOC investigation queue have different costs and should use different thresholds."
), P("Failure patterns", "H2x"), P(
    "The Random Forest makes both error types even after deduplication. False positives can disrupt access and erode trust; false negatives can lead to stolen credentials or malware delivery. Some failures reflect the 64 contradictory feature patterns, where identical inputs receive opposite labels. Other failures likely arise because the compact indicators omit brand impersonation, campaign relationships, rapidly changing infrastructure, and temporal context. Error analysis should therefore guide data collection, not merely hyperparameter tuning."
), PageBreak()]

# Conclusions
story += [P("7. Conclusions and Future Work", "H1x"), P("Key findings", "H2x"), bullets([
    "The 90.5% headline is approximately reproduced only under the current code's behavior; the documented 456-row interpretation produces a different result.",
    "The current repository is not fully reproducible because code, documentation, and data versions disagree and the code is Python 2.",
    f"Exact duplicates account for {RESULTS['exact_duplicate_rows']/RESULTS['raw_rows']:.1%} of rows; contradictory feature patterns reveal irreducible ambiguity.",
    "After exact-deduplication, all tested models retain strong benchmark signal, and Random Forest performs best.",
    "Accuracy alone is inadequate. Recall, precision, F2, MCC, threshold behavior, and error consequences materially change interpretation.",
    "No evidence establishes temporal or real-world deployment validity."
]), P("Strengths", "H2x"), P(
    "The source offers a clear problem, accessible public data, simple code, and a defensible baseline. The reproduction adds systematic EDA, leakage controls, three models, cross-validation, multiple metrics, threshold analysis, feature selection, feature importance, error analysis, and explicit links between mathematics and phishing operations."
), P("Limitations", "H2x"), P(
    "This study inherits the benchmark's age, hand-crafted labels, missing raw URLs, absent timestamps, and unknown campaign grouping. Removing exact duplicate rows does not guarantee that closely related domains or campaigns are separated. Hyperparameter exploration was intentionally limited to avoid test-set overfitting. ROC-AUC and held-out metrics remain conditional on the benchmark distribution."
), P("Future improvements", "H2x"), bullets([
    "Release raw URLs or privacy-preserving identifiers together with deterministic feature-extraction code and versioned data.",
    "Collect timestamps and use an out-of-time split; monitor feature and performance drift.",
    "Group by registered domain, phishing campaign, or collection source to prevent related samples crossing folds.",
    "Evaluate probability calibration and precision-recall performance under realistic base rates.",
    "Define operational costs with users and analysts, then choose thresholds and report workload.",
    "Add lexical, certificate, DNS, hosting, HTML, brand-similarity, and graph features; test robustness against adaptive attackers.",
    "Validate on a separate contemporary dataset before any deployment claim."
]), P("Final recommendation", "H2x"), P(
    "The project is recommended as a teaching example and benchmark baseline. It is not recommended as a production phishing detector in its current form. The author's narrow accuracy claim is plausible, but the broader implication of reliable real-world detection is not supported by the provided evidence."
), PageBreak()]

# Summing up + refs
story += [P("8. Summing It Up", "H1x"), P(
    "This project examined a tutorial that trains a Decision Tree to identify phishing websites from 30 engineered indicators. The supplied UCI-derived dataset and model code make partial reproduction possible, but the current repository contains 11,055 rows while its README describes 2,456, and the Python 2 scripts do not run unchanged today. Reimplementing the current slice produces approximately the advertised accuracy; following the README-sized experiment produces a different result. The author's evidence is therefore too fragile to support a general claim."
), P(
    f"The improved study removed {RESULTS['exact_duplicate_rows']:,} exact duplicate rows, used a stratified held-out test, applied five-fold cross-validation, compared Logistic Regression, Decision Tree, and Random Forest, and reported metrics tied to phishing consequences. Random Forest performed best with {RESULTS['test_results']['Random Forest']['accuracy']:.1%} accuracy, {RESULTS['test_results']['Random Forest']['recall']:.1%} recall, {RESULTS['test_results']['Random Forest']['f1']:.1%} F1, and {RESULTS['test_results']['Random Forest']['mcc']:.3f} MCC. This supports the value of the engineered indicators inside the benchmark."
), P(
    "The most important insight is methodological: benchmark success is not deployment evidence. Duplicate leakage, contradictory labels, missing temporal data, unknown campaign relationships, hidden feature extraction, and unrealistic prevalence all threaten validity. I would reuse the study's basic pipeline on similar binary classification problems only after rebuilding the data protocol, adding group-aware and temporal testing, and defining operational error costs."
), P("References", "H1x"), P(
    "[1] N. Papernot, <i>Detecting phishing websites using a decision tree</i>. GitHub repository: https://github.com/npapernot/phishing-detection (accessed July 5, 2026)."
), P(
    "[2] R. Mohammad and L. McCluskey, <i>Phishing Websites</i> [Dataset], UCI Machine Learning Repository, 2012. https://doi.org/10.24432/C51W2X"
), P(
    "[3] R. M. Mohammad, F. Thabtah, and L. McCluskey, <i>An assessment of features related to phishing websites using an automated technique</i>, International Conference for Internet Technology and Secured Transactions, 2012."
), P(
    "[4] scikit-learn developers, <i>scikit-learn documentation</i>. https://scikit-learn.org/stable/ (accessed July 5, 2026)."
), Spacer(1, 10), P(
    "All numerical results and figures in this report were generated by the accompanying executable notebook."
, "Callout")]

doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(f"Wrote {OUT}")
