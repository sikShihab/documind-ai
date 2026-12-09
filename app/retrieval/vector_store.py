
import re
from pathlib import Path

import chromadb

from app.retrieval.embeddings import EmbeddingModel


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INDEX_DIR = PROJECT_ROOT / "data" / "index"

COLLECTION_NAME = "documind_knowledge"


class VectorStore:
    """Store and retrieve document chunks using ChromaDB."""

    def __init__(
        self,
        embedding_model: EmbeddingModel | None = None,
    ):
        INDEX_DIR.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(INDEX_DIR)
        )

        self.embedding_model = (
            embedding_model or EmbeddingModel()
        )

        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    @staticmethod
    def clean_metadata(metadata: dict) -> dict:
        """Remove missing values that ChromaDB cannot store."""

        return {
            key: value
            for key, value in metadata.items()
            if value is not None
            and isinstance(value, (str, int, float, bool))
        }
    def build_index(
        self,
        chunks: list[dict],
        batch_size: int = 32,
    ) -> int:
        """Build and validate a staging index before replacing the active index."""

        if not chunks:
            raise ValueError("Cannot build an index from empty chunks.")

        if batch_size < 1:
            raise ValueError("batch_size must be at least 1.")

        ids = [chunk["id"] for chunk in chunks]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate chunk IDs detected.")

        staging_name = f"{COLLECTION_NAME}_staging"
        previous_name = f"{COLLECTION_NAME}_previous"

        print(f"Preparing staging index for {len(chunks)} chunks...")

        # Remove an incomplete staging collection from an earlier attempt.
        try:
            self.client.delete_collection(name=staging_name)
        except Exception:
            pass

        staging = self.client.create_collection(
            name=staging_name,
            metadata={"hnsw:space": "cosine"},
        )

        try:
            for start in range(0, len(chunks), batch_size):
                batch = chunks[start:start + batch_size]

                documents = [chunk["content"] for chunk in batch]
                batch_ids = [chunk["id"] for chunk in batch]
                metadatas = [
                    self.clean_metadata(chunk["metadata"])
                    for chunk in batch
                ]

                embeddings = self.embedding_model.encode(documents)

                staging.add(
                    ids=batch_ids,
                    documents=documents,
                    metadatas=metadatas,
                    embeddings=embeddings,
                )

                print(
                    f"Indexed {min(start + len(batch), len(chunks))}"
                    f"/{len(chunks)} chunks."
                )

            # Validate the staging collection before touching the active one.
            indexed_ids = staging.get(include=[])["ids"]

            if len(indexed_ids) != len(chunks):
                raise RuntimeError("Staging index count does not match.")

            if set(indexed_ids) != set(ids):
                raise RuntimeError("Staging index IDs do not match.")

            print("Staging index validated successfully.")

            # Keep the old collection available during the swap.
            try:
                self.client.delete_collection(name=previous_name)
            except Exception:
                pass

            self.collection.modify(name=previous_name)

            try:
                staging.modify(name=COLLECTION_NAME)
            except Exception:
                self.collection.modify(name=COLLECTION_NAME)
                raise

            self.collection = staging

            # The new index is active. Remove the old collection.
            try:
                self.client.delete_collection(name=previous_name)
            except Exception as error:
                print(f"Warning: previous collection cleanup failed: {error}")

            print("Vector index replaced successfully.")

            return self.collection.count()

        except Exception:
            # Keep the active collection untouched if staging fails.
            try:
                self.client.delete_collection(name=staging_name)
            except Exception:
                pass

            raise
    def search(
        self,
        question: str,
        top_k: int = 5,
    ) -> list[dict]:
        """Retrieve relevant chunks with exact-reference and intent prioritization."""

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        question = question.strip()

        collection_count = self.collection.count()

        if collection_count == 0:
            return []

        query_embedding = self.embedding_model.encode_query(question)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k * 3, collection_count),
            include=["documents", "metadatas", "distances"],
        )

        matches = []

        for index, chunk_id in enumerate(results["ids"][0]):
            matches.append({
                "id": chunk_id,
                "content": results["documents"][0][index],
                "metadata": results["metadatas"][0][index],
                "distance": results["distances"][0][index],
            })

        # Exact PDF references take highest priority.
        reference = re.search(
            r"\b(figure|table)\s+([A-Z]?\d+(?:\.\d+)+)\b",
            question,
            re.IGNORECASE,
        )

        if reference:
            reference_type = reference.group(1).lower()
            reference_label = reference.group(2)

            exact_results = self.collection.get(
                where={
                    "$and": [
                        {"type": {"$eq": reference_type}},
                        {"label": {"$eq": reference_label}},
                    ]
                },
                include=["documents", "metadatas"],
            )

            exact_matches = []

            for index, chunk_id in enumerate(exact_results["ids"]):
                exact_matches.append({
                    "id": chunk_id,
                    "content": exact_results["documents"][index],
                    "metadata": exact_results["metadatas"][index],
                    "distance": 0.0,
                })

            if exact_matches:
                exact_ids = {item["id"] for item in exact_matches}

                matches = exact_matches + [
                    item for item in matches
                    if item["id"] not in exact_ids
                ]

        else:
            # Identify questions explicitly asking for mathematical content.
            formula_intent = re.search(
                r"\b(formula|equation|mathematical expression|"
                r"update rule|sigmoid function|"
                r"bayes.? theorem|bayes.? rule|"
                r"gradient descent update|"
                r"write.*equation|show.*formula)\b",
                question,
                re.IGNORECASE,
            )

            comparison_intent = re.search(
                r"\b(comparison table|compare|comparison|differences)\b",
                question,
                re.IGNORECASE,
            )

            if formula_intent:
                matches.sort(
                    key=lambda item: (
                        item["metadata"].get("type") != "formula",
                        item["distance"],
                    )
                )

            elif comparison_intent:
                matches.sort(
                    key=lambda item: (
                        item["metadata"].get("type") != "table",
                        item["distance"],
                    )
                )

        return matches[:top_k]
