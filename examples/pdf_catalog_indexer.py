"""
PDF Catalog Indexer & Page Cropper (0-token PDF exploration for AI Factories)
=============================================================================
Requires: pip install pymupdf

Usage:
  1) Build a compact text index of a 50-200 page PDF catalog (0 images sent to AI):
       python pdf_catalog_indexer.py index "catalog.pdf"

  2) Render a single selected page (or crop region) into a compact JPEG for AI inspection:
       python pdf_catalog_indexer.py extract "catalog.pdf" --page 14 --out "./ref" --dpi 160
       python pdf_catalog_indexer.py extract "catalog.pdf" --page 14 --out "./ref" --crop 0.0,0.1,0.5,0.6 --dpi 220
"""

import argparse
import re
from pathlib import Path
import fitz  # PyMuPDF


def cmd_index(pdf_path: Path, max_chars: int):
    doc = fitz.open(str(pdf_path))
    print(f"PDF: {pdf_path.name} | Pages: {len(doc)}")
    print("-" * 72)
    size_re = re.compile(r"\b\d{1,3}(?:[.,]\d+)?\s*[xх×]\s*\d{1,3}(?:[.,]\d+)?\s*(?:cm|см|mm|мм)?", re.I)
    for i, page in enumerate(doc, 1):
        raw = " ".join(page.get_text("text").split())
        sizes = sorted(set(m.group(0).strip() for m in size_re.finditer(raw)))
        imgs = len(page.get_images(full=False))
        snippet = raw[:max_chars]
        sz_str = f" | sizes={','.join(sizes[:4])}" if sizes else ""
        print(f"P{i:03d} [imgs={imgs:2d}]{sz_str}: {snippet}")


def cmd_extract(pdf_path: Path, page_num: int, out_dir: Path, dpi: int, crop: str | None, max_side: int):
    doc = fitz.open(str(pdf_path))
    if page_num < 1 or page_num > len(doc):
        raise ValueError(f"Page {page_num} out of range 1..{len(doc)}")
    page = doc[page_num - 1]
    clip = None
    suffix = ""
    if crop:
        x0, y0, x1, y1 = [float(v.strip()) for v in crop.split(",")]
        r = page.rect
        clip = fitz.Rect(r.width * x0, r.height * y0, r.width * x1, r.height * y1)
        suffix = "_crop"

    pix = page.get_pixmap(dpi=dpi, clip=clip)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{pdf_path.stem}_p{page_num:03d}{suffix}.jpg"

    # Keep file compact for low token usage
    if max(pix.width, pix.height) > max_side:
        scale = max_side / max(pix.width, pix.height)
        mat = fitz.Matrix(scale * dpi / 72.0, scale * dpi / 72.0)
        pix = page.get_pixmap(matrix=mat, clip=clip)

    pix.save(str(out_file), jpg_quality=88)
    print(f"SAVED: {out_file} ({pix.width}x{pix.height}, {out_file.stat().st_size // 1024} KB)")


def main():
    ap = argparse.ArgumentParser(description="Token-saving PDF catalog indexer & page extractor")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="Print compact text index of all pages (0 images)")
    p_idx.add_argument("pdf", type=Path)
    p_idx.add_argument("--max-chars", type=int, default=140)

    p_ext = sub.add_parser("extract", help="Render one page or crop region to a compact JPEG")
    p_ext.add_argument("pdf", type=Path)
    p_ext.add_argument("--page", type=int, required=True, help="1-based page number")
    p_ext.add_argument("--out", type=Path, default=Path("./ref"))
    p_ext.add_argument("--dpi", type=int, default=160)
    p_ext.add_argument("--crop", type=str, default=None, help="Normalized x0,y0,x1,y1 (e.g. 0.0,0.1,0.5,0.6)")
    p_ext.add_argument("--max-side", type=int, default=1280)

    args = ap.parse_args()
    if args.cmd == "index":
        cmd_index(args.pdf, args.max_chars)
    elif args.cmd == "extract":
        cmd_extract(args.pdf, args.page, args.out, args.dpi, args.crop, args.max_side)


if __name__ == "__main__":
    main()
