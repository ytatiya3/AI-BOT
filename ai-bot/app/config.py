from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 60
    SYNC_DATABASE_URL: str
    gemini_api_key: str  
    openai_api_key: str  

    class Config:
        env_file = ".env"

settings = Settings()
