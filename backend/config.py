import os
from pydantic_settings import BaseSettings

# Base directory for the backend
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Settings(BaseSettings):
    upload_dir: str = os.path.join(BASE_DIR, "data/uploads")
    cache_dir: str = os.path.join(BASE_DIR, "data/cache/rendered")
    db_path: str = os.path.join(BASE_DIR, "data/db/main.db")
    vec_db_path: str = os.path.join(BASE_DIR, "data/db/vectors.db")
    embed_cache_path: str = os.path.join(BASE_DIR, "data/embeddings/embed_cache.db")

    ollama_host: str = "http://localhost:11434"
    llm_model: str = "tripolskypetr/qwen3.5-uncensored-aggressive:4b"
    embedding_model: str = "qwen3-embedding:4b"
    embedding_dim: int = 2560
    tokenizer_name: str = "Qwen/Qwen3-4B"

settings = Settings()

# Ensure directories exist
for path in [settings.upload_dir, settings.cache_dir, os.path.dirname(settings.db_path), os.path.dirname(settings.vec_db_path), os.path.dirname(settings.embed_cache_path)]:
    os.makedirs(path, exist_ok=True)