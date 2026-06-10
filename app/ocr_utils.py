import base64
import mimetypes
import requests
from app.config import settings


def ocr_image(image_path: str) -> str:
    """
    Extract exact text from scanned page image using OCR.space API.
    """

    try:
        mime_type, _ = mimetypes.guess_type(image_path)

        if not mime_type:
            mime_type = "image/jpeg"

        with open(image_path, "rb") as image_file:
            encoded_image = base64.b64encode(image_file.read()).decode("utf-8")

        payload = {
            "base64Image": f"data:{mime_type};base64,{encoded_image}",
            "language": "eng",
            "isOverlayRequired": False,
            "scale": True,
            "OCREngine": 2,
        }

        headers = {
            "apikey": settings.ocr_space_api_key
        }

        response = requests.post(
            "https://api.ocr.space/parse/image",
            data=payload,
            headers=headers,
            timeout=60,
        )

        response.raise_for_status()

        result = response.json()

        if result.get("IsErroredOnProcessing"):
            print("OCR.space error:", result.get("ErrorMessage"))
            return ""

        parsed_results = result.get("ParsedResults", [])

        if not parsed_results:
            return ""

        extracted_text_parts = []

        for parsed in parsed_results:
            text = parsed.get("ParsedText", "")
            if text:
                extracted_text_parts.append(text.strip())

        return "\n".join(extracted_text_parts).strip()

    except Exception as e:
        print(f"OCR.space failed for {image_path}: {e}")
        return ""