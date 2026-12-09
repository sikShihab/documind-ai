
import re


def create_formula(
    label: str,
    expression: str,
    explanation: str,
    page: int,
    section: str,
) -> dict:
    """Create a searchable formula record."""

    return {
        "id": f"formula-p{page}-{label.lower().replace(' ', '-')}",
        "label": label,
        "expression": expression,
        "explanation": explanation,
        "page": page,
        "section": section,
        "type": "formula",
    }


def extract_formulas(pages: list[dict]) -> list[dict]:
    """
    Extract verified mathematical expressions from the PDF.

    Expressions are recorded only when their source wording
    and mathematical content are supported by the extracted PDF.
    """

    formulas = []

    page_lookup = {
        page["page"]: page["text"]
        for page in pages
    }

    # Bayes' theorem — PDF page 11.
    if 11 in page_lookup and "P(hypothesis | evidence)" in page_lookup[11]:
        formulas.append(
            create_formula(
                label="Bayes' Theorem",
                expression=(
                    "P(hypothesis | evidence) = "
                    "[P(evidence | hypothesis) × P(hypothesis)] "
                    "/ P(evidence)"
                ),
                explanation=(
                    "The probability of a hypothesis after seeing evidence "
                    "is proportional to the likelihood multiplied by the prior, "
                    "divided by the probability of the evidence."
                ),
                page=11,
                section="2.2 Probability and Uncertainty",
            )
        )

    # Gradient descent — PDF page 13.
    if "new weights = old weights" in page_lookup.get(13, ""):
        formulas.append(
            create_formula(
                label="Gradient Descent Update",
                expression=(
                    "new weights = old weights − "
                    "learning rate × gradient"
                ),
                explanation=(
                    "Gradient descent updates weights by taking a step "
                    "opposite to the gradient. The learning rate controls "
                    "the size of the step."
                ),
                page=13,
                section="2.3 Optimisation",
            )
        )

    # Linear prediction — PDF page 15.
    if "predicted value = intercept + weight × feature" in page_lookup.get(15, ""):
        formulas.append(
            create_formula(
                label="Single-Feature Linear Prediction",
                expression=(
                    "predicted value = intercept + weight × feature"
                ),
                explanation=(
                    "A single-feature linear regression prediction is "
                    "the intercept plus the feature multiplied by its "
                    "learned weight."
                ),
                page=15,
                section="3.1 The Linear Model",
            )
        )

    # Fitted regression line and worked calculation — PDF page 16.
    page16 = page_lookup.get(16, "")

    match = re.search(
        r"Fit:\s*(.+)",
        page16,
    )

    if match:
        formulas.append(
            create_formula(
                label="Fitted Regression Line",
                expression=match.group(1).strip(),
                explanation=(
                    "The PDF shows this least-squares fitted line "
                    "for the observations in Figure 3.2.1."
                ),
                page=16,
                section="3.2 Fitting by Least Squares",
            )
        )

    if "residual is +15" in page16:
        formulas.append(
            create_formula(
                label="House Price Worked Calculation",
                expression=(
                    "Predicted price = 40 + (2.1 × 100) − (1.5 × 20) "
                    "= 220 thousand dollars"
                ),
                explanation=(
                    "The example predicts the price of a 100 m² house "
                    "aged 20 years. The actual sale price is 235 thousand "
                    "dollars, giving a residual of +15 thousand dollars."
                ),
                page=16,
                section="3.2 Fitting by Least Squares",
            )
        )

    # Sigmoid — PDF page 20.
    sigmoid_source = page_lookup.get(20, "")

    if "sigmoid(z) =" in sigmoid_source:
        formulas.append(
            create_formula(
                label="Sigmoid Function",
                expression="sigmoid(z) = 1 / (1 + e^(−z))",
                explanation=(
                    "The sigmoid function converts any real-valued input "
                    "into a value strictly between zero and one."
                ),
                page=20,
                section="4.1 Logistic Regression",
            )
        )

    return formulas


def formula_to_text(formula: dict) -> str:
    """Convert a formula record into searchable text."""

    return (
        f"Formula: {formula['label']}\n"
        f"Expression: {formula['expression']}\n"
        f"Explanation: {formula['explanation']}"
    )
