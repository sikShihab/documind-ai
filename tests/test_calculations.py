
import pytest

from app.services.calculator import (
    evaluate_expression,
    calculate_house_price,
)


def test_basic_arithmetic():
    assert evaluate_expression("10 + 5 * 2") == 20


def test_expression_with_parentheses():
    assert evaluate_expression("(40 + 210) - 30") == 220


def test_expression_with_pdf_math_symbols():
    result = evaluate_expression("40 + (2.1 × 100) − (1.5 × 20)")
    assert result == pytest.approx(220.0)


def test_division_by_zero_is_rejected():
    with pytest.raises(ValueError):
        evaluate_expression("10 / 0")


def test_unsafe_python_expression_is_rejected():
    with pytest.raises(ValueError):
        evaluate_expression("__import__('os').system('echo unsafe')")


def test_house_price_calculation_from_retrieved_chunk():
    chunks = [
        {
            "content": (
                "Predicted price = 40 + (2.1 × 100) "
                "− (1.5 × 20) = 220 thousand dollars"
            ),
            "metadata": {
                "label": "House Price Worked Calculation",
                "page": 16,
                "type": "formula",
            },
        }
    ]

    result = calculate_house_price(chunks)

    assert result is not None
    assert result["result"] == pytest.approx(220.0)
    assert result["unit"] == "thousand dollars"
    assert result["chunk"] == chunks[0]


def test_house_price_returns_none_without_matching_evidence():
    chunks = [
        {
            "content": "Gradient descent update rule",
            "metadata": {"label": "Gradient Descent Update"},
        }
    ]

    assert calculate_house_price(chunks) is None
