
from sentence_transformers import SentenceTransformer


class EmbeddingModel:
    """Convert document text into numerical embeddings."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    ):
        print(f"Loading embedding model: {model_name}")

        self.model = SentenceTransformer(model_name)

        print("Embedding model loaded successfully.")

    def encode(self, texts: list[str]) -> list[list[float]]:
        """Convert a list of texts into normalized embeddings."""

        if not texts:
            return []

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=True,
        )

        return embeddings.tolist()

    def encode_query(self, question: str) -> list[float]:
        """Convert a single user question into an embedding."""

        embedding = self.model.encode(
            question,
            normalize_embeddings=True,
        )

        return embedding.tolist()
