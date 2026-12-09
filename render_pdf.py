from pathlib import Path
import pymupdf

root = Path(__file__).resolve().parent
pdf_path = root / "output" / "pdf" / "phishing_detection_report.pdf"
out_dir = root / "tmp" / "pdfs"
out_dir.mkdir(parents=True, exist_ok=True)

document = pymupdf.open(pdf_path)
for index, page in enumerate(document):
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
    pixmap.save(out_dir / f"report-{index + 1:02d}.png")
print(f"Rendered {len(document)} pages to {out_dir}")
