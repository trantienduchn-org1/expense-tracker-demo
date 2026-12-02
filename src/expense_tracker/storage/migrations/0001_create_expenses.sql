CREATE TABLE expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    category TEXT NOT NULL,
    spent_on TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT ''
);

CREATE INDEX idx_expenses_spent_on ON expenses (spent_on);
