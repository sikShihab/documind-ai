
from pathlib import Path
import re

import pymupdf


CAPTION_PATTERN = re.compile(
    r"^Figure\s+([A-Z]?\d+(?:\.\d+)+)\.(?!\d)"
)


def _get_drawing_clusters(page):
    """Group nearby vector drawings by their vertical position."""
    drawings = []

    for drawing in page.get_drawings():
        rect = drawing.get("rect")

        if rect is None:
            continue

        if rect.width <= 1 or rect.height <= 1:
            continue

        if rect.y1 <= 45:
            continue

        drawings.append(rect)

    drawings.sort(key=lambda rect: rect.y0)

    clusters = []

    for rect in drawings:
        if not clusters or rect.y0 > clusters[-1]["bottom"] + 12:
            clusters.append({
                "top": rect.y0,
                "bottom": rect.y1,
                "rects": [rect],
            })
        else:
            cluster = clusters[-1]
            cluster["bottom"] = max(cluster["bottom"], rect.y1)
            cluster["rects"].append(rect)

    return clusters


def extract_pdf_figures(
    pdf_path: Path,
    output_dir: Path,
) -> list[dict]:
    """
    Extract vector-based figures by locating their captions
    and rendering the corresponding drawing regions.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    output_dir.mkdir(parents=True, exist_ok=True)

    extracted_figures = []

    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):

            clusters = _get_drawing_clusters(page)

            text_dict = page.get_text("dict")

            for block in text_dict["blocks"]:
                if block.get("type") != 0:
                    continue

                for line in block.get("lines", []):
                    caption = "".join(
                        span["text"]
                        for span in line["spans"]
                    ).strip()

                    match = CAPTION_PATTERN.match(caption)

                    if not match:
                        continue

                    label = match.group(1)
                    caption_bbox = pymupdf.Rect(block["bbox"])
                    caption_y = caption_bbox.y0

                    # Find the closest drawing group above the caption.
                    eligible = [
                        cluster
                        for cluster in clusters
                        if (
                            cluster["bottom"] <= caption_y + 1
                            and cluster["bottom"] >= caption_y - 240
                            and len(cluster["rects"]) >= 3
                        )
                    ]

                    if not eligible:
                        print(
                            f"Warning: Could not locate "
                            f"Figure {label} on page {page_number}"
                        )
                        continue

                    cluster = max(
                        eligible,
                        key=lambda item: item["bottom"],
                    )

                    rects = cluster["rects"]

                    # Include the full drawing and its caption.
                    x0 = min(
                        min(rect.x0 for rect in rects) - 5,
                        caption_bbox.x0 - 4,
                    )
                    y0 = max(42, cluster["top"] - 5)

                    x1 = max(
                        max(rect.x1 for rect in rects) + 5,
                        caption_bbox.x1 + 4,
                    )
                    y1 = max(
                        cluster["bottom"] + 5,
                        caption_bbox.y1 + 3,
                    )

                    crop = pymupdf.Rect(
                        max(0, x0),
                        y0,
                        min(page.rect.width, x1),
                        min(page.rect.height, y1),
                    )

                    safe_label = label.replace(".", "_")
                    image_path = (
                        output_dir
                        / f"figure_{safe_label}_p{page_number}.png"
                    )

                    pixmap = page.get_pixmap(
                        matrix=pymupdf.Matrix(2, 2),
                        clip=crop,
                        alpha=False,
                    )

                    pixmap.save(image_path)

                    extracted_figures.append({
                        "id": f"figure_{safe_label}",
                        "label": label,
                        "page": page_number,
                        "caption_text": caption,
                        "image_path": str(image_path),
                        "bbox": list(crop),
                        "type": "figure",
                    })

    return extracted_figures
