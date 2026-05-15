import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "HVNH Multi-Agent System"
    API_V1_STR: str = "/api/v1"
    
    # Security API Key for n8n & Internal Tools
    API_KEY_NAME: str = "X-API-Key"
    N8N_API_KEY: str = "BAV_Secret_2026_###"  # Bạn hãy đổi mã này sau khi deploy thực tế

    
    # Database
    DATABASE_URL: str
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # ChromaDB
    CHROMA_DB_HOST: str
    CHROMA_DB_PORT: int
    
    # Collection Name Convention: BAV_PascalCase
    COLLECTION_KNOWLEDGE: str = "BAV_Knowledge_Base"
    COLLECTION_REGULATIONS: str = "BAV_Regulations"
    COLLECTION_ACADEMIC: str = "BAV_Academic_Sources"
    COLLECTION_IT_KNOWLEDGE: str = "BAV_IT_Knowledge_Base"
    COLLECTION_EVENTS: str = "BAV_Events"
    COLLECTION_SCHOLARSHIPS: str = "BAV_Scholarships"
    COLLECTION_RESEARCH: str = "BAV_Research_Papers"
    COLLECTION_JOB_JD: str = "BAV_Job_JD_Cache"
    COLLECTION_CV_CACHE: str = "BAV_User_CV_Cache"
    
    # MinIO
    MINIO_ENDPOINT: str
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    MINIO_BUCKET_NAME: str = "hvnh-documents"
    MINIO_SECURE: bool = False

    # OpenAI / LLM
    OPENAI_API_KEY: str | None = None
    
    # Tavily (Web Search)
    TAVILY_API_KEY: str | None = None
    
    # n8n Webhook URLs
    N8N_SCRAPE_WEBHOOK_URL: str | None = None
    N8N_SEND_EMAIL_WEBHOOK_URL: str | None = None
    
    # LangSmith
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_PROJECT: str = "hvnh-multiagent"
    LANGSMITH_API_KEY: str | None = None

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

settings = Settings()
