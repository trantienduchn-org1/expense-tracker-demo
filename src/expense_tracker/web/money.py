from decimal import Decimal


def format_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    whole, frac = divmod(abs(cents), 100)
    return f"{sign}{whole}.{frac:02d}"


def decimal_to_cents(amount: Decimal) -> int:
    return int(amount * 100)
