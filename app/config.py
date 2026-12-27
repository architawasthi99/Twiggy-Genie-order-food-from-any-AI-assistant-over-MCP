
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Twiggy Genie API"

    database_url: str = "sqlite:///./twiggy_genie.db"

    jwt_secret: str = "dev-only-change-this-secret"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 1440

    # Firebase phone authentication
    firebase_credentials_path: str | None = None

    # Google authentication
    google_client_id: str | None = None

    # Gemini AI configuration
    gemini_api_key: str | None = None

    # MCP server configuration
    public_base_url: str = "http://localhost:8000"
    mcp_server_url: str = "http://127.0.0.1:8000/mcp"

    # Frontend configuration
    frontend_origin: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
