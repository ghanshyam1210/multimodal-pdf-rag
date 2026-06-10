# Multimodal PDF RAG System

A practical Retrieval-Augmented Generation (RAG) project for asking questions from PDF documents that may contain normal text, scanned pages, tables, receipts, images, diagrams, charts, and flowcharts.

This project uses a FastAPI backend, React frontend, Qdrant Cloud vector database, Hugging Face text embeddings, OCR.space for OCR, OpenRouter vision model for image understanding, and OpenRouter LLM for final answer generation.

---

## 1. What This Project Does

This project allows a user to upload a PDF and ask questions from it.

The system can process:

- Digital text inside PDFs
- Scanned PDF pages
- Image-based receipts and forms
- Tables
- Images embedded in PDFs
- Diagrams and flowcharts
- Page-level visual content

After ingestion, the user can ask questions such as:

- What is this document about?
- What is the total amount in this receipt?
- What is the receipt date?
- Which page contains a diagram?
- Explain the visual content in the document.
- Summarize the table in the PDF.

---

## 2. High-Level Architecture

```text
React UI
   |
   v
FastAPI Backend
   |
   |-- PDF Parsing using PyMuPDF
   |-- Table Extraction using pdfplumber
   |-- OCR using OCR.space API
   |-- Vision Captioning using OpenRouter Vision Model
   |-- Text Embeddings using Hugging Face Sentence Transformers
   |
   v
Qdrant Cloud Vector Database
   |
   v
OpenRouter LLM for final grounded answer
```

---

## 3. Why This Is a Multimodal RAG System

A normal RAG system usually handles only text. This project handles multiple content types from PDFs.

| PDF Content Type | Processing Method |
|---|---|
| Digital text | PyMuPDF text extraction |
| Scanned pages | OCR.space OCR API |
| Tables | pdfplumber extraction |
| Images | OpenRouter vision model captioning |
| Diagrams / flowcharts | OpenRouter vision model explanation |
| Final answer | OpenRouter LLM |
| Vector search | Qdrant Cloud |

OCR and vision are intentionally kept separate:

- OCR extracts exact visible text from scanned documents, receipts, and forms.
- Vision model describes diagrams, screenshots, charts, flowcharts, and visual layout.

Both outputs are stored as separate chunks in Qdrant.

---

## 4. Tech Stack

### Backend

- Python
- FastAPI
- PyMuPDF
- pdfplumber
- OCR.space API
- OpenRouter API
- Sentence Transformers
- Qdrant Client

### Frontend

- React
- Vite
- CSS

### AI / RAG Components

- Embedding Model: `BAAI/bge-small-en-v1.5`
- Vector Store: Qdrant Cloud
- Vision Model: `nex-agi/nex-n2-pro:free` through OpenRouter
- Text LLM: `openai/gpt-oss-120b:free` through OpenRouter
- OCR: OCR.space API

---

## 5. End-to-End Flow

### Step 1: User uploads PDF

The user uploads a PDF from the React UI.

### Step 2: FastAPI stores the PDF

The PDF is saved under:

```text
storage/uploads/
```

### Step 3: PDF is split page by page

PyMuPDF opens the PDF and processes each page.

### Step 4: Digital text extraction

If the PDF contains selectable text, PyMuPDF extracts it.

The text is chunked and stored with metadata:

```text
content_type = text
page_number = page number
source = pymupdf
```

### Step 5: Page image generation

Each page is rendered as a compressed JPG image. This is used for OCR and page-level visual understanding.

### Step 6: OCR for scanned/image-based pages

OCR.space extracts exact text from scanned pages or receipt images.

This is stored as:

```text
content_type = ocr_text
source = ocr_space
```

### Step 7: Table extraction

pdfplumber extracts tables from the PDF. Tables are converted into text/markdown-like format and stored as separate chunks.

```text
content_type = table
```

### Step 8: Image extraction

Embedded images inside the PDF are extracted and saved under:

```text
storage/extracted_images/
```

### Step 9: Vision model captioning

The OpenRouter vision model analyzes extracted images or scanned pages and generates visual descriptions.

Examples:

- Flowchart explanation
- Architecture diagram description
- Chart summary
- Screenshot description
- Receipt/form visual description

These are stored as:

```text
content_type = page_vision_caption
content_type = image_vision_caption
```

### Step 10: Embedding generation

All text-based content is embedded:

- Normal text chunks
- OCR text chunks
- Table chunks
- Image captions
- Page vision captions

Embeddings are generated using a Hugging Face sentence-transformer model.

### Step 11: Store in Qdrant Cloud

Each chunk is stored in Qdrant with:

- Vector embedding
- Document ID
- File name
- Page number
- Content type
- Source metadata
- Original text

### Step 12: User asks a question

The React UI sends the question to FastAPI.

### Step 13: Retrieval from Qdrant

The backend embeds the question and searches Qdrant for the most relevant chunks.

Optional filtering by `document_id` is supported.

### Step 14: Final answer generation

The retrieved context is passed to the OpenRouter LLM. The LLM is instructed to answer only from the retrieved context.

### Step 15: Answer and sources displayed

The UI displays:

- Final answer
- Source chunks
- Page number
- Content type
- Similarity score

---

## 6. Project Folder Structure

```text
multimodel_RAG/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── embeddings.py
│   ├── qdrant_store.py
│   ├── llm.py
│   ├── pdf_ingestion.py
│   ├── ocr_utils.py
│   ├── vision_captioner.py
│   ├── rag_pipeline.py
│   └── schemas.py
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── api.js
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── storage/
│   ├── uploads/
│   └── extracted_images/
│
├── requirements.txt
├── .env
└── README.md
```

---

## 7. Environment Variables

Create a single `.env` file in the project root.

```env
QDRANT_URL=https://your-qdrant-cloud-url
QDRANT_API_KEY=your-qdrant-api-key
QDRANT_COLLECTION=pdf_multimodal_rag

OPENROUTER_API_KEY=your-openrouter-api-key
OPENROUTER_MODEL=openai/gpt-oss-120b:free

OCR_SPACE_API_KEY=your-ocr-space-api-key

EMBEDDING_MODEL=BAAI/bge-small-en-v1.5

ENABLE_VISION=true
VISION_MODEL=nex-agi/nex-n2-pro:free

UPLOAD_DIR=storage/uploads
EXTRACTED_IMAGE_DIR=storage/extracted_images
```

---

## 8. Backend Setup

Create and activate virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run FastAPI:

```bash
uvicorn app.main:app
```

Backend runs at:

```text
http://127.0.0.1:8000
```

Swagger URL:

```text
http://127.0.0.1:8000/docs
```

---

## 9. Frontend Setup

Go to frontend folder:

```bash
cd frontend
npm install
npm run dev
```

React UI runs at:

```text
http://localhost:5173
```

The frontend calls backend through Vite proxy:

```text
/api/ingest -> http://127.0.0.1:8000/ingest
/api/ask    -> http://127.0.0.1:8000/ask
```

---

## 10. API Endpoints

### Health Check

```http
GET /
```

### Ingest PDF

```http
POST /ingest
```

Form data:

```text
file = PDF file
```

Response:

```json
{
  "document_id": "uuid",
  "chunks_inserted": 10,
  "message": "PDF ingested successfully"
}
```

### Ask Question

```http
POST /ask
```

Form data:

```text
question = user question
document_id = optional document id
top_k = number of chunks to retrieve
```

Response:

```json
{
  "answer": "Generated answer",
  "sources": [
    {
      "document_id": "uuid",
      "file_name": "receipt.pdf",
      "page_number": 1,
      "content_type": "ocr_text",
      "score": 0.83,
      "text": "source chunk text"
    }
  ]
}
```

---

## 11. Current MVP Limitation

This MVP currently supports PDFs up to 3 pages.

Reason:

- OCR.space free API has payload and usage limits.
- Vision model calls through OpenRouter may have rate limits.
- Synchronous ingestion is simpler for demo but not ideal for large PDFs.

For larger PDFs, the ingestion process should be converted into an asynchronous background job.

---

## 12. Important Design Decisions

### Why Qdrant Cloud?

Qdrant Cloud avoids local vector database setup and provides vector search with payload metadata filtering.

### Why OCR.space?

Local OCR libraries such as Tesseract, PaddleOCR, and EasyOCR caused setup or quality issues on Windows. OCR.space provided more reliable OCR for scanned receipts and image-based PDFs.

### Why OpenRouter Vision?

Local vision models were too slow on CPU and required large model downloads. OpenRouter vision API avoids local GPU dependency.

### Why separate OCR and vision?

OCR and vision solve different problems:

- OCR extracts exact text.
- Vision explains visual structure.

For example, in a medical receipt:

- OCR extracts patient name, date, amount, receipt number.
- Vision describes that the image is a medical receipt or form.

---

## 13. How to Demo

1. Start FastAPI backend.
2. Start React frontend.
3. Upload a small PDF, preferably 1 to 3 pages.
4. Wait for ingestion to complete.
5. Note the generated document ID and chunks inserted.
6. Ask questions such as:

```text
What is this document about?
What is the total amount?
What is the receipt date?
What are the key details?
Explain the visual content.
```

7. Show answer and source chunks.
8. Explain that sources are retrieved from Qdrant and passed to the LLM.

---

## 14. Future Improvements

- Add background ingestion jobs for larger PDFs
- Add ingestion status tracking
- Add user login and document ownership
- Add hybrid search using BM25 + vector search
- Add reranking with a cross-encoder model
- Add better table normalization into JSON
- Add support for multiple OCR providers
- Add streaming answer generation
- Add chat history
- Add Docker deployment
- Add cloud deployment on OCI/AWS/Azure
- Add evaluation metrics such as faithfulness, retrieval accuracy, and citation accuracy

---

## 15. Interview Summary

This project demonstrates a practical multimodal RAG system. It processes PDFs containing text, scanned images, tables, and visual elements. During ingestion, digital text is extracted using PyMuPDF, scanned text is extracted using OCR.space, tables are extracted using pdfplumber, and visual elements are described using an OpenRouter vision model. All outputs are embedded using a Hugging Face embedding model and stored in Qdrant Cloud with metadata. At query time, the user question is embedded, relevant chunks are retrieved from Qdrant, and an OpenRouter LLM generates a grounded answer with source references.