from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application Settings loaded from environment variables or .env file.
    
    Primary database is PostgreSQL. LLM configuration is excluded during Phase 1.
    """

    # Server Configuration
    PROJECT_NAME: str = "REVIVE — Autonomous Revenue Recovery Intelligence"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Primary Database Configuration (PostgreSQL)
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/revive_db"

    # Razorpay Test Mode Placeholders (Full HMAC validation in Razorpay Phase)
    RAZORPAY_KEY_ID: Optional[str] = None
    RAZORPAY_KEY_SECRET: Optional[str] = None
    RAZORPAY_WEBHOOK_SECRET: Optional[str] = None

    # Development Security Controls
    # Explicitly permits simulated unauthenticated webhooks ONLY during initial architecture phases.
    DEV_SIMULATED_WEBHOOKS_ENABLED: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
