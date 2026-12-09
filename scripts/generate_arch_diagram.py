"""Render a crisp system architecture diagram for Synopsis, Report, and Slides."""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from src.config import FIGURES_DIR


def _box(ax, x, y, w, h, title, body, fc="#EAF2F8", ec="#17324D", title_color="#17324D"):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.0,rounding_size=0.018",
        facecolor=fc, edgecolor=ec, linewidth=1.6,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2, y + h * 0.68, title,
        ha="center", va="center", fontsize=9.5, fontweight="bold", color=title_color,
    )
    ax.text(
        x + w / 2, y + h * 0.30, body,
        ha="center", va="center", fontsize=7.8, color="#263238", linespacing=1.25,
    )


def _arrow(ax, x1, y1, x2, y2, color="#2F6690"):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6,head_width=3.8",
        color=color, linewidth=1.5, mutation_scale=1.0,
    )
    ax.add_patch(arr)


def generate_architecture_diagram(out_path: Path = FIGURES_DIR / "fig0_system_architecture.png") -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(13.5, 6.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5, 0.955,
        "Proposed Dual-Track Explainable Phishing Website Detection Architecture",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#17324D",
    )

    # Track 1 (Top row)
    _box(ax, 0.02, 0.62, 0.20, 0.22,
         "Track 1: Legacy Dataset",
         "UCI #327 (11,055 rows)\n30 engineered (-1/0/1) rules",
         fc="#F5F7FA", ec="#5D6D7E")
    _box(ax, 0.26, 0.62, 0.22, 0.22,
         "Leakage & Conflict Audit",
         "Remove 5,206 exact duplicates\nFlag 64 conflicting patterns\nStratified 80/20 split (5,849)",
         fc="#EAF2F8", ec="#2F6690")
    _box(ax, 0.52, 0.62, 0.21, 0.22,
         "8-Model Benchmark",
         "LR, DT, RF, HistGB, MLP\nXGBoost, LightGBM, CatBoost\n5-Fold Stratified CV + McNemar",
         fc="#EAF2F8", ec="#2F6690")

    # Track 2 (Bottom row)
    _box(ax, 0.02, 0.14, 0.20, 0.30,
         "Track 2: Modern Corpus",
         "PhiUSIIL UCI #967 (2024)\n235,795 raw URLs\nRemove 425 URL duplicates\nUnified phishing target (1)",
         fc="#E8F6F3", ec="#2A9D8F", title_color="#1B6B63")
    _box(ax, 0.26, 0.14, 0.22, 0.30,
         "Pre-Fetch Feature & Split",
         "GroupShuffleSplit by domain\n(0 cross-split domain overlap)\n28 Raw-URL + 17 De-Biased Host\nFeatures & Char (3-5)-gram TF-IDF",
         fc="#E8F6F3", ec="#2A9D8F", title_color="#1B6B63")
    _box(ax, 0.52, 0.14, 0.21, 0.30,
         "Track 2A & 2B Hybrid Stacks",
         "Domain-grouped 3-fold OOF\n2A: Raw-URL Hybrid Stack\n2B: De-Biased Host Hybrid\n(Artifact-Controlled Evaluation)",
         fc="#E8F6F3", ec="#2A9D8F", title_color="#1B6B63")

    # Right column (Shared Evaluation & Inference)
    _box(ax, 0.77, 0.63, 0.21, 0.21,
         "SHAP Explainability",
         "TreeExplainer Global Summary\nLocal Per-URL Waterfall\nTop Lexical Risk Drivers",
         fc="#FEF5E7", ec="#E76F51", title_color="#B04A30")
    _box(ax, 0.77, 0.37, 0.21, 0.21,
         "Deployment Realism",
         "Brier Score & ECE Calibration\n0.1% / 1% FPR Policies\nBayesian Prevalence Shift",
         fc="#FEF5E7", ec="#E76F51", title_color="#B04A30")
    _box(ax, 0.77, 0.11, 0.21, 0.21,
         "Live Inference CLI",
         "src/predict_url.py\nZero-fetch URL scoring\nRisk Tier + SHAP Reasons",
         fc="#17324D", ec="#17324D", title_color="#FFFFFF")

    # Override body text color on dark box
    ax.texts[-1].set_color("#EAF2F8")

    # Arrows
    _arrow(ax, 0.22, 0.73, 0.26, 0.73)
    _arrow(ax, 0.48, 0.73, 0.52, 0.73)
    _arrow(ax, 0.73, 0.75, 0.77, 0.75)

    _arrow(ax, 0.22, 0.29, 0.26, 0.29)
    _arrow(ax, 0.48, 0.29, 0.52, 0.29)
    _arrow(ax, 0.73, 0.39, 0.77, 0.69)
    _arrow(ax, 0.73, 0.30, 0.77, 0.475)
    _arrow(ax, 0.73, 0.21, 0.77, 0.21)

    plt.tight_layout()
    plt.savefig(out_path, dpi=220, facecolor="white")
    plt.close(fig)
    print(f"Saved architecture diagram to {out_path}")
    return out_path


if __name__ == "__main__":
    generate_architecture_diagram()
