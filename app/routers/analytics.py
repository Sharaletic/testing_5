"""Эндпоинты аналитики: /api/v1/analytics (FR-05)."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.db.memory import InMemoryStore
from app.dependencies import get_current_user, get_store
from app.schemas.subscriptions import AnalyticsResponse
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/expenses", response_model=AnalyticsResponse)
def get_expenses(
    date_from: date = Query(..., description="Начало периода (включительно)"),
    date_to: date = Query(..., description="Конец периода (включительно)"),
    current_user: dict = Depends(get_current_user),
    store: InMemoryStore = Depends(get_store),
) -> dict:
    """Сумма расходов активных подписок за период [date_from, date_to] (FR-05).

    400 возвращается, если date_from больше date_to (RLR-01).
    """
    try:
        total = analytics_service.calculate_expenses(
            store.subscriptions_for_user(current_user["user_id"]),
            date_from,
            date_to,
        )
    except analytics_service.InvalidDateRangeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return {"date_from": date_from, "date_to": date_to, "total_expenses": total}
