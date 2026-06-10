from app.qdrant_store import qdrant_store
from app.llm import llm


def build_context(chunks: list[dict]) -> str:
    context_parts = []

    for i, chunk in enumerate(chunks, start=1):
        context_parts.append(
            f"""
Source {i}
Document: {chunk.get("file_name")}
Page: {chunk.get("page_number")}
Content Type: {chunk.get("content_type")}
Relevance Score: {chunk.get("score")}

Content:
{chunk.get("text")}
""".strip()
        )

    return "\n\n---\n\n".join(context_parts)


def ask_question(question: str, document_id: str | None = None, top_k: int = 5) -> tuple[str, list[dict]]:
    retrieved_chunks = qdrant_store.search(
        question=question,
        top_k=top_k,
        document_id=document_id,
    )

    context = build_context(retrieved_chunks)

    answer = llm.answer(
        question=question,
        context=context,
    )

    return answer, retrieved_chunks