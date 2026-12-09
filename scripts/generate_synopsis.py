"""Generate Project Synopsis in both DOCX (editable Word) and PDF formats."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table as RLTable,
    TableStyle as RLTableStyle,
)

from src.config import (
    ACADEMIC_YEAR,
    CLASS_NAME,
    DEPARTMENT_NAME,
    FIGURES_DIR,
    GUIDES,
    PROJECT_SUBTITLE,
    PROJECT_TITLE,
    REFERENCES_IEEE,
    SYNOPSIS_DATE,
    SYNOPSIS_DIR,
    TEAM_MEMBERS,
    UNIVERSITY_LOCATION,
    UNIVERSITY_NAME,
)


LITERATURE_ROWS = [
    ["Author / Year", "Dataset / Method", "Key Finding", "Identified Gap"],
    ["Mohammad et al. (2012)", "UCI #327 (30 rule features)", "Hand-crafted URL/SSL/HTML rules enable ML classification.", "No raw URLs, no timestamps, 47.1% exact duplicates."],
    ["Papernot (2015)", "UCI #327 Decision Tree", "Reports ~90.5% accuracy on fixed row slice.", "Python 2 code, accuracy-only, unseeded, severe data leakage."],
    ["Maneriker et al. (2021)", "URLTran (Transformers)", "Subword sequence modeling excels at 0.01% FPR.", "High compute footprint; limited per-feature analyst explanation."],
    ["Prasad & Chandra (2024)", "PhiUSIIL UCI #967 (235k URLs)", "Modern URL + DOM profile captures evolving threats.", "Post-fetch DOM features risk crawl cost; needs pre-fetch domain-grouped eval."],
    ["Proposed Study (2026)", "Dual-Track GBDT + Char-Ngram + SHAP", "Domain-grouped pre-fetch hybrid stack + XAI + calibration.", "Addresses leakage, explainability, and realistic base-rate precision."],
]

MILESTONE_ROWS = [
    ["Phase", "Deliverable / Activity", "Timeline", "Status"],
    ["Phase 1", "Problem formulation, legacy benchmark audit & Synopsis submission", "Week 1–2", "Completed"],
    ["Phase 2", "PhiUSIIL curation, domain-grouped split & 28-feature lexical extractor", "Week 3–4", "Completed"],
    ["Phase 3", "XGBoost, LightGBM, CatBoost, Char-Ngram & OOF Hybrid Stacking", "Week 5–7", "Completed"],
    ["Phase 4", "SHAP explainability, calibration, prevalence-shift & live URL CLI", "Week 8–9", "Completed"],
    ["Phase 5", "Final Research Report (DOCX/PDF) & Defense Presentation (PPTX)", "Week 10–12", "Ready for Review"],
]

OBJECTIVES = [
    "Critically audit and reproduce the legacy 2012/2015 phishing detection benchmark (UCI #327) to quantify duplicate leakage, contradictory labels, and protocol fragility.",
    "Design and implement a deterministic, zero-fetch URL lexical, entropy, and deception-signal extractor (28 features) safe for pre-fetch gateway scoring.",
    "Benchmark modern gradient-boosted ensembles (XGBoost, LightGBM, CatBoost), character n-gram TF-IDF sequence models, and a domain-grouped Hybrid Stacking Ensemble on the 2024 PhiUSIIL corpus (235,795 URLs).",
    "Provide transparent global and local prediction explanations using SHAP (TreeExplainer) to bridge black-box scores and cybersecurity analyst triage.",
    "Evaluate deployment readiness using probability calibration (Brier score, ECE), strict low-FPR thresholds (0.1% and 1.0% FPR), and Bayesian prevalence-shift analysis.",
]


def _set_cell_bg(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def _docx_table(doc: Document, rows: list[list[str]], col_widths: list[float] | None = None, header: bool = True) -> None:
    tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            if col_widths:
                cell.width = Inches(col_widths[c_idx])
            para = cell.paragraphs[0]
            para.paragraph_format.space_before = Pt(3)
            para.paragraph_format.space_after = Pt(3)
            run = para.add_run(str(val))
            run.font.name = "Calibri"
            run.font.size = Pt(9.5)
            if header and r_idx == 0:
                _set_cell_bg(cell, "17324D")
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
            elif r_idx % 2 == 1:
                _set_cell_bg(cell, "F5F7FA")


def build_synopsis_docx(out_path: Path) -> Path:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.95)
        sec.right_margin = Inches(0.95)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(38, 50, 56)

    def center_p(text: str, size: int = 12, bold: bool = False, color: tuple[int, int, int] = (23, 50, 77), space_after: int = 6):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(size)
        r.bold = bold
        r.font.color.rgb = RGBColor(*color)
        return p

    # Cover Page
    center_p(UNIVERSITY_NAME.upper(), size=15, bold=True, space_after=2)
    center_p(UNIVERSITY_LOCATION, size=10.5, color=(93, 109, 126), space_after=6)
    center_p(DEPARTMENT_NAME, size=13, bold=True, color=(47, 102, 144), space_after=4)
    center_p(f"{CLASS_NAME}  |  Academic Year {ACADEMIC_YEAR}", size=11, bold=True, color=(58, 141, 140), space_after=18)

    center_p("PROJECT SYNOPSIS", size=14, bold=True, color=(231, 111, 81), space_after=8)
    center_p(PROJECT_TITLE, size=18, bold=True, space_after=8)
    center_p(PROJECT_SUBTITLE, size=11.5, color=(93, 109, 126), space_after=20)

    center_p("Submitted By", size=11.5, bold=True, space_after=6)
    team_rows = [["Sr.", "Student Name", "PRN", "Primary Contribution Area"]] + [
        [str(m["sr"]), m["name"], m["prn"], m["role"]] for m in TEAM_MEMBERS
    ]
    _docx_table(doc, team_rows, col_widths=[0.5, 1.5, 1.6, 3.0], header=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    center_p("Under the Guidance of", size=11.5, bold=True, space_after=6)
    guide_rows = [["Guide", "Department / Affiliation"]] + [
        [g, f"{DEPARTMENT_NAME}, {UNIVERSITY_NAME}"] for g in GUIDES
    ]
    _docx_table(doc, guide_rows, col_widths=[2.4, 4.2], header=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(14)
    center_p(f"Submission Date: {SYNOPSIS_DATE}", size=11, bold=True, color=(23, 50, 77))

    doc.add_page_break()

    def h1(text: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(13.5)
        r.bold = True
        r.font.color.rgb = RGBColor(23, 50, 77)

    def body(text: str):
        p = doc.add_paragraph(text)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(6)

    h1("1. Introduction & Background")
    body(
        "Phishing websites impersonate trusted banking, cloud, e-commerce, and authentication portals to harvest user credentials and financial data. "
        "Conventional blocklists fail against ephemeral campaigns hosted on legitimate cloud infrastructure (such as Firebase, Web.app, Workers.dev, and Replit) "
        "that carry valid HTTPS certificates. Consequently, automated machine learning detection based on URL structure, character patterns, and lexical entropy "
        "has become an essential first line of defense."
    )

    h1("2. Problem Statement & Motivation")
    body(
        "Many academic phishing detection baselines still rely on legacy 2012 tabular benchmarks (such as UCI #327 with 11,055 rows and 30 discretized rules) "
        "or unseeded single-model tutorials (e.g., Papernot, 2015). A critical audit reveals severe methodological gaps in these older studies: 47.1% exact duplicate "
        "rows (5,206 of 11,055), 64 feature vectors with contradictory labels, absence of raw URL strings and timestamps, uncalibrated accuracy-only evaluation, "
        "and unrealistic 50% class-balance assumptions. This research modernizes the evaluation and introduces a pre-fetch, domain-grouped, explainable detection pipeline "
        "benchmarked on the 2024 PhiUSIIL dataset (235,795 URLs)."
    )

    h1("3. Literature Review & Comparative Gap")
    _docx_table(doc, LITERATURE_ROWS, col_widths=[1.35, 1.55, 1.85, 1.85], header=True)

    h1("4. Objectives & Scope")
    for obj in OBJECTIVES:
        p = doc.add_paragraph(obj, style="List Bullet")
        p.paragraph_format.space_after = Pt(3)

    h1("5. Proposed Methodology & Dual-Track Architecture")
    body(
        "The proposed methodology integrates two complementary tracks. Track 1 audits and upgrades the 2012 UCI #327 benchmark across eight model families "
        "(Logistic Regression, Decision Tree, Random Forest, HistGradientBoosting, XGBoost, LightGBM, CatBoost, and MLP) using exact deduplication, "
        "5-fold stratified cross-validation, and McNemar significance tests. Track 2 processes 235,795 raw URLs from PhiUSIIL (UCI #967), enforces zero domain overlap "
        "between training and test splits via GroupShuffleSplit on registered domains, extracts 28 deterministic pre-fetch lexical/entropy/deception features, "
        "combines them with character (3–5)-gram TF-IDF representations in a 3-fold domain-grouped out-of-fold Hybrid Stacking Ensemble, and integrates SHAP explanations "
        "alongside Bayesian prevalence-shift evaluation."
    )
    arch_img = FIGURES_DIR / "fig0_system_architecture.png"
    if arch_img.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(arch_img), width=Inches(6.4))

    h1("6. Datasets & Technology Stack")
    stack_rows = [
        ["Component", "Specification"],
        ["Legacy Benchmark", "UCI Phishing Websites (#327) — 11,055 rows, 30 encoded predictors"],
        ["Modern URL Corpus", "UCI PhiUSIIL Phishing URL Dataset (#967, 2024) — 235,795 raw URLs"],
        ["Language & Runtime", "Python 3.14, scikit-learn, pandas, numpy, joblib"],
        ["Modern ML & XAI", "XGBoost, LightGBM, CatBoost, Char-Ngram TF-IDF, SHAP (TreeExplainer)"],
        ["Reporting & Slides", "Jupyter Notebook, matplotlib, seaborn, ReportLab, python-docx, python-pptx"],
    ]
    _docx_table(doc, stack_rows, col_widths=[1.8, 4.8], header=True)

    h1("7. Work Plan & Expected Outcomes")
    _docx_table(doc, MILESTONE_ROWS, col_widths=[0.9, 3.6, 1.0, 1.1], header=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    body(
        "Expected outcomes include: (1) reproducible evidence showing how duplicate and domain leakage inflate legacy accuracy estimates, "
        "(2) a pre-fetch hybrid URL detection bundle with calibrated probabilities and per-URL SHAP explanations, "
        "(3) quantitative operational trade-offs under realistic 1% and 0.1% phishing base rates, and (4) a live CLI scoring tool."
    )

    h1("8. References")
    for ref in REFERENCES_IEEE:
        p = doc.add_paragraph(ref)
        p.paragraph_format.space_after = Pt(3)
        for run in p.runs:
            run.font.size = Pt(9.5)

    h1("9. Approval Signatures")
    sig_rows = [
        ["Students (Submitted By)", "Project Guides", "Head of Department"],
        [
            "\n".join(f"{m['sr']}. {m['name']} ({m['prn']})" for m in TEAM_MEMBERS),
            "1. Dr. Sathish Bhalshankar\n2. Dr. Yashwant Waykar",
            f"Head, {DEPARTMENT_NAME}\n{UNIVERSITY_NAME}",
        ],
    ]
    _docx_table(doc, sig_rows, col_widths=[2.2, 2.2, 2.2], header=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    print(f"Wrote synopsis DOCX to {out_path}")
    return out_path


def build_synopsis_pdf(out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    NAVY = colors.HexColor("#17324D")
    BLUE = colors.HexColor("#2F6690")
    ORANGE = colors.HexColor("#E76F51")
    LIGHT = colors.HexColor("#F5F7FA")
    GREY = colors.HexColor("#5D6D7E")

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("STitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, leading=23, textColor=NAVY, alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle("SSub", parent=styles["Normal"], fontName="Helvetica", fontSize=10.5, leading=14, textColor=GREY, alignment=TA_CENTER, spaceAfter=6))
    styles.add(ParagraphStyle("SUniv", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=NAVY, alignment=TA_CENTER, spaceAfter=3))
    styles.add(ParagraphStyle("SDept", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11, leading=15, textColor=BLUE, alignment=TA_CENTER, spaceAfter=4))
    styles.add(ParagraphStyle("SBanner", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=ORANGE, alignment=TA_CENTER, spaceBefore=8, spaceAfter=8))
    styles.add(ParagraphStyle("SH1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=NAVY, spaceBefore=10, spaceAfter=5))
    styles.add(ParagraphStyle("SBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5, leading=13.5, alignment=TA_JUSTIFY, textColor=colors.HexColor("#263238"), spaceAfter=6))
    styles.add(ParagraphStyle("STblTxt", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.0, leading=10.5, alignment=TA_LEFT))
    styles.add(ParagraphStyle("STblHdr", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=8.0, leading=10.5, alignment=TA_LEFT, textColor=colors.white))
    styles.add(ParagraphStyle("SRef", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.2, leading=11, alignment=TA_LEFT, spaceAfter=3))

    def P(txt, st="SBody"):
        return Paragraph(txt, styles[st])

    def mk_tbl(rows, widths):
        cooked = [
            [P(str(c), "STblHdr" if r_i == 0 else "STblTxt") for c in r]
            for r_i, r in enumerate(rows)
        ]
        t = RLTable(cooked, colWidths=widths, repeatRows=1, hAlign="CENTER")
        t.setStyle(RLTableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    def footer(canvas, doc):
        canvas.saveState()
        w, _ = A4
        canvas.setStrokeColor(colors.HexColor("#D5DCE3"))
        canvas.line(2*cm, 1.35*cm, w - 2*cm, 1.35*cm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREY)
        canvas.drawString(2*cm, 0.95*cm, f"{DEPARTMENT_NAME} — BAMU | Project Synopsis")
        canvas.drawRightString(w - 2*cm, 0.95*cm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4, rightMargin=1.8*cm, leftMargin=1.8*cm,
        topMargin=1.7*cm, bottomMargin=1.8*cm,
        title=f"Project Synopsis - {PROJECT_TITLE}",
        author=", ".join(m["name"] for m in TEAM_MEMBERS),
    )

    story = [
        Spacer(1, 0.8*cm),
        P(UNIVERSITY_NAME.upper(), "SUniv"),
        P(UNIVERSITY_LOCATION, "SSub"),
        P(DEPARTMENT_NAME, "SDept"),
        P(f"{CLASS_NAME}  |  Academic Year {ACADEMIC_YEAR}", "SSub"),
        Spacer(1, 0.6*cm),
        P("PROJECT SYNOPSIS", "SBanner"),
        P(PROJECT_TITLE, "STitle"),
        P(PROJECT_SUBTITLE, "SSub"),
        Spacer(1, 0.7*cm),
        P("<b>Submitted By</b>", "SSub"),
        mk_tbl(
            [["Sr.", "Student Name", "PRN", "Primary Contribution Area"]]
            + [[str(m["sr"]), m["name"], m["prn"], m["role"]] for m in TEAM_MEMBERS],
            [1.1*cm, 3.5*cm, 3.9*cm, 8.3*cm],
        ),
        Spacer(1, 0.6*cm),
        P("<b>Under the Guidance of</b>", "SSub"),
        mk_tbl(
            [["Project Guide", "Affiliation"]]
            + [[g, f"{DEPARTMENT_NAME}, {UNIVERSITY_NAME}"] for g in GUIDES],
            [5.8*cm, 11.0*cm],
        ),
        Spacer(1, 0.9*cm),
        P(f"<b>Submission Date:</b> {SYNOPSIS_DATE}", "SSub"),
        PageBreak(),
        P("1. Introduction & Background", "SH1"),
        P(
            "Phishing websites imitate legitimate financial, cloud, and enterprise portals to steal credentials and sensitive user data. "
            "Modern phishing campaigns increasingly deploy on reputable cloud-hosting platforms (such as Firebase, Web.app, Workers.dev, and Replit) "
            "with valid HTTPS certificates, defeating legacy static blocklists and rule-based SSL checks. Automated machine learning models operating "
            "directly on raw URL structure, character patterns, and lexical entropy provide rapid, scalable pre-fetch protection."
        ),
        P("2. Problem Statement & Motivation", "SH1"),
        P(
            "Existing classroom and benchmark phishing detectors commonly rely on the 2012 UCI dataset (#327, 11,055 rows) and unseeded single-model scripts "
            "(Papernot, 2015). Our audit identifies 5,206 exact duplicate rows (47.1%), 64 conflicting feature patterns, missing raw URLs and timestamps, "
            "and uncalibrated accuracy-only evaluation. This research upgrades both methodology and data by pairing the audited legacy baseline with a "
            "domain-grouped, explainable modern pipeline evaluated on 235,795 URLs from the 2024 PhiUSIIL dataset (UCI #967)."
        ),
        P("3. Literature Review & Comparative Gap", "SH1"),
        mk_tbl(LITERATURE_ROWS, [3.2*cm, 3.8*cm, 4.8*cm, 5.0*cm]),
        P("4. Objectives & Scope", "SH1"),
        ListFlowable(
            [ListItem(P(o), leftIndent=12) for o in OBJECTIVES],
            bulletType="bullet", start="circle", leftIndent=16, bulletFontSize=5.5, spaceAfter=5,
        ),
        PageBreak(),
        P("5. Proposed Methodology & Dual-Track Architecture", "SH1"),
        P(
            "Track 1 audits UCI #327 after exact deduplication and compares eight model families (Logistic Regression, Decision Tree, Random Forest, "
            "HistGradientBoosting, XGBoost, LightGBM, CatBoost, and MLP) under 5-fold stratified cross-validation and McNemar testing. "
            "Track 2 ingests 235,795 raw URLs from PhiUSIIL (UCI #967), enforces strict domain-grouped splitting (zero registered-domain overlap), "
            "evaluates both raw-URL (Track 2A) and scheme/www/path-de-biased hostname models (Track 2B) using OOF Hybrid Stacking Ensembles, "
            "and provides SHAP attributions plus Bayesian prevalence-shift analysis."
        ),
    ]

    arch_img = FIGURES_DIR / "fig0_system_architecture.png"
    if arch_img.exists():
        iw, ih = ImageReader(str(arch_img)).getSize()
        w = 16.6*cm
        story.append(KeepTogether([
            RLImage(str(arch_img), width=w, height=w * (ih / iw), hAlign="CENTER"),
            Spacer(1, 3),
            P("Figure 1: Proposed dual-track explainable phishing website detection architecture.", "SSub"),
        ]))

    story += [
        P("6. Datasets & Technology Stack", "SH1"),
        mk_tbl([
            ["Component", "Specification"],
            ["Legacy Benchmark", "UCI Phishing Websites (#327) — 11,055 rows, 30 encoded predictors"],
            ["Modern URL Corpus", "UCI PhiUSIIL Phishing URL Dataset (#967, 2024) — 235,795 raw URLs"],
            ["Core Stack", "Python 3.14, scikit-learn, pandas, numpy, joblib, Jupyter"],
            ["Modern ML & XAI", "XGBoost, LightGBM, CatBoost, Char-Ngram TF-IDF, SHAP (TreeExplainer)"],
            ["Documentation", "ReportLab, python-docx, python-pptx, matplotlib, seaborn"],
        ], [4.2*cm, 12.6*cm]),
        P("7. Work Plan & Expected Outcomes", "SH1"),
        mk_tbl(MILESTONE_ROWS, [2.2*cm, 9.2*cm, 2.4*cm, 3.0*cm]),
        Spacer(1, 6),
        P(
            "Expected outcomes include quantitative evidence of duplicate and domain leakage, a calibrated pre-fetch Hybrid Stacking Ensemble with "
            "real-time CLI scoring and SHAP explanations, and operational precision projections across realistic 1% and 0.1% traffic prevalence."
        ),
        PageBreak(),
        P("8. References", "SH1"),
    ]
    for ref in REFERENCES_IEEE:
        story.append(P(ref, "SRef"))

    story += [
        Spacer(1, 8),
        P("9. Approval Signatures", "SH1"),
        mk_tbl([
            ["Students (Submitted By)", "Project Guides", "Head of Department"],
            [
                "<br/>".join(f"{m['sr']}. {m['name']} ({m['prn']})" for m in TEAM_MEMBERS),
                "1. Dr. Sathish Bhalshankar<br/>2. Dr. Yashwant Waykar",
                f"Head, {DEPARTMENT_NAME}<br/>{UNIVERSITY_NAME}",
            ],
        ], [6.2*cm, 5.2*cm, 5.4*cm]),
    ]

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Wrote synopsis PDF to {out_path}")
    return out_path


def main() -> None:
    build_synopsis_docx(SYNOPSIS_DIR / "project_synopsis.docx")
    build_synopsis_pdf(SYNOPSIS_DIR / "project_synopsis.pdf")


if __name__ == "__main__":
    main()
