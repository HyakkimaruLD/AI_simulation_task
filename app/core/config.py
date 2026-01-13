from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://subscription_user:subscription_pass@localhost:5432/subscription_db"
    
    REDIS_URL: str = "redis://localhost:6379/0"
    
    INTERNAL_SERVICE_TOKEN: str = "dev-internal-token-123456"
    ADMIN_TOKEN: str = "dev-admin-token-123456"
    
    BASE_CREDIT_RATE: int = 10000
    CACHE_TTL: int = 300
    
    APP_NAME: str = "Subscription & Credits System"
    DEBUG: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
