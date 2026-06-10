from openai import OpenAI
from app.config import settings


class OpenRouterLLM:
    def __init__(self):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.openrouter_api_key,
        )

    def answer(self, question: str, context: str) -> str:
        system_prompt = """
You are a document question-answering assistant.

Rules:
1. Answer only from the provided context.
2. If the answer is not available in the context, say:
   "I could not find this information in the uploaded document."
3. Do not use outside knowledge.
4. Preserve numbers, table values, dates, names, and page references exactly.
5. Mention page numbers where possible.
6. If context contains image, chart, diagram, or flowchart descriptions, explain them clearly.
"""

        user_prompt = f"""
Question:
{question}

Context:
{context}

Now provide the final answer.
"""

        response = self.client.chat.completions.create(
            model=settings.openrouter_model,
            messages=[
                {"role": "system", "content": system_prompt.strip()},
                {"role": "user", "content": user_prompt.strip()},
            ],
            temperature=0.1,
        )

        return response.choices[0].message.content


llm = OpenRouterLLM()