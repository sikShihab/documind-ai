
from pathlib import Path

import pymupdf


def extract_pdf_text(pdf_path: Path) -> list[dict]:
    """
    Extract text from every page of a PDF.

    Returns one record per page, preserving the PDF page number.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    pages = []

    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()

            pages.append({
                "page": page_number,
                "text": text,
            })

    return pages
