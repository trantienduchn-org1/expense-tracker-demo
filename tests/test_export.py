import csv
import io

import pytest
from fastapi.testclient import TestClient


def _post_expense(
    client: TestClient,
    *,
    amount: str = "10.00",
    category: str = "Food",
    spent_on: str = "2026-11-15",
    note: str = "",
) -> None:
    response = client.post(
        "/api/expenses",
        json={
            "amount": amount,
            "category": category,
            "spent_on": spent_on,
            "note": note,
        },
    )
    assert response.status_code == 201


def _parse_csv(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text, newline="")))


def test_export_csv_should_return_inclusive_range_oldest_first_with_headers(
    client: TestClient,
) -> None:
    # Setup
    _post_expense(client, amount="7", category="Food", spent_on="2026-11-01", note="Coffee")
    _post_expense(client, amount="12.50", category="Transport", spent_on="2026-11-15", note="Bus")
    _post_expense(client, amount="3.05", category="Fun", spent_on="2026-11-15", note="Movie")
    _post_expense(client, amount="100.00", category="Housing", spent_on="2026-11-30", note="Rent")
    _post_expense(client, amount="9.99", category="Other", spent_on="2026-10-31", note="Before")
    _post_expense(client, amount="9.99", category="Other", spent_on="2026-12-01", note="After")

    # Execute
    response = client.get("/api/export.csv?start=2026-11-01&end=2026-11-30")

    # Assert
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "charset=utf-8" in response.headers["content-type"].lower()
    assert (
        response.headers["content-disposition"]
        == 'attachment; filename="expenses-2026-11-01-2026-11-30.csv"'
    )
    assert _parse_csv(response.text) == [
        ["date", "category", "amount", "note"],
        ["2026-11-01", "Food", "7.00", "Coffee"],
        ["2026-11-15", "Transport", "12.50", "Bus"],
        ["2026-11-15", "Fun", "3.05", "Movie"],
        ["2026-11-30", "Housing", "100.00", "Rent"],
    ]


def test_export_csv_should_return_matching_rows_when_single_day_range(
    client: TestClient,
) -> None:
    # Setup
    _post_expense(client, amount="7", category="Food", spent_on="2026-11-01", note="Coffee")
    _post_expense(client, amount="12.50", category="Transport", spent_on="2026-11-15", note="Bus")
    _post_expense(client, amount="3.05", category="Fun", spent_on="2026-11-15", note="Movie")

    # Execute
    response = client.get("/api/export.csv?start=2026-11-15&end=2026-11-15")

    # Assert
    assert response.status_code == 200
    assert _parse_csv(response.text) == [
        ["date", "category", "amount", "note"],
        ["2026-11-15", "Transport", "12.50", "Bus"],
        ["2026-11-15", "Fun", "3.05", "Movie"],
    ]


def test_export_csv_should_return_header_only_when_range_empty(client: TestClient) -> None:
    # Setup
    _post_expense(client, spent_on="2026-11-15", note="Bus")

    # Execute
    response = client.get("/api/export.csv?start=2025-01-01&end=2025-01-31")

    # Assert
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert (
        response.headers["content-disposition"]
        == 'attachment; filename="expenses-2025-01-01-2025-01-31.csv"'
    )
    assert _parse_csv(response.text) == [["date", "category", "amount", "note"]]


def test_export_csv_should_prefix_formula_injection_notes_with_single_quote(
    client: TestClient,
) -> None:
    # Setup
    notes = [
        "=SUM(A1:A2)",
        "+1+1",
        "-2+3",
        "@cmd",
        "\tleading tab",
        "\rleading cr",
        "Lunch",
    ]
    for note in notes:
        _post_expense(client, spent_on="2026-11-10", note=note)

    # Execute
    response = client.get("/api/export.csv?start=2026-11-01&end=2026-11-30")

    # Assert
    assert response.status_code == 200
    parsed = _parse_csv(response.text)
    assert [row[3] for row in parsed[1:]] == [
        "'=SUM(A1:A2)",
        "'+1+1",
        "'-2+3",
        "'@cmd",
        "'\tleading tab",
        "'\rleading cr",
        "Lunch",
    ]


def test_export_csv_should_quote_commas_quotes_and_newlines(client: TestClient) -> None:
    # Setup
    notes = [
        "Coffee, cake",
        'Said "hi"',
        "Line 1\nLine 2",
    ]
    for note in notes:
        _post_expense(client, spent_on="2026-11-12", note=note)

    # Execute
    response = client.get("/api/export.csv?start=2026-11-01&end=2026-11-30")

    # Assert
    assert response.status_code == 200
    assert '"Coffee, cake"' in response.text
    assert '"Said ""hi"""' in response.text
    assert '"Line 1\nLine 2"' in response.text
    parsed = _parse_csv(response.text)
    assert [row[3] for row in parsed[1:]] == notes


@pytest.mark.parametrize(
    "query",
    [
        "",
        "start=2026-11-01",
        "end=2026-11-30",
        "start=2026-02-30&end=2026-03-01",
        "start=26-1-1&end=2026-01-02",
        "start=123456&end=2026-01-02",
        "start=not-a-date&end=2026-01-02",
        "start=&end=2026-01-02",
        "start=20261101&end=2026-11-30",
        "start=2026-11-01&end=2026-02-30",
        "start=2026-11-01&end=123456",
        "start=2026-11-30&end=2026-11-01",
    ],
)
def test_export_csv_should_return_422_when_query_invalid(
    client: TestClient,
    query: str,
) -> None:
    # Execute
    path = f"/api/export.csv?{query}" if query else "/api/export.csv"
    response = client.get(path)

    # Assert
    assert response.status_code == 422


def test_index_should_include_export_csv_controls(client: TestClient) -> None:
    # Execute
    response = client.get("/")

    # Assert
    assert response.status_code == 200
    assert 'id="export-form"' in response.text
    assert 'id="export-start"' in response.text
    assert 'id="export-end"' in response.text
    assert "Export CSV" in response.text
