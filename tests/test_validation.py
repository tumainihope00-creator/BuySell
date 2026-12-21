
from app.trading.validation import validate_lot, validate_symbol


def test_valid_symbol():
    assert validate_symbol("XAUUSD") is None


def test_invalid_symbol():
    assert validate_symbol("") is not None
    assert validate_symbol("EUR USD") is not None


def test_lot_validation():
    assert validate_lot(0.02, 0.01, 100, 0.01) is None
    assert validate_lot(0.005, 0.01, 100, 0.01) is not None
    assert validate_lot(0.015, 0.01, 100, 0.01) is not None
