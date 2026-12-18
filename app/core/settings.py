from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator, Field

class Settings(BaseSettings):
    DEBUG: bool = False
    VERSION: str = "1.5.0"
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True)
    DATABASE_URL: str
    TEST_DB_NAME: str = ""
    SECRET_KEY: str = Field(min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    SENTRY_DSN: str | None = None
    WEB_URL_TOKEN: str = ""
    WEB_URL_CREATE: str = ""
    WEB_URL_HABIT: str = "" 
    MEDIA_UPLOAD_DIR: str = "static/uploads/media"
    MEDIA_MAX_UPLOAD_BYTES: int = 50 * 1024 * 1024  # 50 MB
    ANTHROPIC_API_KEY: str | None = None
    ANTHROPIC_MODEL: str = "claude-haiku-5-5"

    @field_validator("SECRET_KEY")
    @classmethod
    def check_secret_key(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY is missing or too short (min 32 characters).")
        return v
    
    @field_validator("DATABASE_URL")
    @classmethod
    def check_database_url(cls, v: str) -> str:
        if not v:
            raise ValueError(
                "DATABASE_URL is missing! If you are deploying to a cloud provider "
                "(like Railway, Render, etc.), you MUST set the DATABASE_URL environment "
                "variable in their dashboard. The .env file is NOT uploaded to the cloud."
            )
        if v.startswith('"') or v.startswith("'"):
            raise ValueError(
                        "DATABASE_URL should NOT start with quotation marks. "
                        "Remove the quotes from your environment variables in your cloud dashboard."
                    )
        
        if v.startswith("postgres://"):
            v = v.replace("postgres://", "postgresql+asyncpg://", 1)
        elif v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
            v = v.replace("postgresql://", "postgresql+asyncpg://", 1)
        
        if "sslmode=require" in v:
            v = v.replace("sslmode=require", "ssl=require")
            
        if "channel_binding=require" in v:
            v = v.replace("&channel_binding=require", "")
            v = v.replace("channel_binding=require&", "")
            v = v.replace("?channel_binding=require", "")
        return v
    
settings = Settings()  # type: ignore[call-arg]
