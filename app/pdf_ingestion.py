import os
import uuid
import fitz
import pdfplumber

from app.config import settings
from app.ocr_utils import ocr_image
from app.vision_captioner import vision_captioner


def split_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> list[str]:
    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks

from PIL import Image
import os


def save_page_as_image(doc, page_index: int, document_id: str) -> str:
    """
    Render PDF page as compressed JPG instead of PNG.
    This keeps image size smaller for OCR.space free API.
    """
    page = doc[page_index]

    # 150 DPI is usually enough for OCR and much smaller than 200 DPI PNG
    pix = page.get_pixmap(dpi=150, alpha=False)

    temp_png_name = f"{document_id}_page_{page_index + 1}_temp.png"
    temp_png_path = os.path.join(settings.extracted_image_dir, temp_png_name)

    jpg_name = f"{document_id}_page_{page_index + 1}.jpg"
    jpg_path = os.path.join(settings.extracted_image_dir, jpg_name)

    pix.save(temp_png_path)

    image = Image.open(temp_png_path).convert("RGB")

    # Resize if very large
    max_width = 1600
    if image.width > max_width:
        ratio = max_width / image.width
        new_height = int(image.height * ratio)
        image = image.resize((max_width, new_height))

    image.save(
        jpg_path,
        format="JPEG",
        quality=75,
        optimize=True
    )

    # remove temp PNG
    if os.path.exists(temp_png_path):
        os.remove(temp_png_path)

    return jpg_path


def extract_images_from_page(doc, page_index: int, document_id: str) -> list[str]:
    page = doc[page_index]
    image_paths = []

    images = page.get_images(full=True)

    for img_index, img in enumerate(images):
        xref = img[0]
        base_image = doc.extract_image(xref)

        image_bytes = base_image["image"]
        image_ext = base_image["ext"]

        image_name = f"{document_id}_page_{page_index + 1}_img_{img_index + 1}.{image_ext}"
        image_path = os.path.join(settings.extracted_image_dir, image_name)

        with open(image_path, "wb") as f:
            f.write(image_bytes)

        image_paths.append(image_path)

    return image_paths


def extract_tables_from_pdf(pdf_path: str, document_id: str, file_name: str) -> list[dict]:
    chunks = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_index, page in enumerate(pdf.pages):
            tables = page.extract_tables()

            for table_index, table in enumerate(tables):
                if not table:
                    continue

                table_text_lines = []

                for row in table:
                    cleaned_row = [str(cell).strip() if cell else "" for cell in row]
                    table_text_lines.append(" | ".join(cleaned_row))

                table_text = "\n".join(table_text_lines).strip()

                if not table_text:
                    continue

                table_chunk = f"""
Table extracted from document.

Document: {file_name}
Page: {page_index + 1}
Table Number: {table_index + 1}

Table Content:
{table_text}
"""

                chunks.append(
                    {
                        "document_id": document_id,
                        "file_name": file_name,
                        "page_number": page_index + 1,
                        "content_type": "table",
                        "text": table_chunk.strip(),
                        "metadata": {
                            "table_index": table_index + 1,
                            "raw_table": table,
                        },
                    }
                )

    return chunks


def add_text_chunks(
    chunks: list[dict],
    document_id: str,
    file_name: str,
    page_number: int,
    content_type: str,
    text: str,
    metadata: dict | None = None,
):
    for i, chunk_text in enumerate(split_text(text)):
        chunks.append(
            {
                "document_id": document_id,
                "file_name": file_name,
                "page_number": page_number,
                "content_type": content_type,
                "text": chunk_text,
                "metadata": {
                    "chunk_index": i + 1,
                    **(metadata or {}),
                },
            }
        )


def ingest_pdf(pdf_path: str, file_name: str) -> tuple[str, list[dict]]:
    document_id = str(uuid.uuid4())
    chunks = []

    doc = fitz.open(pdf_path)

    for page_index in range(len(doc)):
        page = doc[page_index]
        page_number = page_index + 1

        # 1. Extract digital text
        digital_text = page.get_text("text").strip()

        if digital_text:
            add_text_chunks(
                chunks=chunks,
                document_id=document_id,
                file_name=file_name,
                page_number=page_number,
                content_type="text",
                text=digital_text,
                metadata={"source": "pymupdf"},
            )

        # 2. Convert page to image for OCR and page-level vision
        page_image_path = save_page_as_image(
            doc=doc,
            page_index=page_index,
            document_id=document_id,
        )

        # 3. OCR fallback if digital text is missing/very small
        ocr_text = ocr_image(page_image_path)
        # if len(digital_text) < 80:
        #     ocr_text = ocr_image(page_image_path)

        if ocr_text:
            add_text_chunks(
                chunks=chunks,
                document_id=document_id,
                file_name=file_name,
                page_number=page_number,
                content_type="ocr_text",
                text=ocr_text,
                metadata={
                    "source": "ocr_space",
                    "page_image_path": page_image_path,
                },
            )

        # 4. Page-level vision caption
        # This helps when page contains diagrams/flowcharts/charts/screenshots.
                
        should_run_page_vision = len(digital_text) < 80

        if should_run_page_vision:
            page_caption = vision_captioner.caption_image(page_image_path)
        else:
            page_caption = ""

        if page_caption:
            chunks.append(
                {
                    "document_id": document_id,
                    "file_name": file_name,
                    "page_number": page_number,
                    "content_type": "page_vision_caption",
                    "text": f"Visual description of page {page_number}:\n{page_caption}",
                    "metadata": {
                        "source": "vision_model",
                        "page_image_path": page_image_path,
                    },
                }
            )

        # 5. Extract embedded images and caption them separately
        image_paths = extract_images_from_page(
            doc=doc,
            page_index=page_index,
            document_id=document_id,
        )

        for image_index, image_path in enumerate(image_paths):
            image_caption = vision_captioner.caption_image(image_path)

            if image_caption:
                chunks.append(
                    {
                        "document_id": document_id,
                        "file_name": file_name,
                        "page_number": page_number,
                        "content_type": "image_vision_caption",
                        "text": f"Visual description of image {image_index + 1} on page {page_number}:\n{image_caption}",
                        "metadata": {
                            "source": "openrouter_vision",
                            "vision_model": settings.vision_model,
                            "image_index": image_index + 1,
                            "image_path": image_path,
                        },
                    }
                )

    doc.close()

    # 6. Extract tables
    table_chunks = extract_tables_from_pdf(
        pdf_path=pdf_path,
        document_id=document_id,
        file_name=file_name,
    )

    chunks.extend(table_chunks)

    return document_id, chunks