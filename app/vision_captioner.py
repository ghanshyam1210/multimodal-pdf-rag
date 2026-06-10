import base64
import mimetypes
from openai import OpenAI

from app.config import settings


class VisionCaptioner:
    def __init__(self):
        self.enabled = settings.enable_vision
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.openrouter_api_key,
        )

    def _image_to_data_url(self, image_path: str) -> str:
        mime_type, _ = mimetypes.guess_type(image_path)

        if not mime_type:
            mime_type = "image/png"

        with open(image_path, "rb") as image_file:
            encoded = base64.b64encode(image_file.read()).decode("utf-8")

        return f"data:{mime_type};base64,{encoded}"

    def caption_image(self, image_path: str) -> str:
        if not self.enabled:
            return ""

        try:
            image_data_url = self._image_to_data_url(image_path)

            instruction = """
You are analyzing an image extracted from a PDF for a RAG system.

Describe only what is visible in the image.

If it is a flowchart:
- explain the start point
- explain each step
- explain decision branches
- explain arrows/flow direction
- explain the end point

If it is an architecture diagram:
- identify components
- identify arrows/connections
- explain the flow between components

If it is a chart:
- identify chart type
- describe axes
- mention key values/trends if visible

If it is a screenshot:
- describe visible UI fields, buttons, labels, menus, tables, and messages

If it is a document page:
- summarize the visible important information
- include visible headings and labels

Return a factual description that can be used later for semantic search.
Do not invent hidden details.
"""

            response = self.client.chat.completions.create(
                model=settings.vision_model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": instruction.strip(),
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_data_url,
                                },
                            },
                        ],
                    }
                ],
                temperature=0.1,
                max_tokens=500,
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            print(f"OpenRouter vision caption failed for {image_path}: {e}")
            return ""


vision_captioner = VisionCaptioner()