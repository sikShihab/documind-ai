
import re
from typing import Any


def detect_section(text: str) -> str:
    """
    Detect the most recent numbered section heading
    appearing in the extracted text.
    """
    heading_pattern = re.compile(
        r"^\s*((?:Chapter\s+)?\d+(?:\.\d+)*\.?\s+.+)$",
        re.IGNORECASE | re.MULTILINE,
    )

    matches = list(heading_pattern.finditer(text))

    if matches:
        return matches[-1].group(1).strip()

    return "General"


def split_text_into_paragraphs(text: str) -> list[str]:
    """
    Split extracted PDF text into paragraphs.
    """
    text = text.replace("\r\n", "\n")
    paragraphs = re.split(r"\n\s*\n", text)

    return [
        re.sub(r"\s+", " ", paragraph).strip()
        for paragraph in paragraphs
        if paragraph.strip()
    ]


def chunk_text_pages(
    pages: list[dict],
    max_words: int = 250,
    overlap_words: int = 40,
) -> list[dict]:
    """
    Convert PDF page text into searchable chunks.

    Chunks retain page numbers and section information.
    """
    chunks = []
    current_section = "General"

    for page_data in pages:
        page_number = page_data["page"]
        page_text = page_data["text"]

        if not page_text.strip():
            continue

        paragraphs = split_text_into_paragraphs(page_text)

        for paragraph in paragraphs:
            detected_section = detect_section(paragraph)

            if detected_section != "General":
                current_section = detected_section

            words = paragraph.split()

            if not words:
                continue

            start = 0

            while start < len(words):
                end = min(start + max_words, len(words))
                chunk_words = words[start:end]

                chunks.append({
                    "id": f"text-p{page_number}-{len(chunks) + 1}",
                    "content": " ".join(chunk_words),
                    "metadata": {
                        "type": "text",
                        "page": page_number,
                        "section": current_section,
                        "label": None,
                    },
                })

                if end >= len(words):
                    break

                start = end - overlap_words

    return chunks


def table_to_text(table: dict) -> str:
    """
    Convert a structured table into readable text
    without losing its row and column relationships.
    """
    rows = table.get("rows", [])

    if not rows:
        return ""

    formatted_rows = []

    for row in rows:
        values = [
            str(value).strip() if value is not None else ""
            for value in row
        ]

        formatted_rows.append(" | ".join(values))

    return "\n".join(formatted_rows)


def create_table_chunks(tables: list[dict]) -> list[dict]:
    """
    Keep each complete table together as one chunk.
    """
    chunks = []

    for table in tables:
        content = table_to_text(table)

        if not content.strip():
            continue

        table_id = table.get("id", "unknown")

        chunks.append({
            "id": f"table-{table_id}",
            "content": content,
            "metadata": {
                "type": "table",
                "page": table["page"],
                "section": table.get("section", "General"),
                "label": table_id,
                "row_count": table.get("row_count", 0),
                "column_count": table.get("column_count", 0),
            },
        })

    return chunks


def create_figure_chunks(figures: list[dict]) -> list[dict]:
    """
    Convert figure descriptions into searchable chunks.
    """
    chunks = []

    for figure in figures:
        description = figure.get("description", "").strip()

        if not description:
            continue

        label = figure["label"]

        caption = figure.get("caption", "")

        content = (
            f"Figure {label}\n"
            f"Caption: {caption}\n"
            f"Visual description: {description}"
        )

        chunks.append({
            "id": f"figure-{label}",
            "content": content,
            "metadata": {
                "type": "figure",
                "page": figure["page"],
                "section": figure.get("section", "General"),
                "label": label,
            },
        })

    return chunks


def build_knowledge_base(
    pages: list[dict],
    tables: list[dict],
    figures: list[dict],
) -> list[dict]:
    """
    Combine text, tables, and figures into one
    searchable collection.
    """
    text_chunks = chunk_text_pages(pages)
    table_chunks = create_table_chunks(tables)
    figure_chunks = create_figure_chunks(figures)

    all_chunks = text_chunks + table_chunks + figure_chunks

    print(f"Text chunks: {len(text_chunks)}")
    print(f"Table chunks: {len(table_chunks)}")
    print(f"Figure chunks: {len(figure_chunks)}")
    print(f"Total chunks: {len(all_chunks)}")

    return all_chunks
