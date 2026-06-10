from sentence_transformers import SentenceTransformer
from app.config import settings


class EmbeddingModel:
    def __init__(self):
        self.model = SentenceTransformer(settings.embedding_model)

    def embed_text(self, text: str) -> list[float]:
        vector = self.model.encode(text, normalize_embeddings=True)
        return vector.tolist()

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    def dimension(self) -> int:
        test_vector = self.embed_text("dimension check")
        return len(test_vector)


embedding_model = EmbeddingModel()