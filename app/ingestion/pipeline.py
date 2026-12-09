import json
from pathlib import Path

from app.config import settings
from app.ingestion.chunker import build_knowledge_base
from app.ingestion.pdf_reader import extract_pdf_text
from app.ingestion.table_cleaner import clean_table
from app.ingestion.table_extractor import extract_pdf_tables
from app.retrieval.vector_store import VectorStore


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def save_json(data: list[dict], filename: str) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    output_path = PROCESSED_DIR / filename

    output_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Saved {len(data)} records to {output_path}")


def load_json_records(
    filename: str,
    missing_message: str,
    empty_message: str,
) -> list[dict]:
    """Load a required processed JSON list, or fail with a clear error."""
    path = PROCESSED_DIR / filename

    if not path.exists():
        raise FileNotFoundError(missing_message)

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in {path}: {error}") from error

    if not isinstance(data, list):
        raise ValueError(f"{filename} must contain a list of records.")

    if not data:
        raise ValueError(empty_message)

    return data


def run_ingestion() -> dict:
    pdf_path = settings.resolved_pdf_path

    if not pdf_path.exists():
        raise FileNotFoundError(f"Source PDF not found: {pdf_path}")

    print("\n[1/5] Extracting PDF text...")
    pages = extract_pdf_text(pdf_path)

    print(f"Extracted {len(pages)} pages.")

    print("\n[2/5] Extracting and cleaning tables...")
    raw_tables = extract_pdf_tables(pdf_path)
    tables = [clean_table(table) for table in raw_tables]

    print(f"Extracted {len(raw_tables)} tables.")
    print(f"Cleaned {len(tables)} tables.")

    print("\n[3/5] Loading figure descriptions and formulas...")
    figures = load_json_records(
        "figure_metadata.json",
        "Figure metadata not found. Generate figure descriptions first.",
        "Figure metadata is empty.",
    )
    formulas = load_json_records(
        "formulas.json",
        "Formula records not found. Expected data/processed/formulas.json.",
        "Formula records are empty.",
    )

    print(f"Loaded {len(figures)} figure descriptions.")
    print(f"Loaded {len(formulas)} formulas.")

    save_json(pages, "text_pages.json")
    save_json(tables, "tables.json")

    print("\n[4/5] Building knowledge base...")
    chunks = build_knowledge_base(pages, tables, figures, formulas)
    save_json(chunks, "knowledge_chunks.json")

    print(f"Chunks created: {len(chunks)}")

    print("\n[5/5] Building vector index...")
    indexed_count = VectorStore().build_index(chunks)

    print(f"Chunks indexed: {indexed_count}")

    summary = {
        "pages": len(pages),
        "tables": len(tables),
        "figures": len(figures),
        "formulas": len(formulas),
        "chunks": len(chunks),
        "indexed": indexed_count,
    }

    print("\nIngestion completed successfully.")
    print(summary)

    return summary


if __name__ == "__main__":
    run_ingestion()
