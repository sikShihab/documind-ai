
from app.ingestion.chunker import (
    normalize_text,
    detect_heading,
    split_paragraphs,
    split_long_text,
    chunk_text_pages,
)


def test_normalize_text_removes_extra_whitespace():
    assert normalize_text("  Machine   learning\n essentials  ") == "Machine learning essentials"


def test_detect_heading_recognizes_numbered_sections():
    assert detect_heading("2.3 Optimisation") is True


def test_detect_heading_recognizes_chapter_summary():
    assert detect_heading("Chapter Summary") is True


def test_split_paragraphs_preserves_section_heading():
    blocks = split_paragraphs(
        "Introduction to Machine Learning\n\n"
        "2.3 Optimisation\n\n"
        "Gradient descent minimises an objective."
    )

    assert "2.3 Optimisation" in blocks
    assert any("Gradient descent" in block for block in blocks)


def test_split_long_text_respects_maximum_chunk_size():
    text = " ".join(["machine"] * 600)

    chunks = split_long_text(
        text=text,
        page=10,
        section="Test Section",
        start_id=1,
    )

    assert len(chunks) > 1
    assert all(len(chunk["content"].split()) <= 250 for chunk in chunks)


def test_split_long_text_preserves_page_and_section_metadata():
    chunks = split_long_text(
        text="A short example of machine learning.",
        page=12,
        section="2.3 Optimisation",
        start_id=1,
    )

    assert chunks[0]["metadata"]["page"] == 12
    assert chunks[0]["metadata"]["section"] == "2.3 Optimisation"


def test_chunk_text_pages_creates_text_chunks():
    pages = [
        {
            "page": 5,
            "text": (
                "2.3 Optimisation\n\n"
                "Gradient descent is an iterative optimisation method."
            ),
        }
    ]

    chunks = chunk_text_pages(pages)

    assert len(chunks) > 0
    assert all(chunk["metadata"]["type"] == "text" for chunk in chunks)
    assert all(chunk["metadata"]["page"] == 5 for chunk in chunks)
