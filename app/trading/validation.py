import math


def validate_lot(lot: float, minimum: float, maximum: float, step: float) -> str | None:
    if not math.isfinite(lot) or lot <= 0:
        return "Lot size must be a positive number."
    if lot < minimum:
        return f"Lot size is below the broker minimum of {minimum:g}."
    if lot > maximum:
        return f"Lot size exceeds the broker maximum of {maximum:g}."
    steps = (lot - minimum) / step
    if not math.isclose(steps, round(steps), abs_tol=1e-7):
        return f"Lot size must follow the broker volume step of {step:g}."
    return None


def validate_symbol(symbol: str) -> str | None:
    if not symbol.strip():
        return "Trading symbol is required."
    if any(character.isspace() for character in symbol):
        return "Trading symbol cannot contain whitespace."
    return None
