
from app.ingestion.chunker import table_to_text, create_table_chunks


def sample_table():
    return {
        "id": "3.5.1",
        "label": "3.5.1",
        "caption": "Comparison of regression methods",
        "page": 18,
        "section": "3.5 Regularisation",
        "rows": [
            ["Method", "Penalty", "Description"],
            ["OLS", "None", "Ordinary least squares"],
            ["Ridge", "L2", "Shrinks coefficients"],
            ["Lasso", "L1", "Can eliminate features"],
        ],
    }


def test_table_to_text_preserves_all_rows():
    result = table_to_text(sample_table())

    assert "OLS" in result
    assert "Ridge" in result
    assert "Lasso" in result


def test_table_to_text_preserves_columns():
    result = table_to_text(sample_table())

    assert "Method | Penalty | Description" in result
    assert "Ridge | L2 | Shrinks coefficients" in result


def test_create_table_chunks_preserves_caption():
    chunks = create_table_chunks([sample_table()])

    assert len(chunks) == 1
    assert "Comparison of regression methods" in chunks[0]["content"]


def test_table_chunk_has_correct_metadata():
    chunks = create_table_chunks([sample_table()])
    metadata = chunks[0]["metadata"]

    assert metadata["type"] == "table"
    assert metadata["page"] == 18
    assert metadata["section"] == "3.5 Regularisation"
    assert metadata["label"] == "3.5.1"


def test_table_without_caption_gets_fallback_title():
    table = sample_table()
    table["caption"] = None
    table["label"] = None

    chunks = create_table_chunks([table])

    assert "Appendix table on page 18" in chunks[0]["content"]
    assert chunks[0]["metadata"]["label"] == "3.5.1"


def test_empty_table_is_skipped():
    table = sample_table()
    table["rows"] = []

    assert create_table_chunks([table]) == []
