import csv
import io
from typing import Any

import pytest
from fastapi.testclient import TestClient

VALID: dict[str, Any] = {
    "amount": "12.50",
    "category": "Food",
    "spent_on": "2026-11-20",
    "note": "Lunch",
}


def test_create_expense_should_return_amount_as_decimal_string(client: TestClient) -> None:
    # Execute
    response = client.post("/api/expenses", json=VALID)

    # Assert
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "amount": "12.50",
        "category": "Food",
        "spent_on": "2026-11-20",
        "note": "Lunch",
    }


def test_list_expenses_should_return_newest_date_first(client: TestClient) -> None:
    # Setup
    for day in ("2026-11-01", "2026-11-30", "2026-11-15"):
        client.post("/api/expenses", json={**VALID, "spent_on": day})

    # Execute
    response = client.get("/api/expenses")

    # Assert
    assert [e["spent_on"] for e in response.json()] == ["2026-11-30", "2026-11-15", "2026-11-01"]


def test_list_expenses_should_return_amount_as_decimal_string(client: TestClient) -> None:
    # Setup
    client.post("/api/expenses", json={**VALID, "amount": "7"})

    # Execute
    response = client.get("/api/expenses")

    # Assert
    assert [e["amount"] for e in response.json()] == ["7.00"]


def test_delete_expense_should_remove_it(client: TestClient) -> None:
    # Setup
    created = client.post("/api/expenses", json=VALID).json()

    # Execute
    response = client.delete(f"/api/expenses/{created['id']}")

    # Assert
    assert response.status_code == 204
    assert client.get("/api/expenses").json() == []


def test_delete_expense_should_return_404_when_missing(client: TestClient) -> None:
    # Execute
    response = client.delete("/api/expenses/999")

    # Assert
    assert response.status_code == 404


@pytest.mark.parametrize(
    "override",
    [
        {"amount": "0"},
        {"amount": "-3.00"},
        {"amount": "1.234"},
        {"amount": "abc"},
        {"category": "Gadgets"},
        {"spent_on": "20-11-2026"},
        {"note": "x" * 201},
    ],
)
def test_create_expense_should_return_422_when_input_invalid(
    client: TestClient, override: dict[str, Any]
) -> None:
    # Execute
    response = client.post("/api/expenses", json={**VALID, **override})

    # Assert
    assert response.status_code == 422
    assert client.get("/api/expenses").json() == []


def test_create_expense_should_return_422_when_field_missing(client: TestClient) -> None:
    # Execute
    response = client.post("/api/expenses", json={"amount": "5.00"})

    # Assert
    assert response.status_code == 422


def test_index_should_serve_page(client: TestClient) -> None:
    # Execute
    response = client.get("/")

    # Assert
    assert response.status_code == 200
    assert "Expense tracker" in response.text


def test_categories_should_list_fixed_set(client: TestClient) -> None:
    # Execute
    response = client.get("/api/categories")

    # Assert
    assert response.json() == ["Food", "Transport", "Housing", "Fun", "Other"]


def test_export_csv_should_return_inclusive_range_oldest_first(client: TestClient) -> None:
    # Setup
    for day, amount in (("2026-12-01", "30.00"), ("2026-11-15", "20.00"), ("2026-11-01", "10.00")):
        client.post("/api/expenses", json={**VALID, "spent_on": day, "amount": amount})

    # Execute
    response = client.get("/api/export.csv?start=2026-11-01&end=2026-11-15")

    # Assert
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert (
        response.headers["content-disposition"]
        == 'attachment; filename="expenses-2026-11-01-2026-11-15.csv"'
    )
    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows == [
        ["date", "category", "amount", "note"],
        ["2026-11-01", "Food", "10.00", "Lunch"],
        ["2026-11-15", "Food", "20.00", "Lunch"],
    ]


def test_export_csv_should_return_header_only_when_no_expenses_in_range(
    client: TestClient,
) -> None:
    # Setup
    client.post("/api/expenses", json={**VALID, "spent_on": "2026-10-01"})

    # Execute
    response = client.get("/api/export.csv?start=2026-11-01&end=2026-11-01")

    # Assert
    assert response.status_code == 200
    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows == [["date", "category", "amount", "note"]]


@pytest.mark.parametrize(
    "query",
    [
        "start=2026-11-16&end=2026-11-15",
        "start=2026-11-01",
        "end=2026-11-15",
        "start=bad&end=2026-11-15",
        "start=2026-11-01&end=20-11-2026",
    ],
)
def test_export_csv_should_return_422_when_range_invalid(client: TestClient, query: str) -> None:
    # Execute
    response = client.get(f"/api/export.csv?{query}")

    # Assert
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("raw_note", "expected_note"),
    [
        ("=SUM(A1)", "'=SUM(A1)"),
        ("+1", "'+1"),
        ("-5 refund", "'-5 refund"),
        ("@x", "'@x"),
        ("\tindented", "'\tindented"),
        ("\rcarriage", "'\rcarriage"),
        ("plain", "plain"),
        ('a, "b"\nc', 'a, "b"\nc'),
    ],
)
def test_export_csv_should_neutralize_formulas_and_round_trip_special_chars(
    client: TestClient, raw_note: str, expected_note: str
) -> None:
    # Setup
    client.post("/api/expenses", json={**VALID, "note": raw_note})

    # Execute
    response = client.get("/api/export.csv?start=2026-11-20&end=2026-11-20")

    # Assert
    assert response.status_code == 200
    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows[1][3] == expected_note


def test_index_should_include_export_csv_controls(client: TestClient) -> None:
    # Execute
    response = client.get("/")

    # Assert
    assert response.status_code == 200
    assert 'action="/api/export.csv"' in response.text
    assert "Export CSV" in response.text
