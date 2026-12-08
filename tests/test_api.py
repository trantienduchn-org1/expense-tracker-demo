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


@pytest.mark.parametrize("query", ["coffee", "COFFEE"])
def test_list_expenses_should_filter_by_case_insensitive_note_substring(
    client: TestClient, query: str
) -> None:
    # Setup
    client.post("/api/expenses", json={**VALID, "spent_on": "2026-11-05", "note": "Iced coffee"})
    client.post("/api/expenses", json={**VALID, "spent_on": "2026-11-20", "note": "Coffee shop"})
    client.post("/api/expenses", json={**VALID, "spent_on": "2026-11-25", "note": "Groceries"})

    # Execute
    response = client.get("/api/expenses", params={"q": query})

    # Assert
    assert response.status_code == 200
    assert [e["note"] for e in response.json()] == ["Coffee shop", "Iced coffee"]


def test_list_expenses_should_return_empty_list_when_note_query_has_no_match(
    client: TestClient,
) -> None:
    # Setup
    client.post("/api/expenses", json={**VALID, "note": "Groceries"})

    # Execute
    response = client.get("/api/expenses", params={"q": "nonexistent"})

    # Assert
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    ("query", "expected_notes"),
    [
        ("%", ["50% off lunch"]),
        ("_", ["taxi_ride"]),
        ("\\", ["a\\b"]),
    ],
)
def test_list_expenses_should_match_special_characters_literally(
    client: TestClient, query: str, expected_notes: list[str]
) -> None:
    # Setup
    client.post("/api/expenses", json={**VALID, "note": "50% off lunch"})
    client.post("/api/expenses", json={**VALID, "note": "taxi_ride"})
    client.post("/api/expenses", json={**VALID, "note": "a\\b"})
    client.post("/api/expenses", json={**VALID, "note": "plain note"})

    # Execute
    response = client.get("/api/expenses", params={"q": query})

    # Assert
    assert response.status_code == 200
    assert [e["note"] for e in response.json()] == expected_notes


@pytest.mark.parametrize("url", ["/api/expenses", "/api/expenses?q=", "/api/expenses?q=%20%20"])
def test_list_expenses_should_return_all_newest_first_when_query_omitted_or_blank(
    client: TestClient, url: str
) -> None:
    # Setup
    client.post("/api/expenses", json={**VALID, "spent_on": "2026-11-01", "note": "First"})
    client.post("/api/expenses", json={**VALID, "spent_on": "2026-11-15", "note": "Second"})

    # Execute
    response = client.get(url)

    # Assert
    assert response.status_code == 200
    assert [e["note"] for e in response.json()] == ["Second", "First"]


@pytest.mark.parametrize(
    ("params", "expected_notes"),
    [
        ({}, ["B", "C", "A"]),
        ({"sort": "date_desc"}, ["B", "C", "A"]),
        ({"sort": "date_asc"}, ["A", "C", "B"]),
        ({"sort": "amount_desc"}, ["A", "C", "B"]),
        ({"sort": "amount_asc"}, ["B", "C", "A"]),
    ],
)
def test_list_expenses_should_sort_by_requested_order(
    client: TestClient, params: dict[str, str], expected_notes: list[str]
) -> None:
    # Setup
    for amount, spent_on, note in (
        ("25.00", "2026-11-10", "A"),
        ("5.00", "2026-11-20", "B"),
        ("12.50", "2026-11-15", "C"),
    ):
        client.post(
            "/api/expenses",
            json={**VALID, "amount": amount, "spent_on": spent_on, "note": note},
        )

    # Execute
    response = client.get("/api/expenses", params=params)

    # Assert
    assert response.status_code == 200
    assert [e["note"] for e in response.json()] == expected_notes


@pytest.mark.parametrize(
    ("sort", "expected_notes"),
    [
        ("amount_desc", ["Coffee beans", "Iced coffee"]),
        ("amount_asc", ["Iced coffee", "Coffee beans"]),
        ("date_asc", ["Coffee beans", "Iced coffee"]),
    ],
)
def test_list_expenses_should_combine_note_query_and_sort(
    client: TestClient, sort: str, expected_notes: list[str]
) -> None:
    # Setup
    for spent_on, amount, note in (
        ("2026-11-05", "18.00", "Coffee beans"),
        ("2026-11-20", "4.50", "Iced coffee"),
        ("2026-11-25", "99.00", "Rent"),
    ):
        client.post(
            "/api/expenses",
            json={**VALID, "spent_on": spent_on, "amount": amount, "note": note},
        )

    # Execute
    response = client.get("/api/expenses", params={"q": "coffee", "sort": sort})

    # Assert
    assert response.status_code == 200
    assert [e["note"] for e in response.json()] == expected_notes


@pytest.mark.parametrize(
    "url",
    [
        "/api/expenses?sort=invalid",
        "/api/expenses?sort=",
        "/api/expenses?sort=DATE_DESC",
    ],
)
def test_list_expenses_should_return_422_when_sort_invalid(client: TestClient, url: str) -> None:
    # Execute
    response = client.get(url)

    # Assert
    assert response.status_code == 422
