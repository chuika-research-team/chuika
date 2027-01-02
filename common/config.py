from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env"),
        extra="ignore",
        env_ignore_empty=True,
    )

    # Параметры БД
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str
    POSTGRES_DB: str
    POSTGRES_PASSWORD: str
    POSTGRES_URL: str

    # Параметры приложения
    # BACKEND_PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    EXTERNAL_API_TOKEN: str
    EXTERNAL_API_URL: str = "https://api.football-data.org/v4"

    # LLM_BASE_URL: str = "http://localhost:8000/v1"
    # MODELS_STORAGE_DIR: str = "/data/models"
    # PREDICTION_TIMEOUT_SEC: int = 240


config = Config()
