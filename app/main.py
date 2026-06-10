import os
import shutil
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.pdf_ingestion import ingest_pdf
from app.qdrant_store import qdrant_store
from app.rag_pipeline import ask_question
from app.schemas import IngestResponse, AskResponse, SourceChunk


app = FastAPI(
    title="Multimodal PDF RAG",
    description="RAG system for PDFs with text, OCR, tables, images, diagrams, charts and flowcharts.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def health_check():
    return {
        "status": "ok",
        "message": "Multimodal PDF RAG API is running",
    }


@app.post("/ingest", response_model=IngestResponse)
async def ingest(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported")

    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.extracted_image_dir, exist_ok=True)

    file_path = os.path.join(settings.upload_dir, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    document_id, chunks = ingest_pdf(
        pdf_path=file_path,
        file_name=file.filename,
    )

    inserted_count = qdrant_store.upsert_chunks(chunks)

    return IngestResponse(
        document_id=document_id,
        chunks_inserted=inserted_count,
        message="PDF ingested successfully",
    )


@app.post("/ask", response_model=AskResponse)
async def ask(
    question: str = Form(...),
    document_id: str | None = Form(default=None),
    top_k: int = Form(default=5),
):
    answer, chunks = ask_question(
        question=question,
        document_id=document_id,
        top_k=top_k,
    )

    sources = [
        SourceChunk(
            document_id=chunk["document_id"],
            file_name=chunk["file_name"],
            page_number=chunk["page_number"],
            content_type=chunk["content_type"],
            score=chunk["score"],
            text=chunk["text"],
        )
        for chunk in chunks
    ]

    return AskResponse(
        answer=answer,
        sources=sources,
    )