"""Конфигурация приложения (NFR: настройки вынесены в отдельный модуль)."""
import os


class Settings:
    """Настройки сервиса. Значения можно переопределить переменными окружения."""

    def __init__(self) -> None:
        self.SECRET_KEY: str = os.getenv(
            "SECRET_KEY", "practical-work-3-secret-key-change-me-in-production"
        )
        self.ALGORITHM: str = "HS256"
        self.ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


settings = Settings()
