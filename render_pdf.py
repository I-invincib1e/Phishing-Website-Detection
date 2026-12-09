"""Render PDF pages to PNGs under tmp/pdfs/ for visual layout inspection."""

import argparse
from pathlib import Path
import pymupdf


def render_pdf(pdf_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open(pdf_path)
    stem = pdf_path.stem
    for index, page in enumerate(document):
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
        pixmap.save(out_dir / f"{stem}-{index + 1:02d}.png")
    print(f"Rendered {len(document)} pages from {pdf_path} to {out_dir}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Render PDF pages to PNG")
    parser.add_argument(
        "pdf",
        nargs="?",
        default=str(root / "output" / "pdf" / "phishing_detection_report.pdf"),
        help="Path to PDF file",
    )
    args = parser.parse_args()
    render_pdf(Path(args.pdf), root / "tmp" / "pdfs")
