from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8080

    # Turneo API Configuration
    turneo_api_url: str
    turneo_api_key: str
    turneo_api_timeout: int = 30

    # OpenAI Configuration
    claude_api_key: str
    claude_model: str
    claude_tokens: int = 500
    claude_temperature: float = 0.3

    # Currency API Configuration
    currency_api_timeout: int = 10

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
