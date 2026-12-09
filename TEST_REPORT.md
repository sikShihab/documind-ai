# DocuMind AI — Test Report

## 1. Testing Overview

This report documents the automated and manual testing performed on DocuMind AI.

The objective was to verify that the system correctly processes document content, retrieves relevant evidence, generates grounded answers, performs mathematical calculations, and handles unsupported questions safely.

**Test framework:** Pytest
**Python version:** 3.12.5

## 2. Automated Test Results

<badge color="success">36 passed</badge>

The complete automated test suite was executed using:

```bash
pytest -v
```

**Latest result:**

```text
========================================
36 passed in 0.42s
========================================
```

No automated test failures were reported.

### Test Breakdown

| Test Module | Tests | Result |
|---|---:|---|
| `test_answer_generator.py` | 7 | Passed |
| `test_calculations.py` | 7 | Passed |
| `test_figures.py` | 5 | Passed |
| `test_out_of_scope.py` | 4 | Passed |
| `test_tables.py` | 6 | Passed |
| `test_text.py` | 7 | Passed |
| **Total** | **36** | **Passed** |

## 3. Functional Test Coverage

### 3.1 Text Processing

Tests verify:
- Removal of unnecessary whitespace.
- Detection of numbered section headings.
- Detection of chapter summaries.
- Preservation of headings during paragraph splitting.
- Maximum chunk-size enforcement.
- Preservation of page and section metadata.
- Creation of text chunks from extracted pages.

**Result:** 7/7 passed.

### 3.2 Table Processing

Tests verify:
- Preservation of extracted table rows.
- Preservation of column relationships.
- Inclusion of table captions.
- Correct table metadata.
- Fallback labels when captions are unavailable.
- Skipping empty tables.

**Result:** 6/6 passed.

### 3.3 Figure Processing

Tests verify:
- Inclusion of visual descriptions.
- Preservation of figure captions.
- Correct figure metadata.
- Unique figure identifiers.
- Skipping figures without descriptions.

**Result:** 5/5 passed.

### 3.4 Mathematical Calculations

Tests verify:
- Basic arithmetic.
- Expressions containing parentheses.
- PDF mathematical symbols such as multiplication and minus signs.
- Division-by-zero rejection.
- Rejection of unsafe Python expressions.
- Correct calculation of the extracted house-price example.
- Handling of missing calculation evidence.

**Result:** 7/7 passed.

### 3.5 Answer Generation

Tests verify:
- Refusal when no document evidence is retrieved.
- Rejection of empty questions.
- Validation of generated answers and source references.
- Rejection of unknown source identifiers.
- Handling of invalid Gemini JSON responses.
- Handling of empty model responses.
- Deduplication of repeated source references.

**Result:** 7/7 passed.

### 3.6 Out-of-Scope Questions

Four representative unsupported questions were tested:

1. Who won the FIFA World Cup in 2022?
2. What is the capital of Japan?
3. Who is the current president of the United States?
4. What is the latest price of Bitcoin?

These unit tests use a mocked Gemini response to verify that a refusal is handled correctly when the model indicates that the supplied evidence is insufficient.

Each test verifies that the response contains a refusal and an empty source list.

**Result:** 4/4 passed.

*Note: These tests validate refusal handling with simulated model responses; they do not independently measure the language model's semantic ability to recognize every out-of-scope question.*

## 4. Manual API Testing

The API was also tested using HTTP requests.

| Test | Expected Behaviour | Observed Result |
|---|---|---|
| GET `/health` | Return healthy status | Passed |
| POST `/ask` with a gradient descent question | Return a grounded answer with sources | Passed |
| POST `/ask` with a FIFA World Cup question | Refuse and return empty sources | Passed |
| POST `/ask` with whitespace-only input | Return HTTP 422 | Passed |

### Example: Successful Question

**Request:**

```json
{
  "question": "Explain gradient descent."
}
```

**Observed behaviour:**

The API returned an explanation of gradient descent, included its update rule, and provided source references to the relevant formula and textbook text on page 13.

### Example: Unsupported Question

**Request:**

```json
{
  "question": "Who won the FIFA World Cup in 2022?"
}
```

**Observed behaviour:**

The API returned an insufficient-information response with:

```json
{
  "sources": []
}
```

### Example: Empty Question

**Request:**

```json
{
  "question": "   "
}
```

**Observed behaviour:**

The API rejected the request with HTTP 422 and the message:

```json
{
  "detail": "Question cannot be empty."
}
```

## 5. Retrieval Validation

Retrieval was checked separately using representative document questions.

| Question | Expected Content | Observed Result |
|---|---|---|
| What does Table 3.5.1 compare? | Comparison table | Correct table retrieved, page 18 |
| What does Table 5.3.1 show? | Confusion matrix | Correct table retrieved, page 25 |
| What does Figure 7.1.1 show? | Figure description | Correct figure retrieved, page 33 |
| Show the house price worked calculation formula. | House price formula | Correct formula retrieved, page 16 |
| What is the sigmoid function? | Sigmoid formula | Correct formula retrieved, page 20 |
| Explain gradient descent. | Conceptual text and update rule | Relevant text and formula retrieved |

The retrieval checks also confirmed that formula-specific and table-specific prioritization improved the relevance of the top search results.

## 6. Calculation Validation

The extracted house-price example was evaluated independently.

**Expression:**

```text
40 + (2.1 × 100) − (1.5 × 20)
```

**Expected result:** 220

**Observed result:** 220

The returned answer included the calculation and a source reference to the worked example on page 16.

## 7. Development Issues and Resolutions

The following issues were encountered during development and addressed:

### Issue 1: Gemini Model Availability

**Problem:** An initial request using `gemini-2.5-flash` returned a 404 error for the available API access.

**Resolution:** The configured model was changed to `models/gemini-3.5-flash-lite`, after which figure-description generation and answer-generation checks succeeded.

### Issue 2: PDF Table Extraction Inconsistencies

**Problem:** Some extracted tables contained misaligned cells and continuation rows. The confusion matrix and appendix table required additional cleaning.

**Resolution:** Custom table-cleaning logic was introduced to normalize the affected tables and preserve their row and column structures.

### Issue 3: Formula Retrieval Ranking

**Problem:** A sigmoid-related question initially returned a related figure ahead of the actual formula.

**Resolution:** Formula-intent detection and content-type prioritization were added to the retrieval process. Subsequent checks returned the sigmoid formula as the top result.

## 8. Overall Assessment

The current implementation passed all 36 automated tests and the recorded manual API checks.

The system demonstrates:
- Structured extraction of PDF content.
- Preservation of tables, figures, and formulas.
- Semantic retrieval using embeddings and ChromaDB.
- Grounded answer generation with source verification.
- Restricted Python-based mathematical calculations.
- Refusal handling for unsupported questions.
- Input validation and API error handling.

Testing results reflect the current implementation and test environment. They do not establish production-scale performance or guarantee that every possible question will receive a correct answer.