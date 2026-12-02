import random
from datetime import date, timedelta

from expense_tracker.domain import Category, ExpenseRepository, NewExpense

SAMPLE_NOTES = {
    Category.FOOD: ["Groceries", "Lunch", "Coffee", "Dinner out"],
    Category.TRANSPORT: ["Bus pass", "Taxi", "Fuel"],
    Category.HOUSING: ["Rent", "Electricity", "Internet"],
    Category.FUN: ["Cinema", "Concert", "Board game"],
    Category.OTHER: ["Gift", "Pharmacy", "Haircut"],
}


class Seeder:
    def __init__(self, repository: ExpenseRepository, today: date | None = None) -> None:
        self._repository = repository
        self._today = today or date.today()

    def seed(self, count: int = 20) -> int:
        """Insert sample expenses over the last 90 days; skip when data already exists."""
        if self._repository.list_newest_first():
            return 0
        rng = random.Random(42)
        for _ in range(count):
            category = rng.choice(list(Category))
            self._repository.add(
                NewExpense(
                    amount_cents=rng.randint(300, 12000),
                    category=category,
                    spent_on=self._today - timedelta(days=rng.randint(0, 89)),
                    note=rng.choice(SAMPLE_NOTES[category]),
                )
            )
        return count
