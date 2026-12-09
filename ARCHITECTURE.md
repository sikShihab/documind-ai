# DocuMind AI — System Architecture

## 1. Overview

DocuMind AI is a document question-answering system that uses Retrieval-Augmented Generation (RAG) to answer questions about a provided PDF textbook.

The system processes the PDF into structured, searchable content, retrieves relevant evidence for each question, and uses Google Gemini to generate a grounded response with source references.

The architecture consists of five main stages:

1. PDF ingestion and content extraction.
2. Content cleaning and intelligent chunking.
3. Embedding generation and vector storage.
4. Evidence retrieval and answer generation.
5. API response and source verification.

## 2. High-Level Architecture

```text
                  USER
                    |
                    v
             FastAPI Application
                    |
                    v
               POST /ask
                    |
                    v
             Question Validation
                    |
                    v
             Vector Store Search
                    |
                    v
          Relevant Evidence Retrieval
                    |
                    v
          Answer Generation (Gemini)
                    |
                    v
           Source ID Verification
                    |
                    v
             JSON API Response
```

The document ingestion process runs separately to prepare the searchable knowledge base.

## 3. PDF Ingestion Pipeline

The source document is `Machine_Learning_Essentials.pdf`, containing 48 pages, 15 tables, and 18 figures.

### 3.1 Text Extraction

**Module:** `app/ingestion/pdf_reader.py`

PyMuPDF extracts text from individual PDF pages.

Each extracted page retains its page number and associated text so that the original document location can be referenced later.

### 3.2 Table Extraction

**Modules:**
- `app/ingestion/table_extractor.py`
- `app/ingestion/table_cleaner.py`

The system identifies tables using PDF table-detection functionality and converts them into structured rows and columns.

The cleaning stage handles extraction problems such as:
- Misaligned cells.
- Split or continued rows.
- Inconsistent column structures.
- Tables with missing or unclear captions.

The final table representation preserves its caption, rows, columns, and page metadata.

### 3.3 Figure Extraction and Description

**Modules:**
- `app/ingestion/figure_extractor.py`
- `app/ingestion/figure_describer.py`

The figure extraction process identifies figures and their captions.

Google Gemini generates textual descriptions of the figures. These descriptions allow visual information to become searchable through text-based retrieval.

Each figure retains its label, description, section, and PDF page number.

### 3.4 Formula Extraction

**Module:** `app/ingestion/formula_extractor.py`

Important mathematical expressions and worked examples are extracted and stored as structured records.

The extracted formula collection includes:
- Bayes' Theorem.
- Gradient Descent Update.
- Single-Feature Linear Prediction.
- Fitted Regression Line.
- House Price Worked Calculation.
- Sigmoid Function.

Formula records preserve their labels and page references.

## 4. Content Cleaning and Chunking

**Module:** `app/ingestion/chunker.py`

After extraction, the different content types are converted into searchable chunks.

The system creates separate chunks for:

| Content Type | Number of Chunks |
|---|---:|
| Text | 189 |
| Tables | 15 |
| Figures | 18 |
| Formulas | 6 |
| **Total** | **228** |

Each chunk contains:
- A unique identifier.
- Textual content.
- Section information.
- PDF page number.
- Content type.
- Optional content label.

### Chunking Strategy

Text is divided into manageable sections while retaining headings and page information.

Tables are converted into readable textual representations without discarding their row and column relationships.

Figures are represented through their captions and generated descriptions.

Formulas and worked examples are kept as dedicated chunks to preserve their mathematical context.

The chunk validation process checks unique IDs, non-empty content, page references, and content-type metadata.

## 5. Embedding and Vector Storage

**Modules:**
- `app/retrieval/embeddings.py`
- `app/retrieval/vector_store.py`

### 5.1 Embedding Generation

The system uses the `sentence-transformers/all-MiniLM-L6-v2` model to convert document chunks into numerical vector representations.

Question embeddings are generated using the same model so that document content and user questions can be compared in the same vector space.

### 5.2 Vector Storage

ChromaDB stores the document embeddings alongside their associated content and metadata.

This allows the system to retrieve relevant document chunks based on semantic similarity.

## 6. Retrieval Strategy

When a user submits a question, the retrieval component searches the vector database for relevant evidence.

The retrieval process includes:

1. Validate the question.
2. Generate its embedding.
3. Retrieve candidate document chunks.
4. Apply content-aware prioritization where appropriate.
5. Return the most relevant chunks for answer generation.

Additional prioritization helps questions mentioning specific figure or table references retrieve the corresponding content.

Formula-related questions receive formula-focused prioritization, while comparison questions prioritize table content.

The retrieval component also considers general semantic relevance for conceptual questions.

## 7. Answer Generation

**Module:** `app/services/answer_generator.py`

Google Gemini generates the final answer using the retrieved document evidence.

The prompt instructs the model to:
- Answer using only the supplied document evidence.
- Avoid unsupported external information.
- Identify the evidence used for its response.
- Return structured JSON containing the answer and source chunk IDs.
- Refuse questions when the available evidence is insufficient.

The application validates the generated response and maps the returned chunk IDs to their original metadata.

Only source IDs belonging to the retrieved evidence are accepted.

Duplicate source references are removed before returning the final response.

If no valid source can support an answer, the application returns a refusal with an empty source list.

## 8. Mathematical Calculation

**Module:** `app/services/calculator.py`

The project includes a restricted arithmetic evaluator for mathematical calculations.

Instead of executing arbitrary Python expressions, it parses expressions using Python's Abstract Syntax Tree (AST).

Only supported arithmetic operations are evaluated.

The evaluator supports:
- Addition.
- Subtraction.
- Multiplication.
- Division.
- Exponentiation.
- Unary positive and negative operations.
- Parentheses.

It rejects unsupported expressions, unsafe operations, division by zero, and calculations outside configured limits.

### Example: House Price Calculation

The extracted worked example contains:

```text
Predicted price = 40 + (2.1 × 100) − (1.5 × 20)
```

The calculator evaluates the expression using Python:

```text
40 + (2.1 × 100) − (1.5 × 20) = 220
```

The resulting answer includes the calculation and a source reference to the original formula on page 16.

## 9. FastAPI Application

**Modules:**
- `app/main.py`
- `app/api/routes.py`

FastAPI provides the application's HTTP interface.

### Available Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Application welcome message |
| GET | `/health` | Health status |
| POST | `/ask` | Ask questions about the PDF |

### Request Validation

The `/ask` endpoint validates incoming questions using Pydantic.

It rejects:
- Missing questions.
- Empty or whitespace-only questions.
- Questions exceeding the configured maximum length.

Unexpected processing errors are handled through HTTP error responses rather than exposing internal exception details to API users.

## 10. Response Structure

A successful response follows this structure:

```json
{
  "answer": "Generated answer based on document evidence.",
  "sources": [
    {
      "section": "2.3 Optimisation",
      "page": 13,
      "type": "formula",
      "label": "Gradient Descent Update"
    }
  ]
}
```

Each source contains:

| Field | Description |
|---|---|
| `section` | Document section containing the evidence |
| `page` | Original PDF page number |
| `type` | Content type: text, table, figure, or formula |
| `label` | Figure, table, or formula identifier when available |

Unsupported questions return an answer explaining that sufficient document information could not be found, with an empty `sources` array.

## 11. Error Handling and Reliability

The application includes safeguards across multiple stages:

- Input validation through Pydantic.
- Empty retrieval handling.
- Gemini response validation.
- JSON parsing error handling.
- Source ID verification.
- Restricted mathematical expression evaluation.
- HTTP exception handling.
- Chunk metadata validation.

These measures help prevent unsupported answers and malformed responses from being treated as valid results.

## 12. Testing

The project uses Pytest for automated testing.

The current test suite contains 36 passing tests covering:

- Answer generation and source verification.
- Text extraction and chunking.
- Table preservation.
- Figure descriptions and metadata.
- Mathematical calculations.
- Out-of-scope question refusal.

Manual API checks were also performed for health status, valid questions, empty questions, and unsupported questions.

See `TEST_REPORT.md` for the detailed results.

## 13. Current Limitations

- The system is designed around one provided PDF rather than a multi-document knowledge base.
- Figure understanding depends on generated textual descriptions.
- Retrieval quality depends on the embedding model and extracted document content.
- The formula extraction collection is a curated set of important expressions rather than an exhaustive mathematical parser.
- Answer quality depends on the relevance of retrieved evidence and the language model's adherence to the grounding instructions.

## 14. Future Improvements

Potential improvements include:
- Hybrid retrieval combining vector search and keyword-based ranking.
- Reranking retrieved evidence.
- Better mathematical expression recognition.
- Improved extraction of complex PDF layouts.
- Multi-document support.
- Streaming responses.
- Authentication and request-rate limiting.
- A dedicated web-based chat interface.
