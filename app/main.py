"""Точка входа приложения: сборка FastAPI-приложения (NFR-02, NFR-03, RLR-01)."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.routers import analytics, auth, subscriptions

API_V1_PREFIX = "/api/v1"  # NFR-03: версионирование всех эндпоинтов


def create_app() -> FastAPI:
    """Фабрика приложения: подключает роутеры и обработчики ошибок."""
    app = FastAPI(
        title="Subscription Manager API",
        description="Сервис управления подписками и аналитики расходов (ПР3, часть 2)",
        version="1.0.0",
    )

    app.include_router(auth.router, prefix=API_V1_PREFIX)
    app.include_router(subscriptions.router, prefix=API_V1_PREFIX)
    app.include_router(analytics.router, prefix=API_V1_PREFIX)

    @app.exception_handler(RequestValidationError)
    async def validation_to_400_handler(request: Request, exc: RequestValidationError):
        """RLR-01, NFR-02: ошибки валидации возвращают 400 (а не 500/422 по умолчанию)."""
        errors = [
            {"loc": list(err.get("loc", [])), "msg": err.get("msg", ""), "type": err.get("type", "")}
            for err in exc.errors()
        ]
        return JSONResponse(status_code=400, content={"detail": errors})

    return app


app = create_app()
