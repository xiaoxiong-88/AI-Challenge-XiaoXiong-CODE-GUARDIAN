import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Code-Guardian"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # GitHub
    GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")
    GITHUB_WEBHOOK_SECRET: str = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    GITHUB_API_BASE: str = "https://api.github.com"

    # ZhipuAI (GLM-4.6)
    ZHIPU_API_KEY: str = os.getenv("ZHIPU_API_KEY", "")
    ZHIPU_MODEL: str = "glm-4"
    ZHIPU_TEMPERATURE: float = 0.7
    ZHIPU_MAX_TOKENS: int = 4000

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://user:password@localhost:5432/code_guardian"
    )

    # Vector Database
    VECTORDB_PATH: str = os.getenv("VECTORDB_PATH", "./data/vectordb")
    VECTORDB_TYPE: str = os.getenv("VECTORDB_TYPE", "chroma")
    
    # Pinecone Configuration
    PINECONE_API_KEY: str = os.getenv("PINECONE_API_KEY", "")
    PINECONE_HOST: str = os.getenv("PINECONE_HOST", "")
    PINECONE_INDEX: str = os.getenv("PINECONE_INDEX", "code-guardian")
    PINECONE_DIMENSIONS: int = int(os.getenv("PINECONE_DIMENSIONS", "1024"))
    PINECONE_METRIC: str = os.getenv("PINECONE_METRIC", "cosine")

    # Review Settings
    MAX_DIFF_SIZE: int = 50000  # chars
    REVIEW_TIMEOUT: int = 600  # seconds
    PARALLEL_AGENTS: bool = True

    # API Settings
    API_PORT: int = 8000
    API_HOST: str = "0.0.0.0"


settings = Settings()
