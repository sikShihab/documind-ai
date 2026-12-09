# DocuMind AI — AI Usage Disclosure

## 1. Overview

AI tools were used as development assistants during the implementation of DocuMind AI.

The project was developed with a combination of independent implementation, AI-assisted problem-solving, code suggestions, debugging support, and manual verification.

AI-generated suggestions were reviewed and tested before being incorporated into the project.

## 2. AI Tools Used

The primary AI tools used during development included:

- **ChatGPT:** Used for technical guidance, architecture planning, debugging explanations, test planning, documentation, and reviewing implementation decisions.
- **Google Gemini:** Used for generating figure descriptions from extracted PDF content and for generating document-grounded answers through the application.
- **Cursor AI:** Used as an AI-assisted coding environment for implementation support, code suggestions, and development guidance.

## 3. Areas Where AI Assisted

### Architecture and Planning

AI assistance was used to understand the assessment requirements and plan the application's main components, including PDF ingestion, content extraction, chunking, embeddings, retrieval, answer generation, and API development.

### PDF Processing

AI assistance helped investigate PDF extraction problems, table-cleaning strategies, figure descriptions, and the organization of extracted content.

### Retrieval and Answer Generation

AI assistance supported the implementation and refinement of semantic retrieval, content-aware prioritization, source verification, and grounded response generation.

### Mathematical Calculations

AI assistance helped review the approach for safely evaluating mathematical expressions using Python's Abstract Syntax Tree rather than unrestricted expression execution.

### Testing and Debugging

AI assistance was used to develop test cases, interpret errors, investigate unexpected retrieval results, and improve error handling.

### Documentation

AI assistance helped organize and draft the README, architecture documentation, testing report, and this disclosure.

## 4. Human Review and Verification

AI-generated suggestions were not treated as automatically correct.

The following work was reviewed or verified during development:

- PDF extraction results and page references.
- Extracted table structures and captions.
- Generated figure descriptions.
- Formula records and worked examples.
- Knowledge-base chunk counts and metadata.
- Retrieval results for representative questions.
- Mathematical calculation results.
- API request and response behaviour.
- Automated test results.

The automated test suite currently reports 36 passing tests.

Manual API checks were also performed to verify successful question answering, unsupported-question refusal, empty-input validation, and application health.

## 5. Use of Google Gemini Within the Application

Google Gemini is also an application dependency, separate from its use as a development assistant.

Within DocuMind AI, Gemini is used for:

1. Generating textual descriptions of extracted PDF figures.
2. Generating answers based on retrieved document evidence.

The application instructs the model to use supplied evidence, return source identifiers, and refuse questions when the available evidence is insufficient.

The application subsequently validates the returned source identifiers against the retrieved chunks.

## 6. Limitations and Responsibility

AI tools can produce incorrect code, incomplete explanations, or inaccurate suggestions.

For this reason, implementation decisions and generated outputs were reviewed against the actual project behaviour and assessment requirements.

The developer remains responsible for understanding, maintaining, testing, and explaining the submitted code.