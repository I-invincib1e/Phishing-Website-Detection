"""Generate the comprehensive Final Research Project Report (PDF) from verified results."""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.config import (
    ACADEMIC_YEAR,
    CLASS_NAME,
    DEPARTMENT_NAME,
    FIGURES_DIR,
    GUIDES,
    PDF_DIR,
    PROJECT_SUBTITLE,
    PROJECT_TITLE,
    REFERENCES_IEEE,
    REPORT_DATE,
    RESULTS_PATH,
    TEAM_MEMBERS,
    UNIVERSITY_LOCATION,
    UNIVERSITY_NAME,
)

NAVY = colors.HexColor("#17324D")
BLUE = colors.HexColor("#2F6690")
TEAL = colors.HexColor("#2A9D8F")
PALE = colors.HexColor("#EAF2F8")
LIGHT = colors.HexColor("#F5F7FA")
ORANGE = colors.HexColor("#E76F51")
GREY = colors.HexColor("#5D6D7E")
INK = colors.HexColor("#263238")


def build_pdf_report(out_path: Path = PDF_DIR / "phishing_detection_report.pdf") -> Path:
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    t1 = results["track1_legacy"]
    t2 = results["track2_modern"]
    t1a = t1["audit"]
    t2a = t2["audit"]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("RUniv", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=NAVY, alignment=TA_CENTER, spaceAfter=3))
    styles.add(ParagraphStyle("RDept", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=BLUE, alignment=TA_CENTER, spaceAfter=4))
    styles.add(ParagraphStyle("RTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=19, leading=24, textColor=NAVY, alignment=TA_CENTER, spaceAfter=10))
    styles.add(ParagraphStyle("RSub", parent=styles["Normal"], fontName="Helvetica", fontSize=10.5, leading=14.5, textColor=GREY, alignment=TA_CENTER, spaceAfter=6))
    styles.add(ParagraphStyle("RBanner", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=ORANGE, alignment=TA_CENTER, spaceBefore=6, spaceAfter=6))
    styles.add(ParagraphStyle("H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=15.5, leading=20, textColor=NAVY, spaceBefore=8, spaceAfter=8))
    styles.add(ParagraphStyle("H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=15.5, textColor=BLUE, spaceBefore=9, spaceAfter=5))
    styles.add(ParagraphStyle("Bodyx", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5, leading=14, alignment=TA_JUSTIFY, textColor=INK, spaceAfter=6.5))
    styles.add(ParagraphStyle("Smallx", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.2, leading=11, textColor=GREY, alignment=TA_CENTER, spaceAfter=4))
    styles.add(ParagraphStyle("Callout", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=9.8, leading=14.5, textColor=NAVY, backColor=PALE, borderColor=BLUE, borderWidth=0.6, borderPadding=9, spaceBefore=12, spaceAfter=10))
    styles.add(ParagraphStyle("TableText", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.7, leading=10, alignment=TA_LEFT, textColor=INK))
    styles.add(ParagraphStyle("TableHeader", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=7.7, leading=10, alignment=TA_LEFT, textColor=colors.white))
    styles.add(ParagraphStyle("Refx", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.4, leading=11.5, alignment=TA_LEFT, textColor=INK, spaceAfter=4))

    def P(text: str, style: str = "Bodyx") -> Paragraph:
        return Paragraph(text, styles[style])

    def bullets(items: list[str]) -> ListFlowable:
        return ListFlowable(
            [ListItem(P(item), leftIndent=12) for item in items],
            bulletType="bullet", start="circle", leftIndent=18, bulletFontSize=5.5, spaceAfter=6,
        )

    def make_table(data: list[list], widths=None, header: bool = True):
        cooked = [
            [
                cell if hasattr(cell, "wrap")
                else P(str(cell), "TableHeader" if (header and r_idx == 0) else "TableText")
                for cell in row
            ]
            for r_idx, row in enumerate(data)
        ]
        tbl = Table(cooked, colWidths=widths, repeatRows=1 if header else 0, hAlign="CENTER")
        cmds = [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, LIGHT]),
        ]
        if header:
            cmds.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
        tbl.setStyle(TableStyle(cmds))
        return tbl

    def fig(filename: str, caption: str, width: float = 16.4 * cm, max_height: float = 9.8 * cm):
        path = FIGURES_DIR / filename
        iw, ih = ImageReader(str(path)).getSize()
        scale = min(width / iw, max_height / ih)
        img = Image(str(path), width=iw * scale, height=ih * scale, hAlign="CENTER")
        return KeepTogether([img, Spacer(1, 3), P(caption, "Smallx"), Spacer(1, 5)])

    def footer(canvas, doc):
        canvas.saveState()
        w, _ = A4
        canvas.setStrokeColor(colors.HexColor("#D5DCE3"))
        canvas.line(1.8 * cm, 1.35 * cm, w - 1.8 * cm, 1.35 * cm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREY)
        canvas.drawString(1.8 * cm, 0.95 * cm, f"{DEPARTMENT_NAME} — BAMU | {CLASS_NAME}")
        canvas.drawRightString(w - 1.8 * cm, 0.95 * cm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4, rightMargin=1.8 * cm, leftMargin=1.8 * cm,
        topMargin=1.7 * cm, bottomMargin=1.8 * cm,
        title=PROJECT_TITLE,
        author=", ".join(m["name"] for m in TEAM_MEMBERS),
    )

    story = []

    # 1. Cover Page
    story += [
        Spacer(1, 0.7 * cm),
        P(UNIVERSITY_NAME.upper(), "RUniv"),
        P(UNIVERSITY_LOCATION, "RSub"),
        P(DEPARTMENT_NAME, "RDept"),
        P(f"{CLASS_NAME}  |  Academic Year {ACADEMIC_YEAR}", "RSub"),
        Spacer(1, 0.6 * cm),
        P("FINAL RESEARCH PROJECT REPORT", "RBanner"),
        P(PROJECT_TITLE, "RTitle"),
        P(PROJECT_SUBTITLE, "RSub"),
        Spacer(1, 0.6 * cm),
        P("Submitted in partial fulfillment of the requirements for the degree of<br/><b>Master of Computer Applications (MCA)</b>", "RSub"),
        Spacer(1, 0.5 * cm),
        P("<b>Submitted By</b>", "RSub"),
        make_table(
            [["Sr.", "Student Name", "PRN", "Research Contribution"]]
            + [[str(m["sr"]), m["name"], m["prn"], m["role"]] for m in TEAM_MEMBERS],
            widths=[1.1 * cm, 3.5 * cm, 3.9 * cm, 8.3 * cm],
        ),
        Spacer(1, 0.5 * cm),
        P("<b>Under the Guidance of</b>", "RSub"),
        make_table(
            [["Project Guide", "Department & University"]]
            + [[g, f"{DEPARTMENT_NAME}, {UNIVERSITY_NAME}"] for g in GUIDES],
            widths=[5.6 * cm, 11.2 * cm],
        ),
        Spacer(1, 0.7 * cm),
        P(f"<b>Submission Date:</b> {REPORT_DATE}", "RSub"),
        PageBreak(),
    ]

    # 2. Certificate & Declaration
    story += [
        P("CERTIFICATE", "RTitle"),
        Spacer(1, 0.4 * cm),
        P(
            f"This is to certify that the Research Project Report entitled <b><i>\"{PROJECT_TITLE}\"</i></b> "
            f"is a bonafide work carried out by <b>{TEAM_MEMBERS[0]['name']}</b> (PRN: {TEAM_MEMBERS[0]['prn']}), "
            f"<b>{TEAM_MEMBERS[1]['name']}</b> (PRN: {TEAM_MEMBERS[1]['prn']}), and "
            f"<b>{TEAM_MEMBERS[2]['name']}</b> (PRN: {TEAM_MEMBERS[2]['prn']}), "
            f"students of <b>{CLASS_NAME}</b> at the <b>{DEPARTMENT_NAME}</b>, <b>{UNIVERSITY_NAME}</b>, "
            f"{UNIVERSITY_LOCATION}, during the academic year <b>{ACADEMIC_YEAR}</b>, in partial fulfillment "
            f"of the requirements for the Master of Computer Applications (MCA) program under our supervision and guidance."
        ),
        Spacer(1, 1.4 * cm),
        make_table([
            ["Project Guide", "Project Guide", "Head of Department"],
            [
                f"<br/><br/>___________________________<br/>{GUIDES[0]}<br/>{DEPARTMENT_NAME}",
                f"<br/><br/>___________________________<br/>{GUIDES[1]}<br/>{DEPARTMENT_NAME}",
                f"<br/><br/>___________________________<br/>Head, {DEPARTMENT_NAME}<br/>{UNIVERSITY_NAME}",
            ],
        ], widths=[5.6 * cm, 5.6 * cm, 5.6 * cm]),
        Spacer(1, 1.2 * cm),
        P("DECLARATION", "RTitle"),
        Spacer(1, 0.3 * cm),
        P(
            f"We hereby declare that the project report titled <b><i>\"{PROJECT_TITLE}\"</i></b> submitted to the "
            f"<b>{DEPARTMENT_NAME}, {UNIVERSITY_NAME}</b> is an authentic record of our own experimental work, "
            f"critical reproduction, and modern pipeline implementation carried out under the guidance of "
            f"<b>{GUIDES[0]}</b> and <b>{GUIDES[1]}</b>. All datasets, codebases, and prior research referenced "
            f"have been duly acknowledged."
        ),
        Spacer(1, 0.9 * cm),
        make_table(
            [["Student Name", "PRN", "Signature", "Date"]]
            + [[f"{m['sr']}. {m['name']}", m["prn"], "", REPORT_DATE] for m in TEAM_MEMBERS],
            widths=[4.6 * cm, 4.2 * cm, 4.8 * cm, 3.2 * cm],
        ),
        PageBreak(),
    ]

    # 3. Acknowledgement & Abstract
    story += [
        P("Acknowledgement", "H1x"),
        P(
            f"We express our sincere gratitude to our project guides, <b>{GUIDES[0]}</b> and <b>{GUIDES[1]}</b>, "
            f"for their invaluable mentorship, methodological feedback, and continuous encouragement throughout this research. "
            f"We also thank the Head of Department and faculty members of the <b>{DEPARTMENT_NAME}</b>, <b>{UNIVERSITY_NAME}</b>, "
            f"for providing the academic environment and guidance necessary to complete this work."
        ),
        Spacer(1, 0.5 * cm),
        P("Abstract", "H1x"),
    ]
    hyb = t2["test_results"]["Hybrid Stacking Ensemble"]
    xgb1 = t1["test_results"]["XGBoost"]
    op_1p = t2["operating_points"]["fpr_1pct"]
    op_01p = t2["operating_points"]["fpr_0.1pct"]
    story += [
        P(
            f"Automated phishing detection is frequently benchmarked on aging datasets with hidden duplicate leakage and uncalibrated evaluation. "
            f"This project presents a dual-track empirical study. In <b>Track 1</b>, we audit the widely cited 2012 UCI Phishing Websites dataset (#327, {t1a['raw_rows']:,} rows) "
            f"and Nicolas Papernot's 2015 decision-tree tutorial, revealing {t1a['exact_duplicate_rows']:,} exact duplicate rows ({t1a['exact_duplicate_rows']/t1a['raw_rows']:.1%}), "
            f"{t1a['conflicting_feature_patterns']} contradictory feature vectors, and an internal 2,456-vs-11,055 protocol mismatch. Across eight classifiers evaluated on the "
            f"deduplicated split ({t1a['unique_rows']:,} unique rows), modern gradient boosting (XGBoost F1={xgb1['f1']:.3f}, MCC={xgb1['mcc']:.3f}, ROC-AUC={xgb1['roc_auc']:.3f}) "
            f"outperforms legacy single-tree baselines."
        ),
        P(
            f"In <b>Track 2</b>, we address the legacy dataset's missing raw URLs and outdated threat patterns by building a zero-fetch raw-URL detection pipeline on the "
            f"2024 <b>PhiUSIIL Phishing URL Dataset</b> (UCI #967, {t2a['raw_rows']:,} raw records; {t2a['unique_urls']:,} unique URLs across {t2a['unique_registered_domains']:,} registered domains). "
            f"Using strict registered-domain-grouped splitting (zero cross-split domain overlap), 28 deterministic lexical/entropy/deception features, and character (3–5)-gram TF-IDF modeling, "
            f"our 3-fold out-of-fold <b>Hybrid Stacking Ensemble</b> (XGBoost + LightGBM + CatBoost + Char-Ngram LR) achieves <b>{hyb['accuracy']:.2%} accuracy</b>, "
            f"<b>{hyb['f1']:.4f} F1</b>, <b>{hyb['mcc']:.4f} MCC</b>, <b>{hyb['roc_auc']:.4f} ROC-AUC</b>, and <b>{hyb['ece']:.4f} ECE</b> without fetching page HTML. "
            f"Finally, SHAP explanations illuminate key lexical drivers, while Bayesian prevalence-shift analysis demonstrates why 0.1%–1.0% false-positive operating policies are vital for SOC deployment."
        ),
        P(
            "Keywords: Phishing Detection, Gradient Boosting, XGBoost, LightGBM, CatBoost, PhiUSIIL, SHAP Explainability, Calibration, Prevalence Shift.",
            "Callout",
        ),
        PageBreak(),
    ]

    # Chapter 1: Introduction
    story += [
        P("1. Introduction", "H1x"),
        P("1.1 Problem Context", "H2x"),
        P(
            "Phishing attacks deceive users into revealing credentials, banking OTPs, or enterprise tokens via look-alike websites. "
            "In 2024–2026 threat campaigns, attackers rarely rely on plain HTTP IP addresses alone; instead, they abuse free serverless/cloud platforms "
            "(such as <i>web.app</i>, <i>firebaseapp.com</i>, <i>repl.co</i>, and <i>workers.dev</i>) that automatically issue valid HTTPS certificates. "
            "Because malicious URLs rotate rapidly, pre-fetch machine learning classifiers that inspect raw URL syntax, character distributions, and deception signals "
            "before establishing a browser connection offer critical protection."
        ),
        P("1.2 Research Objectives", "H2x"),
        bullets([
            "Critically audit and reproduce the legacy 2012/2015 UCI #327 phishing benchmark, exposing duplicate leakage, label ambiguity, and split inconsistencies.",
            "Design a deterministic, zero-network 28-feature URL extractor (src/url_features.py) capturing entropy, character continuation, Punycode, shorteners, and brand-impersonation tokens.",
            "Evaluate modern gradient-boosted ensembles (XGBoost, LightGBM, CatBoost), character n-gram TF-IDF models, and a domain-grouped Hybrid Stacking Ensemble on 235,795 modern URLs (PhiUSIIL #967).",
            "Integrate SHAP (TreeExplainer) global and local explanations alongside Expected Calibration Error (ECE) and Bayesian prevalence-shift stress testing.",
            "Deliver a reusable pre-fetch URL prediction CLI (src/predict_url.py) verified for live demonstration.",
        ]),
        PageBreak(),
    ]

    # Chapter 2: Literature Review
    story += [
        P("2. Literature Review & Comparative Gap", "H1x"),
        P(
            "Prior phishing detection research spans rule-based tabular benchmarks, deep subword transformers, and hybrid URL/DOM security profiles. "
            "Table 2.1 contrasts seminal studies with our proposed dual-track explainable framework."
        ),
        make_table([
            ["Study / Year", "Dataset & Representation", "Core Methodology", "Limitations Addressed in This Work"],
            ["Mohammad et al. (2012) [2][3]", "UCI #327 (11,055 rows, 30 rules)", "Discretized (-1/0/1) URL/SSL/HTML heuristics.", "No raw URLs, no timestamps, 47.1% exact duplicates."],
            ["Papernot (2015) [1]", "UCI #327 (2,000 train slice)", "Unseeded Decision Tree vs. Logistic Regression.", "Python 2 code, version mismatch (2,456 vs 11,055), accuracy-only."],
            ["Maneriker et al. (2021) URLTran [4]", "Large enterprise URL corpora", "BERT/RoBERTa transformer evaluated at 0.01% FPR.", "High GPU latency; lacks per-feature lexical SHAP explanations."],
            ["Prasad & Chandra (2024) PhiUSIIL [5][6]", "PhiUSIIL UCI #967 (235,795 URLs)", "URL + live DOM/HTML security similarity features.", "Post-fetch DOM features require downloading target pages; needs pre-fetch domain-grouped eval."],
            ["Present Study (2026)", "UCI #327 + PhiUSIIL #967 (Raw URL)", "Domain-grouped OOF Hybrid Stack (GBDT + Char-Ngram) + SHAP.", "Zero-fetch inference, zero domain overlap, ECE calibration & prevalence shift."],
        ], widths=[3.2 * cm, 3.6 * cm, 4.7 * cm, 5.3 * cm]),
        PageBreak(),
    ]

    # Chapter 3: Data Audit & Leakage Analysis
    story += [
        P("3. Dataset Auditing & Leakage Analysis", "H1x"),
        P("3.1 Track 1 Audit: Legacy UCI #327", "H2x"),
        P(
            f"The legacy CSV contains {t1a['raw_rows']:,} instances and {t1a['raw_predictors']} categorical/ordinal predictors (-1, 0, 1), contradicting the tutorial README's "
            f"description of 2,456 rows. Our modernized reproduction yields {t1['source_current_behavior']['accuracy']:.4f} accuracy under the code's actual slice ([2000:], 9,055 test rows) "
            f"versus {t1['source_readme_interpretation']['accuracy']:.4f} under the README slice ([2000:2456], 456 test rows). More critically, the file contains {t1a['exact_duplicate_rows']:,} "
            f"exact duplicate rows (47.1%) and {t1a['conflicting_feature_patterns']} feature vectors associated with conflicting labels, leaving {t1a['unique_rows']:,} unique rows after deduplication."
        ),
        P("3.2 Track 2 Audit: Modern PhiUSIIL UCI #967 (2024)", "H2x"),
        P(
            f"PhiUSIIL provides {t2a['raw_rows']:,} modern records with raw URLs. Verification of sample URLs confirms that raw label 1 denotes Legitimate and label 0 denotes Phishing; "
            f"our pipeline normalizes the target so <b>1 uniformly represents Phishing</b> across both tracks. Removing {t2a['exact_url_duplicates']} exact duplicate URLs leaves "
            f"<b>{t2a['unique_urls']:,} unique URLs</b> ({t2a['phishing_urls']:,} phishing, {t2a['legitimate_urls']:,} legitimate) spanning <b>{t2a['unique_registered_domains']:,} unique registered domains</b>. "
            f"Inspection of top phishing domains highlights heavy cloud-hosting abuse (such as web.app, firebaseapp.com, repl.co, and weeblysite.com), underscoring why naive row-level splits leak hosting patterns. "
            f"Our GroupShuffleSplit and 3-fold StratifiedGroupKFold enforce <b>{t2a['cross_split_domain_overlap']} cross-split domain overlap</b>."
        ),
        fig("fig1_dataset_audit.png", "Figure 3.1: Comparative audit of Legacy UCI #327 (left) and Modern PhiUSIIL #967 (right).", max_height=8.2 * cm),
        PageBreak(),
    ]

    # Chapter 4: Methodology & Architecture
    story += [
        P("4. Proposed System Architecture & Feature Engineering", "H1x"),
        fig("fig0_system_architecture.png", "Figure 4.1: End-to-end dual-track architecture combining legacy audit, pre-fetch URL profiling, OOF stacking, and SHAP.", max_height=8.4 * cm),
        P("4.1 Pre-Fetch Lexical, Entropy & Deception Features (Track 2)", "H2x"),
        P(
            "Rather than relying on PhiUSIIL's post-fetch HTML DOM columns (which require fetching untrusted pages), src/url_features.py computes 28 deterministic pre-fetch features directly from each URL string:"
        ),
        make_table([
            ["Feature Category", "Extracted Signals (28 Features)", "Cybersecurity Rationale"],
            ["Length & Counts", "url_length, host_length, path_length, query_length, num_dots, num_hyphens, num_underscores, num_slashes, num_digits, host_digits, num_query_params, num_special_chars", "Phishing URLs frequently pad paths/queries or chain subdomains to obscure destination hosts."],
            ["Ratios & Entropy", "digit_ratio, letter_ratio, char_continuation_rate, url_shannon_entropy, host_shannon_entropy", "Randomized DGA domains and encoded tracking tokens elevate Shannon entropy and disrupt character runs."],
            ["Structural & Deception", "subdomain_count, has_ip_address, has_at_symbol, has_double_slash_redirect, is_https, has_punycode, is_shortener, has_suspicious_tld, suspicious_token_count, brand_impersonation_signal, has_nonstandard_port", "Captures IDN homoglyphs (xn--), IP literals, abused cheap TLDs, shorteners, lure tokens, and brand spoofing outside the registered domain."],
        ], widths=[3.2 * cm, 7.6 * cm, 6.0 * cm]),
        PageBreak(),
    ]

    # Chapter 5: Experimental Results
    story += [
        P("5. Experimental Results & Comparative Evaluation", "H1x"),
        P("5.1 Track 1 Results: Legacy vs. Modern Classifiers (UCI #327)", "H2x"),
    ]
    t1_sorted = sorted(t1["test_results"].items(), key=lambda kv: kv[1]["f1"], reverse=True)
    t1_tbl = [["Model", "Accuracy", "Precision", "Recall", "F1", "F2", "MCC", "ROC-AUC", "Brier"]] + [
        [m, f"{v['accuracy']:.4f}", f"{v['precision']:.4f}", f"{v['recall']:.4f}",
         f"{v['f1']:.4f}", f"{v['f2']:.4f}", f"{v['mcc']:.4f}", f"{v['roc_auc']:.4f}", f"{v['brier']:.4f}"]
        for m, v in t1_sorted
    ]
    mc1 = t1["mcnemar_dt_vs_xgb"]
    story += [
        make_table(t1_tbl, widths=[3.2 * cm] + [1.7 * cm] * 8),
        Spacer(1, 5),
        P(
            f"On deduplicated UCI #327 (n={t1a['test_rows']:,}), XGBoost achieves F1={xgb1['f1']:.4f} and ROC-AUC={xgb1['roc_auc']:.4f}, "
            f"statistically outperforming the pruned Decision Tree baseline (McNemar chi2={mc1['statistic']:.2f}, p={mc1['p_value']:.4g})."
        ),
        fig("fig2_track1_model_comparison.png", "Figure 5.1: Track 1 held-out performance across eight model families on deduplicated UCI #327.", max_height=8.2 * cm),
        PageBreak(),
        P("5.2 Track 2 Results: Domain-Grouped Raw-URL Benchmark (PhiUSIIL #967)", "H2x"),
    ]
    t2_sorted = sorted(t2["test_results"].items(), key=lambda kv: kv[1]["f1"], reverse=True)
    t2_tbl = [["Model (Pre-Fetch Raw URL)", "Acc", "Prec", "Rec", "F1", "MCC", "AUC", "FPR", "ECE"]] + [
        [m, f"{v['accuracy']:.4f}", f"{v['precision']:.4f}", f"{v['recall']:.4f}",
         f"{v['f1']:.4f}", f"{v['mcc']:.4f}", f"{v['roc_auc']:.4f}", f"{v['fpr']:.4f}", f"{v['ece']:.4f}"]
        for m, v in t2_sorted
    ]
    mc2 = t2["mcnemar_lr_vs_hybrid"]
    story += [
        make_table(t2_tbl, widths=[4.2 * cm] + [1.55 * cm] * 8),
        Spacer(1, 5),
        P(
            f"Evaluated strictly on unseen registered domains (n={t2a['test_rows']:,} test URLs, 0 domain overlap), the <b>Hybrid Stacking Ensemble</b> "
            f"combines domain-grouped OOF probabilities from XGBoost, LightGBM, CatBoost, and Character (3–5)-gram TF-IDF Logistic Regression, reaching "
            f"<b>{hyb['accuracy']:.2%} accuracy</b>, <b>{hyb['f1']:.4f} F1</b>, <b>{hyb['roc_auc']:.4f} ROC-AUC</b>, and <b>{hyb['ece']:.4f} ECE</b> "
            f"(McNemar vs. Lexical LR: chi2={mc2['statistic']:.1f}, p={mc2['p_value']:.3e})."
        ),
        fig("fig3_track2_roc_pr_curves.png", "Figure 5.2: Track 2 ROC and Precision-Recall curves on unseen registered domains.", max_height=6.8 * cm),
        fig("fig4_track2_confusion_matrices.png", "Figure 5.3: Track 2 held-out confusion matrices (gridlines suppressed for cell clarity).", max_height=5.0 * cm),
        PageBreak(),
        P("5.3 Track 2B Audit: Collection Artifacts & De-Biased Hostname Evaluation", "H2x"),
        P(
            f"Auditing PhiUSIIL reveals a critical collection asymmetry: <b>{t2a['legitimate_https_www_root_pct']:.1%}</b> of all legitimate URLs "
            f"in the dataset are canonicalized as bare <code>https://www.&lt;domain&gt;</code> root URLs with zero path, compared with only "
            f"<b>{t2a['phishing_https_www_root_pct']:.1%}</b> of phishing URLs. Naive raw-URL classifiers therefore exploit scheme, <code>www.</code>, "
            f"and trailing-slash presence—which can trigger false positives when a user supplies a legitimate root URL with a trailing slash "
            f"(such as <code>https://www.bamu.ac.in/</code>). Table 5.3 reports our <b>Track 2B De-Biased Hostname-Only</b> evaluation after stripping "
            f"scheme, <code>www.</code>, and path artifacts while preserving zero cross-split domain overlap."
        ),
    ]
    t2b_sorted = sorted(t2["debiased_test_results"].items(), key=lambda kv: kv[1]["f1"], reverse=True)
    t2b_tbl = [["De-Biased Hostname Model", "Acc", "Prec", "Rec", "F1", "MCC", "AUC", "FPR", "ECE"]] + [
        [m, f"{v['accuracy']:.4f}", f"{v['precision']:.4f}", f"{v['recall']:.4f}",
         f"{v['f1']:.4f}", f"{v['mcc']:.4f}", f"{v['roc_auc']:.4f}", f"{v['fpr']:.4f}", f"{v['ece']:.4f}"]
        for m, v in t2b_sorted
    ]
    deb_hyb = t2["debiased_test_results"]["Debiased Host Hybrid"]
    story += [
        make_table(t2b_tbl, widths=[4.2 * cm] + [1.55 * cm] * 8),
        Spacer(1, 6),
        P(
            f"Removing collection artifacts reduces headline accuracy from {hyb['accuracy']:.2%} (Track 2A) to <b>{deb_hyb['accuracy']:.2%}</b> "
            f"(F1={deb_hyb['f1']:.4f}, MCC={deb_hyb['mcc']:.4f}, ROC-AUC={deb_hyb['roc_auc']:.4f}), quantifying the true hostname-level signal "
            f"without scheme/path shortcuts. Accordingly, our live CLI tool (<code>src/predict_url.py</code>) uses the De-Biased Host Hybrid ensemble "
            f"paired with explicit URL deception guardrails."
        ),
        PageBreak(),
    ]

    # Chapter 6: SHAP, Calibration & Prevalence Shift
    story += [
        P("6. Explainable AI (SHAP), Calibration & Deployment Realism", "H1x"),
        P("6.1 Global SHAP Audit: Raw URL (Track 2A) vs. De-Biased Hostname (Track 2B)", "H2x"),
        P(
            "Using shap.TreeExplainer on XGBoost, Figure 6.1 contrasts global feature attributions before and after removing PhiUSIIL collection artifacts. "
            "On Raw URLs (left), <b>is_https</b>, <b>num_slashes</b>, and <b>path_length</b> dominate due to dataset homepage canonicalization. "
            "Once de-biased (right), genuine structural and entropy drivers—<b>host_length</b>, <b>host_shannon_entropy</b>, <b>host_char_continuation_rate</b>, "
            "and <b>subdomain_count</b>—govern model decisions."
        ),
        fig("fig5_shap_explainability.png", "Figure 6.1: Track 2A raw-URL SHAP (left, exposing collection bias) vs. Track 2B de-biased hostname SHAP (right).", max_height=6.2 * cm),
        P("6.2 Probability Calibration & Bayesian Prevalence Shift", "H2x"),
        fig("fig6_calibration_and_prevalence.png", "Figure 6.2: Reliability diagram (left) and Bayesian alert precision across realistic phishing base rates (right).", max_height=6.0 * cm),
    ]
    op_rows = [["Operating Policy", "Thresh.", "TPR (Rec.)", "FPR", "Prec@50%", "Prec@10%", "Prec@1%", "Prec@0.1%", "Alerts/10k"]]
    for k, lbl in [("default_0.50", "Default (0.50)"), ("fpr_1pct", "1.0% FPR Target"), ("fpr_0.1pct", "0.1% FPR Target")]:
        v = t2["operating_points"][k]
        op_rows.append([
            lbl, f"{v['threshold']:.3f}", f"{v['tpr']:.3%}", f"{v['fpr']:.3%}",
            f"{v['precision_50pct']:.2%}", f"{v['precision_10pct']:.2%}",
            f"{v['precision_1pct']:.2%}", f"{v['precision_0.1pct']:.2%}",
            f"{v['alerts_per_10k_at_0.1pct']:.1f}",
        ])
    story += [
        make_table(op_rows, widths=[2.5 * cm, 1.55 * cm, 1.75 * cm, 1.45 * cm, 1.6 * cm, 1.6 * cm, 1.6 * cm, 1.8 * cm, 1.95 * cm]),
        Spacer(1, 5),
        P(
            f"As Table 6.1 shows, the calibrated Hybrid Stacking Ensemble at threshold 0.50 operates at an ultra-low "
            f"{t2['operating_points']['default_0.50']['fpr']:.3%} FPR, preserving {t2['operating_points']['default_0.50']['precision_0.1pct']:.2%} "
            f"precision at 0.1% prevalence ({t2['operating_points']['default_0.50']['alerts_per_10k_at_0.1pct']:.1f} alerts/10k URLs), whereas relaxing to "
            f"0.125 or 0.010 drops 0.1%-prevalence precision to {op_01p['precision_0.1pct']:.2%} and {op_1p['precision_0.1pct']:.2%}."
        ),
        PageBreak(),
    ]

    # Chapter 7: Conclusion & References
    story += [
        P("7. Conclusions, Limitations & Future Scope", "H1x"),
        P("7.1 Key Conclusions", "H2x"),
        bullets([
            "Auditing legacy benchmarks is essential: UCI #327 contains 47.1% exact duplicate rows and 64 conflicting label vectors, making uncleaned splits overly optimistic.",
            "Pre-fetch URL profiling combining 28 lexical/entropy features with character (3–5)-gram TF-IDF achieves strong generalization across unseen registered domains (PhiUSIIL #967).",
            "SHAP attributions and probability calibration transform opaque ensemble probabilities into auditable, risk-calibrated SOC triage decisions.",
            "Operational thresholds must reflect real-world phishing base rates (0.1%–1.0%) rather than a fixed 0.50 convention.",
        ]),
        P("7.2 Scope Boundaries & Future Work", "H2x"),
        bullets([
            "Pre-fetch URL models cannot inspect rendered webpage DOM or visual brand logos when attackers compromise clean third-party hosts with benign-looking paths.",
            "Future extensions include fine-tuning lightweight URL transformers (URLTran/PhishBERT), integrating passive DNS/WHOIS and TLS certificate age feeds, and continuous temporal drift monitoring.",
        ]),
        Spacer(1, 0.3 * cm),
        P("References", "H1x"),
    ]
    for ref in REFERENCES_IEEE:
        story.append(P(ref, "Refx"))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Wrote final PDF report to {out_path}")
    return out_path


if __name__ == "__main__":
    build_pdf_report()
