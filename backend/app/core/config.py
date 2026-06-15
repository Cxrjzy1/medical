from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Medical QA Backend"
    app_env: str = "local"
    debug: bool = True
    api_prefix: str = "/api/v1"

    database_url: str = "mysql+pymysql://medical:medical@localhost:3306/medical_qa?charset=utf8mb4"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = Field(default="change-me-before-production")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    dify_base_url: str = "http://localhost/v1"
    dify_api_key: str = ""
    dify_timeout_seconds: float = 60
    llm_provider: str = "dify"

    amap_api_key: str = ""
    amap_static_map_key: str = ""
    amap_place_radius: int = 3000

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]


settings = Settings()
