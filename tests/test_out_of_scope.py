
from types import SimpleNamespace

import pytest

from app.services.answer_generator import AnswerGenerator


@pytest.mark.parametrize(
    "question",
    [
        "Who won the FIFA World Cup in 2022?",
        "What is the capital of Japan?",
        "Who is the current president of the United States?",
        "What is the latest price of Bitcoin?",
    ],
)
def test_out_of_scope_question_returns_refusal(question):
    generator = AnswerGenerator.__new__(AnswerGenerator)

    generator.client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kwargs: SimpleNamespace(
                text=(
                    '{"answer": "I couldn\'t find sufficient information '
                    'in the provided document to answer this question.", '
                    '"source_ids": []}'
                )
            )
        )
    )
    generator.model = "test-model"

    irrelevant_chunk = {
        "id": "text-p13-1",
        "content": "Gradient descent minimises an objective function.",
        "metadata": {
            "section": "2.3 Optimisation",
            "page": 13,
            "type": "text",
            "label": None,
        },
    }

    result = generator.generate_answer(
        question,
        [irrelevant_chunk],
    )

    assert "couldn't find sufficient information" in result["answer"]
    assert result["sources"] == []
