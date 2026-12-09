
from pathlib import Path
import re

import pymupdf


# These pages contain the table of contents, not data tables.
EXCLUDED_PAGES = {3, 4}

CAPTION_PATTERN = re.compile(
    r"\bTable\s+([A-Z]?\d+(?:\.\d+)+)\s*[.:]?\s*(.*)",
    re.IGNORECASE,
)


def extract_table_caption(page, table_bbox):
    """Find a table caption immediately above the detected table."""

    table_top = table_bbox[1]
    candidates = []

    for block in page.get_text("blocks"):
        x0, y0, x1, y1, text = block[:5]

        if y1 > table_top:
            continue

        # Only inspect text reasonably close to the table.
        if table_top - y1 > 55:
            continue

        match = CAPTION_PATTERN.search(text)

        if match:
            candidates.append({
                "distance": table_top - y1,
                "label": match.group(1),
                "caption": match.group(2).strip(),
            })

    if not candidates:
        return None, None

    closest = min(candidates, key=lambda item: item["distance"])

    return closest["label"], closest["caption"]


def extract_pdf_tables(pdf_path: Path) -> list[dict]:
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    extracted_tables = []

    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):

            if page_number in EXCLUDED_PAGES:
                continue

            detected_tables = page.find_tables()

            for table_number, table in enumerate(
                detected_tables.tables, start=1
            ):
                raw_rows = table.extract()

                if not raw_rows:
                    continue

                rows = [
                    [
                        str(cell).strip() if cell is not None else ""
                        for cell in row
                    ]
                    for row in raw_rows
                ]

                if not any(any(cell for cell in row) for row in rows):
                    continue

                label, caption = extract_table_caption(
                    page, table.bbox
                )

                extracted_tables.append({
                    "id": f"table_p{page_number}_{table_number}",
                    "page": page_number,
                    "table_number": table_number,
                    "label": label,
                    "caption": caption,
                    "rows": rows,
                    "row_count": len(rows),
                    "column_count": max(
                        (len(row) for row in rows),
                        default=0,
                    ),
                    "bbox": list(table.bbox),
                    "type": "table",
                })

    return extracted_tables
