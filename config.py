"""
Configuration module for the Banking System.
Uses Pydantic Settings for environment-based configuration.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import Union


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    IMPORTANT: These default values are placeholders only.
    Copy .env.example to .env and set your actual values.
    """
    
    # Database Configuration
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/banking"
    
    # RabbitMQ Configuration
    RABBITMQ_URL: str = "amqp://guest:guest@localhost:5672/"
    RABBITMQ_EXCHANGE: str = "banking.events"
    
    # JWT Authentication Configuration
    # SECURITY: Generate a strong secret key using: python -c "import secrets; print(secrets.token_urlsafe(32))"
    SECRET_KEY: str = "CHANGE-THIS-TO-A-SECURE-SECRET-KEY-IN-PRODUCTION"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Application Configuration
    APP_NAME: str = "Banking System"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    
    # CORS Configuration
    # Development: Use "*" to allow all origins
    # Production: Set specific domains like "https://yourdomain.com"
    CORS_ORIGINS: Union[str, list[str]] = "http://localhost:3000"
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from comma-separated string or list."""
        if isinstance(v, str):
            # Handle wildcard for all origins
            if v.strip() == "*":
                return ["*"]
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )
    
    def model_post_init(self, __context) -> None:
        """Validate settings after initialization."""
        # Warn if using insecure defaults in production
        if not self.DEBUG:
            if "CHANGE-THIS" in self.SECRET_KEY or self.SECRET_KEY == "your-secret-key-change-in-production":
                raise ValueError(
                    "SECURITY ERROR: You must set a secure SECRET_KEY in production!\n"
                    "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(32))\"\n"
                    "Then add it to your .env file."
                )
            
            if self.DATABASE_URL == "postgresql://user:password@localhost:5432/banking":
                raise ValueError(
                    "DATABASE ERROR: You must set a real DATABASE_URL in production!\n"
                    "Add your database connection string to your .env file."
                )


# Global settings instance
settings = Settings()
