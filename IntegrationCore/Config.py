from pydantic_settings import BaseSettings
from typing import Optional, List
from enum import Enum





class Settings(BaseSettings):
    # Project
    PROJECT_NAME: str = "Intelligent Book Management System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:new_strong_password@localhost:5432/bookdb"

    # Security
    SECRET_KEY: str = "cherio#25"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30



    # Optional API Keys for different providers

    HUGGINGFACE_API_KEY: Optional[str] = None
    HUGGINGFACE : str= "huggingface"


    # AI Service Settings
    AI_TIMEOUT: int = 120
    AI_MAX_RETRIES: int = 3
    AI_TEMPERATURE: float = 0.7

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()