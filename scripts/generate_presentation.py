"""Generate a 15-slide 16:9 academic PowerPoint deck from verified experimental results."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from src.config import (
    ACADEMIC_YEAR,
    CLASS_NAME,
    DEPARTMENT_NAME,
    FIGURES_DIR,
    GUIDES,
    PRESENTATION_DIR,
    PROJECT_SUBTITLE,
    PROJECT_TITLE,
    REPORT_DATE,
    RESULTS_PATH,
    TEAM_MEMBERS,
    UNIVERSITY_LOCATION,
    UNIVERSITY_NAME,
)

NAVY = RGBColor(23, 50, 77)
BLUE = RGBColor(47, 102, 144)
TEAL = RGBColor(42, 157, 143)
ORANGE = RGBColor(231, 111, 81)
SLATE = RGBColor(38, 50, 56)
MUTED = RGBColor(93, 109, 126)
PALE = RGBColor(234, 242, 248)
LIGHT = RGBColor(245, 247, 250)
WHITE = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)


def _add_bg(slide, color: RGBColor = WHITE) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, title: str, kicker: str, slide_num: int) -> None:
    _add_bg(slide, WHITE)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.92))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.92), Inches(13.333), Inches(0.05))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.08), Inches(11.8), Inches(0.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = kicker.upper()
    r0.font.name = "Calibri"
    r0.font.size = Pt(10)
    r0.font.bold = True
    r0.font.color.rgb = RGBColor(163, 228, 215)

    p1 = tf.add_paragraph()
    r1 = p1.add_run()
    r1.text = title
    r1.font.name = "Calibri"
    r1.font.size = Pt(22)
    r1.font.bold = True
    r1.font.color.rgb = WHITE

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.2), Inches(0.3))
    ftf = ft.text_frame
    fp = ftf.paragraphs[0]
    fr = fp.add_run()
    fr.text = f"{DEPARTMENT_NAME} — {UNIVERSITY_NAME}  |  {CLASS_NAME}  |  Slide {slide_num}/15"
    fr.font.name = "Calibri"
    fr.font.size = Pt(9.5)
    fr.font.color.rgb = MUTED


def _add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def _add_card(slide, x: float, y: float, w: float, h: float, title: str, bullets: list[str],
              fill_color: RGBColor = LIGHT, border_color: RGBColor = BORDER, title_color: RGBColor = NAVY) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = 0.03
    box.fill.solid()
    box.fill.fore_color.rgb = fill_color
    box.line.color.rgb = border_color
    box.line.width = Pt(1.0)

    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.12), Inches(w - 0.36), Inches(h - 0.22))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.space_after = Pt(6)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = "Calibri"
    r0.font.size = Pt(14)
    r0.font.bold = True
    r0.font.color.rgb = title_color

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = f"• {b}"
        r.font.name = "Calibri"
        r.font.size = Pt(11.5)
        r.font.color.rgb = SLATE


def _add_kpi(slide, x: float, y: float, w: float, h: float, value: str, label: str, accent: RGBColor = TEAL) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.adjustments[0] = 0.05
    card.fill.solid()
    card.fill.fore_color.rgb = PALE
    card.line.color.rgb = accent
    card.line.width = Pt(1.5)

    tb = slide.shapes.add_textbox(Inches(x + 0.1), Inches(y + 0.1), Inches(w - 0.2), Inches(h - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    p0 = tf.paragraphs[0]
    p0.alignment = PP_ALIGN.CENTER
    r0 = p0.add_run()
    r0.text = value
    r0.font.name = "Calibri"
    r0.font.size = Pt(22)
    r0.font.bold = True
    r0.font.color.rgb = accent

    p1 = tf.add_paragraph()
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = label
    r1.font.name = "Calibri"
    r1.font.size = Pt(10.5)
    r1.font.bold = True
    r1.font.color.rgb = NAVY


def _add_picture_fit(slide, img_path: Path, x: float, y: float, max_w: float, max_h: float) -> None:
    with PILImage.open(img_path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    cx = x + (max_w - w) / 2
    cy = y + (max_h - h) / 2
    slide.shapes.add_picture(str(img_path), Inches(cx), Inches(cy), width=Inches(w), height=Inches(h))


def _add_table(slide, x: float, y: float, w: float, h: float, rows: list[list[str]],
               col_widths: list[float] | None = None, font_size: int = 10) -> None:
    tbl_shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(cw)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
            elif r_idx % 2 == 1:
                cell.fill.fore_color.rgb = WHITE
            else:
                cell.fill.fore_color.rgb = LIGHT
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            if r_idx == 0:
                r.font.bold = True
                r.font.color.rgb = WHITE
            else:
                r.font.color.rgb = SLATE


def build_presentation(out_path: Path = PRESENTATION_DIR / "phishing_detection_presentation.pptx") -> Path:
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    t1 = results["track1_legacy"]
    t2 = results["track2_modern"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    _add_bg(s1, NAVY)
    band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.32), Inches(7.5))
    band.fill.solid()
    band.fill.fore_color.rgb = TEAL
    band.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.85), Inches(0.55), Inches(11.8), Inches(3.7))
    tf = tb.text_frame
    tf.word_wrap = True
    for txt, sz, bold, col, sp in [
        (UNIVERSITY_NAME.upper(), 16, True, RGBColor(163, 228, 215), 2),
        (f"{DEPARTMENT_NAME}  |  {UNIVERSITY_LOCATION}", 12, False, RGBColor(210, 224, 238), 10),
        (f"{CLASS_NAME}  •  Final Research Project Presentation ({ACADEMIC_YEAR})", 12.5, True, ORANGE, 16),
        (PROJECT_TITLE, 26, True, WHITE, 10),
        (PROJECT_SUBTITLE, 14, False, RGBColor(203, 213, 225), 0),
    ]:
        p = tf.paragraphs[0] if txt == UNIVERSITY_NAME.upper() else tf.add_paragraph()
        p.space_after = Pt(sp)
        r = p.add_run()
        r.text = txt
        r.font.name = "Calibri"
        r.font.size = Pt(sz)
        r.font.bold = bold
        r.font.color.rgb = col

    _add_card(
        s1, 0.85, 4.55, 5.65, 2.25,
        "Presented By (Research Team)",
        [f"{m['sr']}. {m['name']} (PRN: {m['prn']})" for m in TEAM_MEMBERS] + [f"Submission: {REPORT_DATE}"],
        fill_color=RGBColor(31, 64, 98), border_color=TEAL, title_color=RGBColor(163, 228, 215),
    )
    # Recolor text in dark cover cards
    for sh in [s1.shapes[-1]]:
        pass
    _add_card(
        s1, 6.85, 4.55, 5.65, 2.25,
        "Under the Guidance of",
        GUIDES + [DEPARTMENT_NAME, UNIVERSITY_NAME],
        fill_color=RGBColor(31, 64, 98), border_color=ORANGE, title_color=ORANGE,
    )
    for shape in list(s1.shapes)[-2:]:
        for p in shape.text_frame.paragraphs[1:]:
            for r in p.runs:
                r.font.color.rgb = WHITE
    _add_notes(s1, "Welcome everyone. Today our MCA 2nd Year (3rd Sem) team—Deepali Goyal, Abhi Kamboj, and Jay Chavan—presents our research under the guidance of Dr. Sathish Bhalshankar and Dr. Yashwant Waykar.")

    # Slide 2: Agenda & Presenter Ownership
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, "Agenda & Team Presentation Roadmap", "Overview", 2)
    _add_card(s2, 0.6, 1.35, 3.8, 5.3, "Part 1: Deepali Goyal", [
        "Threat landscape & modern evasion",
        "Critical audit of 2012/2015 legacy study",
        "Literature gap (2012–2025)",
        "Dual-track architecture & dataset curation",
        "Domain-grouped leakage prevention",
    ], border_color=BLUE, title_color=BLUE)
    _add_card(s2, 4.75, 1.35, 3.8, 5.3, "Part 2: Abhi Kamboj", [
        "28 pre-fetch lexical & entropy URL features",
        "Character (3–5)-gram TF-IDF modeling",
        "Track 1: 8-model benchmark + McNemar test",
        "Track 2: XGBoost, LightGBM, CatBoost & Hybrid Stack",
        "Held-out ROC, PR & confusion matrices",
    ], border_color=TEAL, title_color=TEAL)
    _add_card(s2, 8.9, 1.35, 3.8, 5.3, "Part 3: Jay Chavan", [
        "Explainable AI (SHAP global & local)",
        "Probability calibration (Brier & ECE)",
        "Bayesian prevalence-shift modeling (50% → 0.1%)",
        "Live zero-fetch CLI URL predictor demo",
        "Conclusions, limitations & future scope",
    ], border_color=ORANGE, title_color=ORANGE)
    _add_notes(s2, "Slide 2 outlines how each team member covers an end-to-end phase: data auditing and domain leakage (Deepali), feature engineering and ensembles (Abhi), and explainability, calibration, and deployment (Jay).")

    # Slide 3: Problem Statement & Modern Threat Shift
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, "Problem Statement: Why Phishing Detection Needs Modernization", "Motivation", 3)
    _add_card(s3, 0.6, 1.3, 5.9, 5.45, "The 2024–2026 Phishing Threat Reality", [
        "Attackers host short-lived phishing kits on trusted cloud domains (web.app, firebaseapp.com, repl.co, workers.dev).",
        "Valid TLS/HTTPS certificates are trivial to obtain; legacy SSL rules lose discriminative power.",
        "Static blocklists lag behind automated domain/subdomain rotation and IDN homoglyph spoofing.",
        "Gateway security filters need pre-fetch URL scoring in milliseconds—before loading malicious HTML/JS.",
    ], border_color=ORANGE, title_color=ORANGE)
    _add_card(s3, 6.8, 1.3, 5.9, 5.45, "Why Legacy Academic Baselines Fall Short", [
        "Old tutorials train unseeded Decision Trees on 2012 discretized UCI #327 features without raw URLs.",
        "Accuracy-only evaluation hides false-positive burden and class-imbalance shift.",
        "Exact row duplicates and shared domains across train/test artificially inflate reported accuracy.",
        "Black-box scores without SHAP explanations hinder SOC analyst triage.",
    ], border_color=NAVY, title_color=NAVY)
    _add_notes(s3, "Deepali: Highlight how PhiUSIIL reveals thousands of phishing URLs hosted on legitimate cloud platforms like firebaseapp.com and web.app—making pre-fetch lexical + subword analysis critical.")

    # Slide 4: Critical Audit of Legacy UCI #327
    s4 = prs.slides.add_slide(blank)
    _add_header(s4, "Track 1 Audit: Legacy Tutorial & Dataset Fragility (UCI #327)", "Data Audit", 4)
    t1a = t1["audit"]
    _add_kpi(s4, 0.6, 1.25, 2.8, 1.25, f"{t1a['raw_rows']:,}", "Raw Dataset Rows (vs 2,456 in README)", NAVY)
    _add_kpi(s4, 3.7, 1.25, 2.8, 1.25, f"{t1a['exact_duplicate_rows']:,} (47.1%)", "Exact Duplicate Rows Removed", ORANGE)
    _add_kpi(s4, 6.8, 1.25, 2.8, 1.25, f"{t1a['conflicting_feature_patterns']}", "Conflicting Label Vectors", BLUE)
    _add_kpi(s4, 9.9, 1.25, 2.8, 1.25, f"{t1a['unique_rows']:,}", "Clean Unique Rows Retained", TEAL)

    repro_rows = [
        ["Protocol Interpretation", "Test Rows", "Accuracy", "Precision", "Recall", "F1", "MCC"],
        ["Source actual slice ([2000:])", "9,055", f"{t1['source_current_behavior']['accuracy']:.4f}",
         f"{t1['source_current_behavior']['precision']:.4f}", f"{t1['source_current_behavior']['recall']:.4f}",
         f"{t1['source_current_behavior']['f1']:.4f}", f"{t1['source_current_behavior']['mcc']:.4f}"],
        ["README slice ([2000:2456])", "456", f"{t1['source_readme_interpretation']['accuracy']:.4f}",
         f"{t1['source_readme_interpretation']['precision']:.4f}", f"{t1['source_readme_interpretation']['recall']:.4f}",
         f"{t1['source_readme_interpretation']['f1']:.4f}", f"{t1['source_readme_interpretation']['mcc']:.4f}"],
    ]
    _add_table(s4, 0.6, 2.8, 12.1, 1.6, repro_rows, [3.5, 1.3, 1.46, 1.46, 1.46, 1.46, 1.46], font_size=11)

    _add_card(s4, 0.6, 4.7, 12.1, 2.1, "Key Reproducibility Takeaways", [
        "Original Python 2 script fails under Python 3, sets no random seed, and contains an internal 2,456 vs 11,055 row mismatch.",
        "Nearly half the dataset (47.1%) consists of exact duplicates, causing direct train-test leakage in naive splits.",
        "64 identical feature vectors carry opposing labels (-1 and 1), proving the 30 coarse codes lack resolution without raw URLs.",
    ], border_color=BLUE)
    _add_notes(s4, "Deepali: Present the two contradictory reproductions (90.51% vs 96.27%) and explain why removing 5,206 duplicates is essential before benchmarking.")

    # Slide 5: Literature Review
    s5 = prs.slides.add_slide(blank)
    _add_header(s5, "Literature Survey (2012–2025) & Identified Research Gaps", "Related Work", 5)
    lit_tbl = [
        ["Study / Year", "Benchmark & Methods", "Strengths", "Limitations Addressed Here"],
        ["Mohammad et al. (2012)", "UCI #327 (30 rule features)", "Established standard benchmark features.", "No raw URLs, no timestamps, 47.1% duplicates."],
        ["Papernot (2015)", "UCI #327 Decision Tree", "Simple reproducible classroom baseline.", "Python 2 only, row-order leakage, accuracy-only."],
        ["Maneriker et al. (2021)", "URLTran (BERT/RoBERTa)", "86.8% TPR @ 0.01% FPR on sequences.", "Heavy GPU inference; lacks SHAP per-feature rules."],
        ["Prasad & Chandra (2024)", "PhiUSIIL UCI #967 (235k URLs)", "Modern URL + DOM profile dataset.", "Post-fetch DOM features risk crawl dependency."],
        ["Proposed Study (2026)", "Dual-Track GBDT + Char-Ngram + SHAP", "Zero-fetch URL features + domain grouping.", "Combines XAI, ECE calibration & prevalence shift."],
    ]
    _add_table(s5, 0.6, 1.35, 12.1, 5.2, lit_tbl, [2.3, 2.7, 3.4, 3.7], font_size=11)
    _add_notes(s5, "Deepali: Connect classic 2012 feature rules with 2021 transformer research (URLTran) and 2024 PhiUSIIL, motivating our pre-fetch hybrid design.")

    # Slide 6: System Architecture
    s6 = prs.slides.add_slide(blank)
    _add_header(s6, "Proposed Dual-Track Explainable Detection Architecture", "Methodology", 6)
    _add_picture_fit(s6, FIGURES_DIR / "fig0_system_architecture.png", 0.45, 1.15, 12.43, 5.75)
    _add_notes(s6, "Deepali/Abhi transition: Walk through Track 1 (left-top) vs Track 2 (left-bottom) converging into SHAP, Calibration, Prevalence Shift, and the Live CLI Predictor.")

    # Slide 7: Dataset Comparison
    s7 = prs.slides.add_slide(blank)
    _add_header(s7, "Dataset Curation: Legacy UCI #327 vs. Modern PhiUSIIL #967", "Datasets", 7)
    _add_picture_fit(s7, FIGURES_DIR / "fig1_dataset_audit.png", 0.55, 1.15, 12.2, 4.15)
    t2a = t2["audit"]
    _add_kpi(s7, 0.6, 5.45, 2.8, 1.35, f"{t2a['unique_urls']:,}", "Unique 2024 URLs (PhiUSIIL)", TEAL)
    _add_kpi(s7, 3.7, 5.45, 2.8, 1.35, f"{t2a['unique_registered_domains']:,}", "Unique Registered Domains", BLUE)
    _add_kpi(s7, 6.8, 5.45, 2.8, 1.35, f"{t2a['cross_split_domain_overlap']}", "Cross-Split Domain Overlap", NAVY)
    _add_kpi(s7, 9.9, 5.45, 2.8, 1.35, f"{t2a['lexical_feature_count']}", "Pre-Fetch Lexical Features", ORANGE)
    _add_notes(s7, "Deepali/Abhi: Emphasize zero cross-split domain overlap via GroupShuffleSplit and StratifiedGroupKFold so the model cannot memorize domains.")

    # Slide 8: Feature Engineering
    s8 = prs.slides.add_slide(blank)
    _add_header(s8, "Pre-Fetch Feature Engineering & Character N-Gram Representation", "Feature Pipeline", 8)
    _add_card(s8, 0.6, 1.3, 6.0, 5.45, "28 Deterministic URL Features (src/url_features.py)", [
        "Length & Composition: URL/host/path/query lengths, dots, hyphens, underscores, slashes, digit & letter ratios.",
        "Information Theory: URL & hostname Shannon entropy + CharContinuationRate (detects DGA/random strings).",
        "Deception Indicators: IPv4/IPv6 hosts, Punycode (xn--), @ redirects, non-standard ports, URL shorteners.",
        "Semantic & TLD Signals: 20 phishing-lure tokens, high-abuse TLDs, and brand-impersonation mismatch.",
        "Zero external network fetches: safe and sub-millisecond at gateway inference time.",
    ], border_color=TEAL, title_color=TEAL)
    _add_card(s8, 6.85, 1.3, 5.85, 5.45, "Character (3–5)-gram Subword & OOF Fusion", [
        "TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5), max_features=30,000, sublinear_tf=True).",
        "Captures deceptive subword patterns (e.g., paypa1, login-verify, .firebaseapp.com) without manual regexes.",
        "3-fold StratifiedGroupKFold Out-Of-Fold (OOF) predictions combine XGBoost, LightGBM, CatBoost, and Char-Ngram LR.",
        "Meta logistic regression calibrates probabilities across heterogeneous structural + sequential signals.",
    ], border_color=BLUE, title_color=BLUE)
    _add_notes(s8, "Abhi: Explain why combining handcrafted lexical/entropy signals with subword character n-grams captures both global structure and brand-spoofing strings.")

    # Slide 9: Track 1 Results
    s9 = prs.slides.add_slide(blank)
    _add_header(s9, "Track 1 Results: Legacy vs. Modern Models on UCI #327", "Experiments", 9)
    _add_picture_fit(s9, FIGURES_DIR / "fig2_track1_model_comparison.png", 0.45, 1.2, 6.5, 5.5)
    t1_sorted = sorted(t1["test_results"].items(), key=lambda kv: kv[1]["f1"], reverse=True)
    t1_rows = [["Model", "Acc", "F1", "MCC", "AUC"]] + [
        [m, f"{v['accuracy']:.3f}", f"{v['f1']:.3f}", f"{v['mcc']:.3f}", f"{v['roc_auc']:.3f}"]
        for m, v in t1_sorted
    ]
    _add_table(s9, 7.1, 1.3, 5.7, 4.15, t1_rows, [2.3, 0.85, 0.85, 0.85, 0.85], font_size=10)
    mc1 = t1["mcnemar_dt_vs_xgb"]
    _add_card(s9, 7.1, 5.6, 5.7, 1.25, "Statistical Validation (McNemar Test)", [
        f"Decision Tree vs. XGBoost: chi2 = {mc1['statistic']:.2f}, p = {mc1['p_value']:.4g}.",
        "Modern ensembles consistently outperform legacy single-tree & linear baselines.",
    ], border_color=NAVY)
    _add_notes(s9, "Abhi: Review Track 1 results across all 8 models after removing 5,206 duplicates, highlighting McNemar statistical significance.")

    # Slide 10: Track 2 Results
    s10 = prs.slides.add_slide(blank)
    _add_header(s10, "Track 2 Results: Domain-Grouped Raw-URL Benchmark (PhiUSIIL)", "Modern Results", 10)
    t2_sorted = sorted(t2["test_results"].items(), key=lambda kv: kv[1]["f1"], reverse=True)
    t2_rows = [["Model (Raw URL Only)", "Acc", "Prec", "Rec", "F1", "MCC", "AUC", "ECE"]] + [
        [m, f"{v['accuracy']:.4f}", f"{v['precision']:.4f}", f"{v['recall']:.4f}",
         f"{v['f1']:.4f}", f"{v['mcc']:.4f}", f"{v['roc_auc']:.4f}", f"{v['ece']:.4f}"]
        for m, v in t2_sorted
    ]
    _add_table(s10, 0.55, 1.35, 12.2, 4.0, t2_rows, [3.2, 1.25, 1.25, 1.25, 1.25, 1.3, 1.35, 1.35], font_size=10.5)
    mc2 = t2["mcnemar_lr_vs_hybrid"]
    hyb = t2["test_results"]["Hybrid Stacking Ensemble"]
    deb_hyb = t2["debiased_test_results"]["Debiased Host Hybrid"]
    _add_card(s10, 0.55, 5.55, 12.2, 1.45, "Track 2A vs. Track 2B Artifact-Controlled Finding", [
        f"Track 2A (Raw URL): Hybrid Ensemble hits {hyb['accuracy']:.2%} accuracy, {hyb['f1']:.4f} F1, {hyb['roc_auc']:.4f} AUC (McNemar p={mc2['p_value']:.2e}).",
        f"Track 2B (De-Biased Hostname): Removing 100% legit https://www.<root> bias yields {deb_hyb['accuracy']:.2%} accuracy ({deb_hyb['f1']:.4f} F1, {deb_hyb['roc_auc']:.4f} AUC)—true structural signal!",
    ], border_color=TEAL, title_color=TEAL)
    _add_notes(s10, "Abhi: Present both Track 2A (99.81% raw URL) and Track 2B (de-biased hostname-only), highlighting how our audit exposed PhiUSIIL's https://www. collection artifact.")

    # Slide 11: ROC, PR & Confusion Matrices
    s11 = prs.slides.add_slide(blank)
    _add_header(s11, "Discrimination Curves & Held-Out Confusion Matrices", "Evaluation", 11)
    _add_picture_fit(s11, FIGURES_DIR / "fig3_track2_roc_pr_curves.png", 0.5, 1.15, 12.3, 3.25)
    _add_picture_fit(s11, FIGURES_DIR / "fig4_track2_confusion_matrices.png", 0.5, 4.45, 12.3, 2.55)
    _add_notes(s11, "Abhi: Point out the ROC/Precision-Recall separation and sharp reduction in both false positives and false negatives in the Hybrid Stacking Ensemble.")

    # Slide 12: SHAP Explainability
    s12 = prs.slides.add_slide(blank)
    _add_header(s12, "Explainable AI (SHAP): Raw-URL Bias vs. De-Biased Host Drivers", "XAI", 12)
    _add_picture_fit(s12, FIGURES_DIR / "fig5_shap_explainability.png", 0.5, 1.18, 12.3, 4.2)
    top3_deb = ", ".join(list(t2["shap_top_debiased_features"].keys())[:4])
    _add_card(s12, 0.55, 5.5, 12.2, 1.4, "What SHAP Revealed About Benchmark vs. Reality", [
        "Left (Track 2A): is_https and num_slashes dominate because 100% of PhiUSIIL legitimate URLs are bare https://www.<domain> homepages.",
        f"Right (Track 2B): Once de-biased, genuine structural drivers govern predictions ({top3_deb}).",
    ], border_color=ORANGE, title_color=ORANGE)
    _add_notes(s12, "Jay: Explain global vs local SHAP values—note both key drivers (is_https, num_slashes, path_length, entropy) and the critical research insight that PhiUSIIL's legitimate URLs skew toward HTTPS root domains, motivating continuous drift monitoring.")

    # Slide 13: Calibration & Prevalence Shift
    s13 = prs.slides.add_slide(blank)
    _add_header(s13, "Deployment Realism: Calibration & Bayesian Prevalence Shift", "Operational Analysis", 13)
    _add_picture_fit(s13, FIGURES_DIR / "fig6_calibration_and_prevalence.png", 0.5, 1.15, 12.3, 3.65)
    ops = t2["operating_points"]
    op_rows = [
        ["Operating Policy", "Threshold", "TPR (Recall)", "FPR", "Prec @ 50%", "Prec @ 1%", "Prec @ 0.1%", "Alerts/10k @0.1%"],
    ]
    for k, lbl in [("default_0.50", "Default (0.50)"), ("fpr_1pct", "1.0% FPR Target"), ("fpr_0.1pct", "0.1% FPR Target")]:
        v = ops[k]
        op_rows.append([
            lbl, f"{v['threshold']:.3f}", f"{v['tpr']:.3%}", f"{v['fpr']:.3%}",
            f"{v['precision_50pct']:.2%}", f"{v['precision_1pct']:.2%}", f"{v['precision_0.1pct']:.2%}",
            f"{v['alerts_per_10k_at_0.1pct']:.1f}",
        ])
    _add_table(s13, 0.55, 4.95, 12.2, 1.9, op_rows, [2.1, 1.2, 1.4, 1.2, 1.45, 1.45, 1.5, 1.9], font_size=10)
    _add_notes(s13, "Jay: Crucial deployment insight—our calibrated Hybrid Ensemble at 0.50 operates at just 0.015% FPR, retaining 87.1% precision even at 0.1% phishing prevalence. Relaxing the threshold to 0.1% or 1.0% FPR cuts real-world precision sharply to 52.0% and 16.9%.")

    # Slide 14: Live Inference CLI Demo
    s14 = prs.slides.add_slide(blank)
    _add_header(s14, "Live Pre-Fetch URL Risk Scoring Demo (src/predict_url.py)", "System Demo", 14)
    _add_card(s14, 0.6, 1.35, 12.1, 1.65, "Example 1 — Legitimate University Portal: https://www.bamu.ac.in/", [
        "De-Biased Host Hybrid strips trailing '/' and 'www.' artifacts, scoring ~5% phishing probability (LIKELY LEGITIMATE).",
        "Raw-URL models without de-biasing falsely flagged the trailing '/' as +7.81 SHAP phishing risk—showing why artifact auditing matters!",
    ], border_color=TEAL, title_color=TEAL)
    _add_card(s14, 0.6, 3.2, 12.1, 1.75, "Example 2 — Deceptive Punycode Brand Impersonation: http://paypal.login.verify-account.xn--p1ai/webscr", [
        "Triggered Deception Flags: punycode_idn, brand_impersonation, suspicious_lure_tokens(4) -> 1.0000 HIGH RISK (Phishing).",
        "Both De-Biased Host GBDTs/Char-Ngram and pre-fetch lexical guardrails catch evasion cleanly without loading the webpage.",
    ], border_color=ORANGE, title_color=ORANGE)
    _add_card(s14, 0.6, 5.15, 12.1, 1.65, "Command-Line Verification During Viva", [
        "Run:  .\\.venv\\Scripts\\python.exe -m src.predict_url \"<any-url>\"",
        "Safe for security demonstrations because URLs are never fetched or opened during feature extraction.",
    ], border_color=NAVY, title_color=NAVY)
    _add_notes(s14, "Jay: Run `python -m src.predict_url` live in the terminal during the viva to demonstrate real-time pre-fetch prediction and SHAP feature drivers.")

    # Slide 15: Conclusion & Future Scope
    s15 = prs.slides.add_slide(blank)
    _add_header(s15, "Conclusions, Scope Boundaries & Future Work", "Conclusion", 15)
    _add_card(s15, 0.6, 1.3, 5.9, 5.45, "Key Research Contributions", [
        "Exposed 47.1% duplicate leakage and version drift in the 2012/2015 baseline (UCI #327).",
        "Built a clean 28-feature pre-fetch URL extractor + Char-Ngram Hybrid Stacking Ensemble on 235k URLs (PhiUSIIL #967).",
        "Enforced zero registered-domain overlap across splits and folds for honest generalization.",
        "Integrated SHAP explanations, ECE calibration, and Bayesian prevalence-shift analysis.",
    ], border_color=TEAL, title_color=TEAL)
    _add_card(s15, 6.8, 1.3, 5.9, 5.45, "Limitations & Future Scope", [
        "Pre-fetch URL models cannot inspect post-redirect page DOM or visual brand logos on compromised clean domains.",
        "Future: fuse lightweight URL transformer embeddings (URLTran/PhishBERT) with passive DNS/WHOIS & certificate age feeds.",
        "Future: add continuous temporal out-of-time monitoring to track attacker evasion drift.",
        "Thank you! Ready for Questions & Live Demonstration.",
    ], border_color=BLUE, title_color=BLUE)
    _add_notes(s15, "Jay: Summarize contributions and honest boundaries, then invite questions from Dr. Sathish Bhalshankar, Dr. Yashwant Waykar, and examiners.")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_path)
    print(f"Wrote presentation PPTX to {out_path}")
    return out_path


if __name__ == "__main__":
    build_presentation()
