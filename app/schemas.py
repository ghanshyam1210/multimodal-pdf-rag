from pydantic import BaseModel
from typing import Optional, Dict, Any, List


class IngestResponse(BaseModel):
    document_id: str
    chunks_inserted: int
    message: str


class AskRequest(BaseModel):
    question: str
    document_id: Optional[str] = None
    top_k: int = 5


class SourceChunk(BaseModel):
    document_id: str
    file_name: str
    page_number: int
    content_type: str
    score: float
    text: str


class AskResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]