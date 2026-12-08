from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse

from expense_tracker.domain import Category, DomainError, ExpenseRepository, ExpenseSort
from expense_tracker.web import export, summary
from expense_tracker.web.schemas import ExpenseIn, ExpenseOut

STATIC_DIR = Path(__file__).parent / "static"


def create_app(repository: ExpenseRepository) -> FastAPI:
    app = FastAPI(title="expense-tracker")
    app.include_router(export.build_router(repository))

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/categories")
    def list_categories() -> list[str]:
        return [category.value for category in Category]

    @app.get("/api/expenses")
    def list_expenses(
        q: str | None = None,
        sort: ExpenseSort = ExpenseSort.DATE_DESC,
    ) -> list[ExpenseOut]:
        return [
            ExpenseOut.from_domain(e) for e in repository.list_newest_first(note_query=q, sort=sort)
        ]

    @app.post("/api/expenses", status_code=201)
    def create_expense(payload: ExpenseIn) -> ExpenseOut:
        try:
            created = repository.add(payload.to_domain())
        except DomainError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return ExpenseOut.from_domain(created)

    @app.delete("/api/expenses/{expense_id}", status_code=204)
    def delete_expense(expense_id: int) -> Response:
        if not repository.delete(expense_id):
            raise HTTPException(status_code=404, detail=f"expense {expense_id} not found")
        return Response(status_code=204)

    app.include_router(summary.build_router(repository))

    return app
