"""Generate editable Word (DOCX) version of the Final Research Project Report."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from src.config import (
    ACADEMIC_YEAR,
    CLASS_NAME,
    DEPARTMENT_NAME,
    FIGURES_DIR,
    GUIDES,
    PROJECT_SUBTITLE,
    PROJECT_TITLE,
    REFERENCES_IEEE,
    REPORT_DATE,
    REPORT_DIR,
    RESULTS_PATH,
    TEAM_MEMBERS,
    UNIVERSITY_LOCATION,
    UNIVERSITY_NAME,
)


def _shade(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def _table(doc: Document, rows: list[list[str]], widths: list[float], header: bool = True) -> None:
    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.width = Inches(widths[c_i])
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(str(val))
            r.font.name = "Calibri"
            r.font.size = Pt(9)
            if header and r_i == 0:
                _shade(cell, "17324D")
                r.bold = True
                r.font.color.rgb = RGBColor(255, 255, 255)
            elif r_i % 2 == 1:
                _shade(cell, "F5F7FA")


def build_report_docx(out_path: Path = REPORT_DIR / "final_research_report.docx") -> Path:
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    t1 = results["track1_legacy"]
    t2 = results["track2_modern"]
    t1a = t1["audit"]
    t2a = t2["audit"]
    hyb = t2["test_results"]["Hybrid Stacking Ensemble"]
    xgb1 = t1["test_results"]["XGBoost"]

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.95)
        sec.right_margin = Inches(0.95)

    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    def center(txt: str, sz: int = 12, bold: bool = False, rgb: tuple[int, int, int] = (23, 50, 77), sp: int = 6):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(sp)
        r = p.add_run(txt)
        r.font.name = "Calibri"
        r.font.size = Pt(sz)
        r.bold = bold
        r.font.color.rgb = RGBColor(*rgb)

    def h1(txt: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(5)
        r = p.add_run(txt)
        r.font.name = "Calibri"
        r.font.size = Pt(14.5)
        r.bold = True
        r.font.color.rgb = RGBColor(23, 50, 77)

    def h2(txt: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(txt)
        r.font.name = "Calibri"
        r.font.size = Pt(12)
        r.bold = True
        r.font.color.rgb = RGBColor(47, 102, 144)

    def body(txt: str):
        p = doc.add_paragraph(txt)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(6)

    def add_fig(filename: str, caption: str, width_in: float = 6.3):
        path = FIGURES_DIR / filename
        if path.exists():
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str(path), width=Inches(width_in))
            cp = doc.add_paragraph(caption)
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.runs[0].font.size = Pt(9)
            cp.runs[0].font.color.rgb = RGBColor(93, 109, 126)

    # Cover
    center(UNIVERSITY_NAME.upper(), 15, True, sp=2)
    center(UNIVERSITY_LOCATION, 10.5, False, (93, 109, 126), sp=4)
    center(DEPARTMENT_NAME, 12.5, True, (47, 102, 144), sp=4)
    center(f"{CLASS_NAME}  |  Academic Year {ACADEMIC_YEAR}", 11, True, (42, 157, 143), sp=14)
    center("FINAL RESEARCH PROJECT REPORT", 13.5, True, (231, 111, 81), sp=8)
    center(PROJECT_TITLE, 18, True, sp=6)
    center(PROJECT_SUBTITLE, 11, False, (93, 109, 126), sp=16)

    center("Submitted By", 11, True, sp=4)
    _table(doc, [["Sr.", "Student Name", "PRN", "Research Contribution"]] + [
        [str(m["sr"]), m["name"], m["prn"], m["role"]] for m in TEAM_MEMBERS
    ], [0.5, 1.5, 1.6, 2.9])
    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    center("Under the Guidance of", 11, True, sp=4)
    _table(doc, [["Guide", "Affiliation"]] + [
        [g, f"{DEPARTMENT_NAME}, {UNIVERSITY_NAME}"] for g in GUIDES
    ], [2.4, 4.1])
    doc.add_paragraph().paragraph_format.space_after = Pt(12)
    center(f"Submission Date: {REPORT_DATE}", 11, True)
    doc.add_page_break()

    # Certificate & Declaration
    center("CERTIFICATE", 16, True, sp=10)
    body(
        f'This is to certify that the Research Project Report entitled "{PROJECT_TITLE}" is a bonafide work carried out by '
        f"{TEAM_MEMBERS[0]['name']} (PRN: {TEAM_MEMBERS[0]['prn']}), {TEAM_MEMBERS[1]['name']} (PRN: {TEAM_MEMBERS[1]['prn']}), "
        f"and {TEAM_MEMBERS[2]['name']} (PRN: {TEAM_MEMBERS[2]['prn']}), students of {CLASS_NAME} at the {DEPARTMENT_NAME}, {UNIVERSITY_NAME}, "
        f"{UNIVERSITY_LOCATION}, during the academic year {ACADEMIC_YEAR}, under our guidance."
    )
    doc.add_paragraph().paragraph_format.space_after = Pt(24)
    _table(doc, [
        ["Project Guide", "Project Guide", "Head of Department"],
        [f"\n\n____________________\n{GUIDES[0]}", f"\n\n____________________\n{GUIDES[1]}", f"\n\n____________________\nHead, {DEPARTMENT_NAME}"],
    ], [2.15, 2.15, 2.2])
    doc.add_paragraph().paragraph_format.space_after = Pt(16)

    center("DECLARATION", 15, True, sp=8)
    body(
        f'We declare that the project report titled "{PROJECT_TITLE}" submitted to {DEPARTMENT_NAME}, {UNIVERSITY_NAME} is an original record '
        f"of our research and implementation work carried out under the guidance of {GUIDES[0]} and {GUIDES[1]}."
    )
    _table(doc, [["Student Name", "PRN", "Signature", "Date"]] + [
        [f"{m['sr']}. {m['name']}", m["prn"], "", REPORT_DATE] for m in TEAM_MEMBERS
    ], [1.9, 1.7, 1.7, 1.2])
    doc.add_page_break()

    # Acknowledgement & Abstract
    h1("Acknowledgement")
    body(
        f"We sincerely thank our guides, {GUIDES[0]} and {GUIDES[1]}, along with the Head of Department and faculty of "
        f"{DEPARTMENT_NAME}, {UNIVERSITY_NAME}, for their guidance and support."
    )
    h1("Abstract")
    body(
        f"This study modernizes phishing website detection across two experimental tracks. Track 1 audits the 2012 UCI #327 benchmark "
        f"({t1a['raw_rows']:,} rows), uncovering {t1a['exact_duplicate_rows']:,} exact duplicates (47.1%) and {t1a['conflicting_feature_patterns']} "
        f"conflicting feature patterns; after deduplication, XGBoost achieves F1={xgb1['f1']:.4f} and ROC-AUC={xgb1['roc_auc']:.4f}. "
        f"Track 2 builds a zero-fetch raw-URL pipeline on the 2024 PhiUSIIL dataset (UCI #967, {t2a['unique_urls']:,} unique URLs across "
        f"{t2a['unique_registered_domains']:,} registered domains) under strict domain-grouped splitting. Combining 28 lexical/entropy features "
        f"and character (3–5)-gram TF-IDF via 3-fold OOF Hybrid Stacking yields {hyb['accuracy']:.2%} accuracy, {hyb['f1']:.4f} F1, "
        f"{hyb['mcc']:.4f} MCC, {hyb['roc_auc']:.4f} ROC-AUC, and {hyb['ece']:.4f} ECE, accompanied by SHAP explanations and Bayesian prevalence-shift analysis."
    )
    doc.add_page_break()

    # Chapters
    h1("1. Introduction")
    body(
        "Modern phishing infrastructure increasingly abuses reputable cloud hosting platforms (such as web.app, firebaseapp.com, repl.co, and workers.dev) "
        "with valid HTTPS certificates, undermining traditional blocklists and static SSL checks. Pre-fetch machine learning on raw URL strings offers "
        "millisecond-level protection before potentially malicious payloads are downloaded."
    )
    h1("2. Literature Review")
    _table(doc, [
        ["Study / Year", "Dataset / Method", "Key Contribution", "Identified Gap"],
        ["Mohammad et al. (2012)", "UCI #327 (30 rules)", "Hand-crafted URL/SSL features.", "No raw URLs/timestamps; 47.1% duplicates."],
        ["Papernot (2015)", "UCI #327 Decision Tree", "Compact Python 2 baseline.", "Data version drift (2,456 vs 11,055); accuracy-only."],
        ["Maneriker et al. (2021)", "URLTran (Transformers)", "High TPR at 0.01% FPR.", "Heavy compute; lacks feature-level SHAP reasons."],
        ["Prasad & Chandra (2024)", "PhiUSIIL #967 (235k URLs)", "Modern URL + DOM security profile.", "Post-fetch DOM features incur crawl risk."],
        ["Present Study (2026)", "Dual-Track Hybrid + SHAP", "Domain-grouped pre-fetch stack.", "Resolves leakage, calibration & prevalence shift."],
    ], [1.4, 1.5, 1.8, 1.8])

    h1("3. Dataset Auditing & Leakage Analysis")
    body(
        f"Track 1 removes {t1a['exact_duplicate_rows']:,} exact duplicate rows from UCI #327 ({t1a['unique_rows']:,} unique rows remain). "
        f"Track 2 curates {t2a['unique_urls']:,} unique URLs from PhiUSIIL #967 (normalizing raw label 0=Phishing to positive class 1) "
        f"and enforces zero registered-domain overlap ({t2a['cross_split_domain_overlap']} overlap) via GroupShuffleSplit."
    )
    add_fig("fig1_dataset_audit.png", "Figure 3.1: Legacy UCI #327 and Modern PhiUSIIL #967 dataset audits.")

    h1("4. Proposed Architecture & Feature Engineering")
    body(
        "The pipeline extracts 28 deterministic pre-fetch URL features (lengths, Shannon entropy, CharContinuationRate, IP/Punycode/shortener/TLD flags, "
        "and brand-impersonation mismatch) and fuses them with character (3–5)-gram TF-IDF probabilities via 3-fold domain-grouped OOF stacking."
    )
    add_fig("fig0_system_architecture.png", "Figure 4.1: Dual-track explainable phishing website detection architecture.")

    h1("5. Experimental Results")
    h2("5.1 Track 1 Held-Out Results (UCI #327)")
    t1_rows = [["Model", "Accuracy", "F1", "MCC", "ROC-AUC", "Brier"]] + [
        [m, f"{v['accuracy']:.4f}", f"{v['f1']:.4f}", f"{v['mcc']:.4f}", f"{v['roc_auc']:.4f}", f"{v['brier']:.4f}"]
        for m, v in sorted(t1["test_results"].items(), key=lambda kv: kv[1]["f1"], reverse=True)
    ]
    _table(doc, t1_rows, [2.1, 0.88, 0.88, 0.88, 0.88, 0.88])
    add_fig("fig2_track1_model_comparison.png", "Figure 5.1: Track 1 comparison across eight classifiers.")

    h2("5.2 Track 2 Domain-Grouped Results (PhiUSIIL #967)")
    t2_rows = [["Model (Raw URL Only)", "Acc", "Prec", "Rec", "F1", "MCC", "AUC", "ECE"]] + [
        [m, f"{v['accuracy']:.4f}", f"{v['precision']:.4f}", f"{v['recall']:.4f}",
         f"{v['f1']:.4f}", f"{v['mcc']:.4f}", f"{v['roc_auc']:.4f}", f"{v['ece']:.4f}"]
        for m, v in sorted(t2["test_results"].items(), key=lambda kv: kv[1]["f1"], reverse=True)
    ]
    _table(doc, t2_rows, [2.0, 0.64, 0.64, 0.64, 0.64, 0.64, 0.65, 0.65])
    add_fig("fig3_track2_roc_pr_curves.png", "Figure 5.2: Track 2 ROC and Precision-Recall curves.")
    add_fig("fig4_track2_confusion_matrices.png", "Figure 5.3: Track 2 confusion matrices on unseen domains.")

    h2("5.3 Track 2B: Collection-Artifact Audit (De-Biased Hostname-Only)")
    deb_hyb = t2["debiased_test_results"]["Debiased Host Hybrid"]
    body(
        f"Auditing PhiUSIIL reveals that {t2a['legitimate_https_www_root_pct']:.1%} of legitimate URLs are formatted as bare https://www.<domain> "
        f"root links (versus {t2a['phishing_https_www_root_pct']:.1%} for phishing). Stripping scheme, www., and path artifacts isolates true "
        f"hostname-level signal (Debiased Host Hybrid: Acc={deb_hyb['accuracy']:.2%}, F1={deb_hyb['f1']:.4f}, AUC={deb_hyb['roc_auc']:.4f}) and "
        f"prevents trailing-slash false positives in live URL prediction."
    )
    t2b_rows = [["De-Biased Model", "Acc", "Prec", "Rec", "F1", "MCC", "AUC", "ECE"]] + [
        [m, f"{v['accuracy']:.4f}", f"{v['precision']:.4f}", f"{v['recall']:.4f}",
         f"{v['f1']:.4f}", f"{v['mcc']:.4f}", f"{v['roc_auc']:.4f}", f"{v['ece']:.4f}"]
        for m, v in sorted(t2["debiased_test_results"].items(), key=lambda kv: kv[1]["f1"], reverse=True)
    ]
    _table(doc, t2b_rows, [2.0, 0.64, 0.64, 0.64, 0.64, 0.64, 0.65, 0.65])

    h1("6. SHAP Explainability, Calibration & Prevalence Shift")
    op_def = t2["operating_points"]["default_0.50"]
    op_1p = t2["operating_points"]["fpr_1pct"]
    body(
        f"Figure 6.1 contrasts Track 2A raw-URL SHAP (dominated by is_https and num_slashes collection bias) against Track 2B de-biased hostname SHAP "
        f"(structural length, entropy, continuation rate, and subdomain drivers). Calibration and Bayesian prevalence-shift analysis "
        f"confirm that operating at default 0.50 ({op_def['fpr']:.3%} FPR) preserves {op_def['precision_0.1pct']:.2%} alert precision at 0.1% phishing prevalence, "
        f"whereas relaxing to a 1.0% FPR cap cuts 0.1%-prevalence precision to {op_1p['precision_0.1pct']:.2%}."
    )
    add_fig("fig5_shap_explainability.png", "Figure 6.1: Raw-URL SHAP (left) vs. De-Biased Hostname SHAP (right).")
    add_fig("fig6_calibration_and_prevalence.png", "Figure 6.2: Reliability curve and Bayesian prevalence-shift precision.")
    op_rows = [["Policy", "Threshold", "TPR", "FPR", "Prec@50%", "Prec@1%", "Prec@0.1%", "Alerts/10k@0.1%"]]
    for k, lbl in [("default_0.50", "Default 0.50"), ("fpr_1pct", "1.0% FPR"), ("fpr_0.1pct", "0.1% FPR")]:
        v = t2["operating_points"][k]
        op_rows.append([lbl, f"{v['threshold']:.3f}", f"{v['tpr']:.3%}", f"{v['fpr']:.3%}",
                        f"{v['precision_50pct']:.2%}", f"{v['precision_1pct']:.2%}",
                        f"{v['precision_0.1pct']:.2%}", f"{v['alerts_per_10k_at_0.1pct']:.1f}"])
    _table(doc, op_rows, [1.1, 0.75, 0.75, 0.75, 0.78, 0.78, 0.78, 0.81])

    h1("7. Conclusions & Future Scope")
    body(
        "Our dual-track evaluation demonstrates that duplicate removal, registered-domain grouping, pre-fetch lexical + char-ngram stacking, "
        "SHAP transparency, and prevalence-aware thresholding are all necessary for trustworthy phishing defense. Future work will incorporate "
        "lightweight URL transformer embeddings, passive DNS/WHOIS telemetry, and continuous temporal drift monitoring."
    )

    h1("References")
    for ref in REFERENCES_IEEE:
        p = doc.add_paragraph(ref)
        p.paragraph_format.space_after = Pt(3)
        p.runs[0].font.size = Pt(9.5)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    print(f"Wrote final DOCX report to {out_path}")
    return out_path


if __name__ == "__main__":
    build_report_docx()
