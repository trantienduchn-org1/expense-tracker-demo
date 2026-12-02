from typing import Any

import pytest
from fastapi.testclient import TestClient


def _post_expense(
    client: TestClient,
    *,
    amount: str,
    category: str,
    spent_on: str,
    note: str = "",
) -> dict[str, Any]:
    response = client.post(
        "/api/expenses",
        json={"amount": amount, "category": category, "spent_on": spent_on, "note": note},
    )
    assert response.status_code == 201
    created: dict[str, Any] = response.json()
    return created


def test_summary_should_aggregate_month_and_preserve_category_order(client: TestClient) -> None:
    # Setup
    _post_expense(client, amount="10.00", category="Food", spent_on="2026-11-05")
    _post_expense(client, amount="5.50", category="Food", spent_on="2026-11-20")
    _post_expense(client, amount="3.25", category="Transport", spent_on="2026-11-12")
    _post_expense(client, amount="100.00", category="Housing", spent_on="2026-10-31")

    # Execute
    response = client.get("/api/summary", params={"month": "2026-11"})

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "month": "2026-11",
        "total": "18.75",
        "categories": [
            {"category": "Food", "total": "15.50"},
            {"category": "Transport", "total": "3.25"},
            {"category": "Housing", "total": "0.00"},
            {"category": "Fun", "total": "0.00"},
            {"category": "Other", "total": "0.00"},
        ],
    }


def test_summary_should_return_zero_totals_when_month_empty(client: TestClient) -> None:
    # Execute
    response = client.get("/api/summary", params={"month": "2026-02"})

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "month": "2026-02",
        "total": "0.00",
        "categories": [
            {"category": "Food", "total": "0.00"},
            {"category": "Transport", "total": "0.00"},
            {"category": "Housing", "total": "0.00"},
            {"category": "Fun", "total": "0.00"},
            {"category": "Other", "total": "0.00"},
        ],
    }


def test_summary_should_respect_month_boundaries(client: TestClient) -> None:
    # Setup
    _post_expense(client, amount="1.00", category="Food", spent_on="2026-01-31")
    _post_expense(client, amount="2.00", category="Food", spent_on="2026-02-01")
    _post_expense(client, amount="3.00", category="Transport", spent_on="2026-02-28")
    _post_expense(client, amount="4.00", category="Housing", spent_on="2026-03-01")

    # Execute
    response = client.get("/api/summary", params={"month": "2026-02"})

    # Assert
    assert response.status_code == 200
    assert response.json()["total"] == "5.00"


def test_summary_should_exclude_deleted_expenses(client: TestClient) -> None:
    # Setup
    _post_expense(client, amount="10.00", category="Food", spent_on="2026-11-10")
    removed = _post_expense(client, amount="4.50", category="Food", spent_on="2026-11-11")
    assert client.delete(f"/api/expenses/{removed['id']}").status_code == 204

    # Execute
    response = client.get("/api/summary", params={"month": "2026-11"})

    # Assert
    assert response.status_code == 200
    assert response.json()["total"] == "10.00"


def test_summary_should_return_422_when_month_missing(client: TestClient) -> None:
    # Execute
    response = client.get("/api/summary")

    # Assert
    assert response.status_code == 422


@pytest.mark.parametrize(
    "month",
    [
        "",
        "2026-13",
        "2026-00",
        "0000-01",
        "26-1",
        "2026-1",
        "2026-11-01",
        "not-a-month",
    ],
)
def test_summary_should_return_422_when_month_invalid(client: TestClient, month: str) -> None:
    # Execute
    response = client.get("/api/summary", params={"month": month})

    # Assert
    assert response.status_code == 422
