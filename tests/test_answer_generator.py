
from types import SimpleNamespace

import pytest

from app.services.answer_generator import AnswerGenerator


def sample_chunk():
    return {
        "id": "text-p13-1",
        "content": "Gradient descent minimises an objective function.",
        "metadata": {
            "section": "2.3 Optimisation",
            "page": 13,
            "type": "text",
            "label": None,
        },
    }


class FakeModels:
    def __init__(self, response_text):
        self.response_text = response_text

    def generate_content(self, **kwargs):
        return SimpleNamespace(text=self.response_text)


class FakeClient:
    def __init__(self, response_text):
        self.models = FakeModels(response_text)


def make_generator(response_text):
    generator = AnswerGenerator.__new__(AnswerGenerator)
    generator.client = FakeClient(response_text)
    generator.model = "test-model"
    return generator


def test_empty_retrieved_chunks_returns_refusal_without_gemini():
    generator = make_generator("{}")

    result = generator.generate_answer(
        "Explain quantum computing",
        [],
    )

    assert "couldn't find sufficient information" in result["answer"]
    assert result["sources"] == []


def test_empty_question_is_rejected():
    generator = make_generator("{}")

    with pytest.raises(ValueError):
        generator.generate_answer("   ", [sample_chunk()])


def test_valid_gemini_answer_returns_verified_source():
    generator = make_generator(
        '{"answer": "Gradient descent reduces the objective.", '
        '"source_ids": ["text-p13-1"]}'
    )

    result = generator.generate_answer(
        "Explain gradient descent",
        [sample_chunk()],
    )

    assert result["answer"] == "Gradient descent reduces the objective."
    assert result["sources"] == [{
        "section": "2.3 Optimisation",
        "page": 13,
        "type": "text",
        "label": None,
    }]


def test_unknown_source_id_causes_refusal():
    generator = make_generator(
        '{"answer": "Unsupported answer.", '
        '"source_ids": ["fake-source-id"]}'
    )

    result = generator.generate_answer(
        "Explain gradient descent",
        [sample_chunk()],
    )

    assert "couldn't find sufficient information" in result["answer"]
    assert result["sources"] == []


def test_invalid_gemini_json_raises_error():
    generator = make_generator("This is not JSON")

    with pytest.raises(RuntimeError, match="invalid JSON"):
        generator.generate_answer(
            "Explain gradient descent",
            [sample_chunk()],
        )


def test_empty_gemini_response_raises_error():
    generator = make_generator("")

    with pytest.raises(RuntimeError, match="empty response"):
        generator.generate_answer(
            "Explain gradient descent",
            [sample_chunk()],
        )


def test_duplicate_source_ids_are_deduplicated():
    generator = make_generator(
        '{"answer": "Gradient descent minimises an objective.", '
        '"source_ids": ["text-p13-1", "text-p13-1"]}'
    )

    result = generator.generate_answer(
        "Explain gradient descent",
        [sample_chunk()],
    )

    assert len(result["sources"]) == 1
