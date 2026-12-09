### Process the PDF and Build the Knowledge Base
Place the source PDF at:
`data/source/Machine_Learning_Essentials.pdf`
Activate the virtual environment and run the ingestion pipeline:
```bash
source .venv/bin/activate
python -m app.ingestion.pipeline
```
The pipeline extracts PDF text, tables, figure descriptions, and formulas; creates structured knowledge chunks; generates embeddings; and builds the ChromaDB vector index.
The generated files are stored under `data/processed/` and `data/index/`. These generated files are excluded from Git.