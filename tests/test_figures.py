
from app.ingestion.chunker import create_figure_chunks


def sample_figure():
    return {
        "label": "7.1.1",
        "caption": "Neural network architecture",
        "description": "A diagram showing interconnected input, hidden, and output layers.",
        "page": 33,
        "section": "7.1 Neural Networks",
    }


def test_figure_chunk_contains_visual_description():
    chunks = create_figure_chunks([sample_figure()])

    assert len(chunks) == 1
    assert "interconnected input" in chunks[0]["content"]


def test_figure_chunk_preserves_caption():
    chunks = create_figure_chunks([sample_figure()])

    assert "Neural network architecture" in chunks[0]["content"]


def test_figure_chunk_has_correct_metadata():
    chunks = create_figure_chunks([sample_figure()])
    metadata = chunks[0]["metadata"]

    assert metadata["type"] == "figure"
    assert metadata["page"] == 33
    assert metadata["section"] == "7.1 Neural Networks"
    assert metadata["label"] == "7.1.1"


def test_figure_chunk_uses_unique_figure_id():
    chunks = create_figure_chunks([sample_figure()])

    assert chunks[0]["id"] == "figure-7.1.1"


def test_figure_without_description_is_skipped():
    figure = sample_figure()
    figure["description"] = ""

    assert create_figure_chunks([figure]) == []
