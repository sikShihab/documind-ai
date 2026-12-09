
import re

from app.ingestion.formula_extractor import formula_to_text


MAX_WORDS = 250
OVERLAP_WORDS = 40


def normalize_text(text: str) -> str:
    """Normalize whitespace while preserving source wording."""
    return re.sub(r"\s+", " ", text).strip()


def detect_heading(text: str) -> bool:
    """Identify chapter, section and explicitly labelled headings."""
    text = text.strip()

    patterns = [
        r"^CHAPTER\s+[A-Z0-9]+",
        r"^\d+(?:\.\d+)+\s+.+",
        r"^Chapter Summary$",
        r"^Exercises$",
        r"^Worked Example:",
        r"^Definition\s+[A-Z]?\d",
    ]

    return any(
        re.match(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


def split_inline_subheading(line: str) -> tuple[str, str] | None:
    """Separate short inline headings from their explanations."""
    match = re.match(
        r"^([A-Z][A-Za-z\s,&-]{1,35})\.\s+(.+)$",
        line.strip(),
    )

    if not match:
        return None

    heading = match.group(1).strip()
    body = match.group(2).strip()

    if len(heading.split()) > 4:
        return None

    return heading, body


def split_paragraphs(text: str) -> list[str]:
    """Preserve source line boundaries and identify headings."""
    lines = text.replace("\r\n", "\n").split("\n")

    blocks = []
    current_lines = []

    def flush():
        if current_lines:
            content = normalize_text(" ".join(current_lines))

            if content:
                blocks.append(content)

            current_lines.clear()

    for line in lines:
        line = line.strip()

        if not line:
            flush()
            continue

        if detect_heading(line):
            flush()
            blocks.append(normalize_text(line))
            continue

        inline_heading = split_inline_subheading(line)

        if inline_heading:
            flush()
            heading, body = inline_heading

            blocks.append(f"{heading}.")
            blocks.append(normalize_text(body))
            continue

        current_lines.append(line)

    flush()

    return blocks


def make_chunk(
    content: str,
    chunk_id: str,
    page: int,
    section: str,
    chunk_type: str = "text",
    label: str | None = None,
) -> dict:
    """Create a consistently structured knowledge chunk."""
    return {
        "id": chunk_id,
        "content": content.strip(),
        "metadata": {
            "type": chunk_type,
            "page": page,
            "section": section,
            "label": label,
        },
    }


def split_long_text(
    text: str,
    page: int,
    section: str,
    start_id: int,
) -> list[dict]:
    """Split long text into overlapping chunks."""
    words = text.split()

    chunks = []
    start = 0
    index = start_id

    while start < len(words):
        end = min(start + MAX_WORDS, len(words))

        chunks.append(
            make_chunk(
                content=" ".join(words[start:end]),
                chunk_id=f"text-p{page}-{index}",
                page=page,
                section=section,
            )
        )

        index += 1

        if end >= len(words):
            break

        start = end - OVERLAP_WORDS

    return chunks


def chunk_text_pages(pages: list[dict]) -> list[dict]:
    """Create text chunks while preserving headings and worked examples."""
    chunks = []

    current_section = "General"
    index = 1

    for page_data in pages:
        page = page_data["page"]
        paragraphs = split_paragraphs(page_data["text"])

        buffer = []
        paragraph_index = 0

        def flush_buffer():
            nonlocal index

            if not buffer:
                return

            new_chunks = split_long_text(
                text="\n\n".join(buffer),
                page=page,
                section=current_section,
                start_id=index,
            )

            chunks.extend(new_chunks)
            index += len(new_chunks)
            buffer.clear()

        while paragraph_index < len(paragraphs):
            paragraph = paragraphs[paragraph_index]

            if detect_heading(paragraph):
                flush_buffer()
                current_section = paragraph

                # Preserve worked examples as complete units.
                if paragraph.lower().startswith("worked example:"):
                    example_parts = [paragraph]
                    paragraph_index += 1

                    while paragraph_index < len(paragraphs):
                        next_paragraph = paragraphs[paragraph_index]

                        if detect_heading(next_paragraph):
                            break

                        if (
                            next_paragraph.endswith(".")
                            and split_inline_subheading(next_paragraph) is None
                            and len(next_paragraph.split()) <= 5
                        ):
                            break

                        example_parts.append(next_paragraph)
                        paragraph_index += 1

                    chunks.append(
                        make_chunk(
                            content="\n\n".join(example_parts),
                            chunk_id=f"example-p{page}-{index}",
                            page=page,
                            section=current_section,
                            chunk_type="text",
                            label=current_section,
                        )
                    )

                    index += 1
                    continue

                paragraph_index += 1
                continue

            buffer.append(paragraph)
            paragraph_index += 1

        flush_buffer()

    return chunks


def table_to_text(table: dict) -> str:
    """Convert a table into searchable text without dropping rows or columns."""
    rows = table.get("rows", [])

    return "\n".join(
        " | ".join(
            normalize_text(str(cell)) if cell is not None else ""
            for cell in row
        )
        for row in rows
    )



def create_table_chunks(tables: list[dict]) -> list[dict]:
    """Create searchable table chunks with original PDF captions."""
    chunks = []

    for table in tables:
        content = table_to_text(table)

        if not content.strip():
            continue

        table_id = table["id"]
        label = table.get("label")
        caption = table.get("caption")

        # Use the actual PDF caption when available.
        # Otherwise, create a descriptive fallback.
        if caption:
            display_label = label
            searchable_title = f"Table {label}. {caption}"
        else:
            display_label = table_id
            searchable_title = (
                f"Appendix table on page {table['page']}"
            )

        content = (
            f"{searchable_title}\n"
            f"Page: {table['page']}\n"
            f"Table contents:\n{content}"
        )

        chunks.append(
            make_chunk(
                content=content,
                chunk_id=f"table-{table_id}",
                page=table["page"],
                section=table.get("section", "General"),
                chunk_type="table",
                label=display_label,
            )
        )

    return chunks



def create_figure_chunks(figures: list[dict]) -> list[dict]:
    """Create searchable chunks from figure descriptions."""
    chunks = []

    for figure in figures:
        description = figure.get("description", "").strip()

        if not description:
            continue

        label = figure["label"]

        content = (
            f"Figure {label}\n"
            f"Caption: {figure.get('caption', '')}\n"
            f"Visual description: {description}"
        )

        chunks.append(
            make_chunk(
                content=content,
                chunk_id=f"figure-{label}",
                page=figure["page"],
                section=figure.get("section", "General"),
                chunk_type="figure",
                label=label,
            )
        )

    return chunks


def create_formula_chunks(formulas: list[dict]) -> list[dict]:
    """Create independently searchable formula chunks."""
    chunks = []

    for formula in formulas:
        content = formula_to_text(formula)

        if not content.strip():
            continue

        chunks.append(
            make_chunk(
                content=content,
                chunk_id=formula["id"],
                page=formula["page"],
                section=formula["section"],
                chunk_type="formula",
                label=formula["label"],
            )
        )

    return chunks


def validate_chunks(chunks: list[dict]) -> None:
    """Check IDs, content and essential metadata."""
    ids = [chunk["id"] for chunk in chunks]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate chunk IDs detected.")

    for chunk in chunks:
        if not chunk.get("content", "").strip():
            raise ValueError(
                f"Empty content in chunk: {chunk.get('id')}"
            )

        metadata = chunk.get("metadata", {})

        if not metadata.get("page"):
            raise ValueError(
                f"Missing page number in chunk: {chunk.get('id')}"
            )

        if not metadata.get("type"):
            raise ValueError(
                f"Missing chunk type in chunk: {chunk.get('id')}"
            )


def build_knowledge_base(
    pages: list[dict],
    tables: list[dict],
    figures: list[dict],
    formulas: list[dict],
) -> list[dict]:
    """Build the complete searchable knowledge base."""

    text_chunks = chunk_text_pages(pages)
    table_chunks = create_table_chunks(tables)
    figure_chunks = create_figure_chunks(figures)
    formula_chunks = create_formula_chunks(formulas)

    chunks = (
        text_chunks
        + table_chunks
        + figure_chunks
        + formula_chunks
    )

    validate_chunks(chunks)

    print("\nKnowledge base created successfully.")
    print(f"Text chunks: {len(text_chunks)}")
    print(f"Table chunks: {len(table_chunks)}")
    print(f"Figure chunks: {len(figure_chunks)}")
    print(f"Formula chunks: {len(formula_chunks)}")
    print(f"Total chunks: {len(chunks)}")

    return chunks
