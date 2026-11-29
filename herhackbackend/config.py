"""Application configuration"""

from pydantic_settings import BaseSettings
from pydantic import model_validator
from dotenv import load_dotenv
import os

load_dotenv()

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "sqlite:///./lumio.db"
    )
    
    # Security
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", 
        "lumio-development-only-key"
    )
    
    # API
    API_V1_STR: str = "/api/v1"
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:3000")
    
    # Environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # External APIs
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    APIFY_API_TOKEN: str = os.getenv("APIFY_API_TOKEN", "")

    @model_validator(mode="after")
    def require_production_secret(self):
        if self.ENVIRONMENT.lower() == "production" and (
            not self.SECRET_KEY or self.SECRET_KEY == "lumio-development-only-key"
        ):
            raise ValueError("Set a unique SECRET_KEY when ENVIRONMENT=production")
        return self

settings = Settings()