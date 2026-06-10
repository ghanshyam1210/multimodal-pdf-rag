import uuid
from typing import Optional

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    PayloadSchemaType,
)

from app.config import settings
from app.embeddings import embedding_model


class QdrantStore:
    def __init__(self):
        self.client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        self.collection_name = settings.qdrant_collection
        self._ensure_collection()
        self._ensure_payload_indexes()

    def _ensure_collection(self):
        vector_size = embedding_model.dimension()

        collections = self.client.get_collections().collections
        existing_names = [c.name for c in collections]

        if self.collection_name not in existing_names:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE,
                ),
            )

    def _ensure_payload_indexes(self):
        """
        Qdrant Cloud strict mode requires payload indexes
        for fields used in filters.
        """

        indexes_to_create = [
            ("document_id", PayloadSchemaType.KEYWORD),
            ("file_name", PayloadSchemaType.KEYWORD),
            ("content_type", PayloadSchemaType.KEYWORD),
            ("page_number", PayloadSchemaType.INTEGER),
        ]

        for field_name, field_schema in indexes_to_create:
            try:
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name=field_name,
                    field_schema=field_schema,
                    wait=True,
                )
                print(f"Created payload index: {field_name}")

            except Exception as e:
                msg = str(e).lower()

                if "already exists" in msg or "already has" in msg:
                    print(f"Payload index already exists: {field_name}")
                else:
                    print(f"Could not create payload index for {field_name}: {e}")

    def upsert_chunks(self, chunks: list[dict]) -> int:
        if not chunks:
            return 0

        texts = [chunk["text"] for chunk in chunks]
        vectors = embedding_model.embed_texts(texts)

        points = []

        for chunk, vector in zip(chunks, vectors):
            point_id = str(uuid.uuid4())

            payload = {
                "document_id": chunk["document_id"],
                "file_name": chunk["file_name"],
                "page_number": chunk["page_number"],
                "content_type": chunk["content_type"],
                "text": chunk["text"],
                "metadata": chunk.get("metadata", {}),
            }

            points.append(
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            )

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
        )

        return len(points)

    def search(
        self,
        question: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
    ) -> list[dict]:
        query_vector = embedding_model.embed_text(question)

        query_filter = None

        if document_id:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=document_id),
                    )
                ]
            )

        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
        )

        output = []

        for item in results.points:
            payload = item.payload or {}

            output.append(
                {
                    "score": item.score,
                    "document_id": payload.get("document_id"),
                    "file_name": payload.get("file_name"),
                    "page_number": payload.get("page_number"),
                    "content_type": payload.get("content_type"),
                    "text": payload.get("text"),
                    "metadata": payload.get("metadata", {}),
                }
            )

        return output


qdrant_store = QdrantStore()