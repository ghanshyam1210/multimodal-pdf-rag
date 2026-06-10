from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    qdrant_url: str
    qdrant_api_key: str
    qdrant_collection: str = "pdf_multimodal_rag"

    openrouter_api_key: str
    openrouter_model: str = "openai/gpt-oss-120b:free"

    embedding_model: str = "BAAI/bge-small-en-v1.5"

    enable_vision: bool = False
    vision_model: str = "HuggingFaceTB/SmolVLM-500M-Instruct"

    ocr_space_api_key: str

    # Optional Hugging Face token
    hf_token: Optional[str] = None

    upload_dir: str = "storage/uploads"
    extracted_image_dir: str = "storage/extracted_images"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()