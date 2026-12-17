"""Юнит-тесты бизнес-логики аналитики за период (FR-05)."""
from datetime import date

import pytest

from app.services import analytics_service


def _sub(amount: float, period: str, start: date, status: str = "active") -> dict:
    return {"amount": amount, "period": period, "start_date": start, "status": status}


def test_calculate_expenses_empty_list_returns_zero():
    total = analytics_service.calculate_expenses([], date(2026, 1, 1), date(2026, 1, 31))

    assert total == 0.0


def test_calculate_expenses_counts_only_active_subscriptions():
    subs = [
        _sub(10.0, "month", date(2026, 1, 1), status="active"),
        _sub(50.0, "month", date(2026, 1, 1), status="deleted"),  # не учитывается
        _sub(70.0, "month", date(2026, 1, 1), status="paused"),  # не учитывается
    ]

    total = analytics_service.calculate_expenses(subs, date(2026, 1, 1), date(2026, 1, 31))

    assert total == 10.0


def test_week_subscription_two_charges_in_two_weeks():
    subs = [_sub(100.0, "week", date(2026, 1, 1))]  # списания: 1 и 8 января

    total = analytics_service.calculate_expenses(subs, date(2026, 1, 1), date(2026, 1, 14))

    assert total == 200.0


def test_month_subscription_charges_in_full_year():
    subs = [_sub(300.0, "month", date(2026, 1, 1))]  # 12 списаний за год

    total = analytics_service.calculate_expenses(subs, date(2026, 1, 1), date(2026, 12, 31))

    assert total == 3600.0


def test_year_subscription_single_charge_in_range():
    subs = [_sub(1200.0, "year", date(2025, 6, 15))]  # в 2026 списание только 15 июня

    total = analytics_service.calculate_expenses(subs, date(2026, 1, 1), date(2026, 12, 31))

    assert total == 1200.0


def test_charges_before_period_are_not_counted():
    subs = [_sub(100.0, "month", date(2026, 1, 1))]  # списания 1 числа каждого месяца

    total = analytics_service.calculate_expenses(subs, date(2026, 6, 2), date(2026, 6, 30))

    assert total == 0.0  # списание 1 июня не входит в диапазон


def test_month_end_clamping_jan31_to_feb():
    subs = [_sub(100.0, "month", date(2026, 1, 31))]  # 31.01 -> 28.02 -> 31.03

    total = analytics_service.calculate_expenses(subs, date(2026, 1, 1), date(2026, 3, 31))

    assert total == 300.0


def test_boundaries_are_inclusive():
    subs = [_sub(100.0, "week", date(2026, 1, 1))]  # списания: 1, 8, 15 января

    total = analytics_service.calculate_expenses(subs, date(2026, 1, 8), date(2026, 1, 15))

    assert total == 200.0  # 8 и 15 января включаются


def test_expenses_are_rounded_to_cents():
    subs = [_sub(0.105, "month", date(2026, 1, 1)), _sub(0.105, "month", date(2026, 1, 1))]

    total = analytics_service.calculate_expenses(subs, date(2026, 1, 1), date(2026, 1, 31))

    assert total == 0.21


def test_calculate_expenses_invalid_range_raises():
    subs = [_sub(10.0, "month", date(2026, 1, 1))]

    with pytest.raises(analytics_service.InvalidDateRangeError):
        analytics_service.calculate_expenses(subs, date(2026, 2, 1), date(2026, 1, 1))


def test_count_charges_invalid_range_raises():
    with pytest.raises(analytics_service.InvalidDateRangeError):
        analytics_service.count_charges_in_range(
            date(2026, 1, 1), "month", date(2026, 2, 1), date(2026, 1, 1)
        )


def test_next_billing_date_unknown_period_raises():
    with pytest.raises(ValueError):
        analytics_service.next_billing_date(date(2026, 1, 1), "day")


def test_next_billing_date_year():
    assert analytics_service.next_billing_date(date(2026, 6, 15), "year") == date(2027, 6, 15)
