# API Gateway - AgriBlue WaterFlue
# Configuration settings

import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """API Gateway configuration settings"""
    
    # API Info
    app_name: str = "AgriBlue API Gateway"
    app_version: str = "1.0.0"
    api_prefix: str = "/api/v1"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Microservices URLs
    data_collector_url: str = os.getenv("DATA_COLLECTOR_URL", "http://data-collector:8001")
    predictive_ai_url: str = os.getenv("PREDICTIVE_AI_URL", "http://predictive-ai:8002")
    gen_ai_url: str = os.getenv("GEN_AI_URL", "http://gen-ai-assistant:8003")
    
    # Database connection (for direct queries)
    postgres_user: str = os.getenv("POSTGRES_USER", "agriblue_user")
    postgres_password: str = os.getenv("POSTGRES_PASSWORD", "agriblue_password")
    postgres_host: str = os.getenv("POSTGRES_HOST", "postgres")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db: str = os.getenv("POSTGRES_DB", "agriblue_db")
    
    # Alias pour compatibilité avec les nouveaux endpoints
    DB_USER: str = os.getenv("POSTGRES_USER", "agriblue_user")
    DB_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "agriblue_password") 
    DB_HOST: str = os.getenv("POSTGRES_HOST", "postgres")
    DB_PORT: int = int(os.getenv("POSTGRES_PORT", "5432"))
    DB_NAME: str = os.getenv("POSTGRES_DB", "agriblue_db")
    
    @property
    def database_url(self) -> str:
        """Construct PostgreSQL connection URL"""
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    # Cache settings
    cache_ttl_seconds: int = 3600  # 1 hour - data freshness threshold
    
    # HTTP Client settings
    request_timeout: int = 30  # seconds
    max_retries: int = 3
    
    # CORS settings
    cors_origins: list = ["*"]  # TODO: restrict in production
    cors_allow_credentials: bool = True
    cors_allow_methods: list = ["*"]
    cors_allow_headers: list = ["*"]
    
    # JWT Authentication (for future implementation)
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
settings = Settings()
