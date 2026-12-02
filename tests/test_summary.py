import pytest
from fastapi.testclient import TestClient

from expense_tracker.domain import Category


def test_get_summary_should_return_monthly_totals_in_category_enum_order(
    client: TestClient,
) -> None:
    # Setup
    client.post(
        "/api/expenses",
        json={"amount": "10.00", "category": "Food", "spent_on": "2026-11-30", "note": ""},
    )
    client.post(
        "/api/expenses",
        json={"amount": "5.50", "category": "Food", "spent_on": "2026-11-30", "note": ""},
    )
    client.post(
        "/api/expenses",
        json={"amount": "3.00", "category": "Transport", "spent_on": "2026-12-01", "note": ""},
    )

    # Execute
    response = client.get("/api/summary?month=2026-11")

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "month": "2026-11",
        "total": "15.50",
        "categories": [
            {"category": "Food", "total": "15.50"},
            {"category": "Transport", "total": "0.00"},
            {"category": "Housing", "total": "0.00"},
            {"category": "Fun", "total": "0.00"},
            {"category": "Other", "total": "0.00"},
        ],
    }


def test_get_summary_should_return_zeros_when_month_is_empty(client: TestClient) -> None:
    # Execute
    response = client.get("/api/summary?month=2026-01")

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "month": "2026-01",
        "total": "0.00",
        "categories": [{"category": category.value, "total": "0.00"} for category in Category],
    }


def test_get_summary_should_separate_leap_year_february_from_march(
    client: TestClient,
) -> None:
    # Setup
    client.post(
        "/api/expenses",
        json={"amount": "12.00", "category": "Housing", "spent_on": "2028-02-29", "note": ""},
    )
    client.post(
        "/api/expenses",
        json={"amount": "4.00", "category": "Fun", "spent_on": "2028-03-01", "note": ""},
    )

    # Execute
    feb = client.get("/api/summary?month=2028-02")
    mar = client.get("/api/summary?month=2028-03")

    # Assert
    assert feb.status_code == 200
    assert feb.json()["total"] == "12.00"
    assert mar.status_code == 200
    assert mar.json()["total"] == "4.00"


@pytest.mark.parametrize(
    "query",
    ["", "?month=0000-01", "?month=2026-13", "?month=2026-00", "?month=2026-1", "?month=abc"],
)
def test_get_summary_should_return_422_when_month_missing_or_malformed(
    client: TestClient, query: str
) -> None:
    # Execute
    response = client.get(f"/api/summary{query}")

    # Assert
    assert response.status_code == 422
