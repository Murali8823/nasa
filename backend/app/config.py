import os
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    

    
    # Application settings
    app_name: str = Field(default="NASA Earth Observation AI Dashboard API", env="APP_NAME")
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # NASA API settings
    nasa_api_key: Optional[str] = Field(default=None, env="NASA_API_KEY")
    nasa_earthdata_username: Optional[str] = Field(default=None, env="NASA_EARTHDATA_USERNAME")
    nasa_earthdata_password: Optional[str] = Field(default=None, env="NASA_EARTHDATA_PASSWORD")
    nasa_power_api_url: str = Field(default="https://power.larc.nasa.gov/api", env="NASA_POWER_API_URL")
    nasa_ges_disc_url: str = Field(default="https://disc.gsfc.nasa.gov", env="NASA_GES_DISC_URL")
    
    # Google Gemini API settings
    gemini_api_key: Optional[str] = Field(default=None, env="GEMINI_API_KEY")
    google_gemini_api_key: Optional[str] = Field(default=None, env="GOOGLE_GEMINI_API_KEY")
    google_gemini_model: str = Field(default="gemini-pro", env="GOOGLE_GEMINI_MODEL")
    
    # Database settings
    database_url: Optional[str] = Field(default=None, env="DATABASE_URL")
    redis_url: str = Field(default="redis://localhost:6379", env="REDIS_URL")
    
    # Firebase settings
    firebase_project_id: Optional[str] = Field(default=None, env="FIREBASE_PROJECT_ID")
    firebase_private_key_id: Optional[str] = Field(default=None, env="FIREBASE_PRIVATE_KEY_ID")
    firebase_private_key: Optional[str] = Field(default=None, env="FIREBASE_PRIVATE_KEY")
    firebase_client_email: Optional[str] = Field(default=None, env="FIREBASE_CLIENT_EMAIL")
    firebase_client_id: Optional[str] = Field(default=None, env="FIREBASE_CLIENT_ID")
    
    # API settings
    api_rate_limit: int = Field(default=100, env="API_RATE_LIMIT")  # requests per minute
    api_timeout: int = Field(default=60, env="API_TIMEOUT")  # seconds
    max_retries: int = Field(default=3, env="MAX_RETRIES")
    
    # CORS settings
    cors_origins: list = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        env="CORS_ORIGINS"
    )
    
    # Logging settings
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        env="LOG_FORMAT"
    )
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": False,
        "extra": "ignore"
    }

    @property
    def nasa_api_configured(self) -> bool:
        """Check if NASA API key is configured"""
        return bool(self.nasa_api_key)
    
    @property
    def nasa_credentials_configured(self) -> bool:
        """Check if NASA credentials are configured"""
        return bool(self.nasa_earthdata_username and self.nasa_earthdata_password)
    
    @property
    def gemini_configured(self) -> bool:
        """Check if Google Gemini API is configured"""
        return bool(self.gemini_api_key or self.google_gemini_api_key)
    
    @property
    def firebase_configured(self) -> bool:
        """Check if Firebase is configured"""
        return bool(
            self.firebase_project_id and 
            self.firebase_private_key and 
            self.firebase_client_email
        )


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings"""
    return settings