
import ast
import math
import operator
import re


_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _evaluate_node(node):
    """Safely evaluate arithmetic without executing arbitrary Python code."""

    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Only numeric values are allowed.")
        return node.value

    if isinstance(node, ast.BinOp):
        operation = _ALLOWED_OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported arithmetic operator.")

        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)

        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponent is too large.")

        result = operation(left, right)

        if not math.isfinite(result) or abs(result) > 1e12:
            raise ValueError("Calculation result is outside the allowed range.")

        return result

    if isinstance(node, ast.UnaryOp):
        operation = _ALLOWED_OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported unary operator.")

        return operation(_evaluate_node(node.operand))

    raise ValueError("Invalid arithmetic expression.")


def evaluate_expression(expression: str) -> float:
    """Evaluate a numeric expression using a restricted AST."""

    normalized = (
        expression
        .replace("×", "*")
        .replace("−", "-")
        .replace("–", "-")
        .strip()
    )

    try:
        syntax_tree = ast.parse(normalized, mode="eval")
        return _evaluate_node(syntax_tree)

    except (SyntaxError, ZeroDivisionError, OverflowError) as error:
        raise ValueError(
            "Could not evaluate the arithmetic expression."
        ) from error


def calculate_house_price(retrieved_chunks: list[dict]) -> dict | None:
    """Calculate the PDF's house-price example using retrieved evidence."""

    for chunk in retrieved_chunks:
        metadata = chunk.get("metadata", {})

        if metadata.get("label") != "House Price Worked Calculation":
            continue

        content = chunk.get("content", "")

        match = re.search(
            r"Predicted price\s*=\s*(.*?)\s*=\s*[\d,.]+",
            content,
            re.IGNORECASE | re.DOTALL,
        )

        if not match:
            continue

        expression = match.group(1).strip()
        result = evaluate_expression(expression)

        return {
            "expression": expression,
            "result": result,
            "unit": "thousand dollars",
            "chunk": chunk,
        }

    return None
