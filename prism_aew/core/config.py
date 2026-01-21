from dotenv import load_dotenv
load_dotenv()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ========================
    # Environment
    # ========================
    env: str = "local"

    # ========================
    # Logging
    # ========================
    log_level: str = "INFO"

    # ========================
    # Redis
    # ========================
    redis_host: str = "redis"
    redis_port: int = 6379

    # ========================
    # Postgres
    # ========================
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_db: str = "prism_aew"
    postgres_user: str = "prism"
    postgres_password: str = "prism"

    # ========================
    # GDELT
    # ========================
    gdelt_query: str
    gdelt_max_records: int = 25

    # ========================
    # Ingestor
    # ========================
    ingestor_poll_seconds: int = 60

    model_config = SettingsConfigDict(env_file=".env")

    @property
    def redis_dsn(self) -> str:
        return f"redis://{self.redis_host}:{self.redis_port}/0"

    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
