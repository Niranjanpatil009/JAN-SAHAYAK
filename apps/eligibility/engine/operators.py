"""Comparison operators. One function used by the engine AND by the scheme API filters (so there is a single implementation)."""
from decimal import Decimal


def to_number(x):
    """Returns a float for ints/floats/Decimals/numeric strings, else None. Booleans are NOT numbers."""
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float, Decimal)):
        return float(x)
    if isinstance(x, str):
        try:
            return float(x.strip())
        except ValueError:
            return None
    return None


def _numeric(v):
    return to_number(v) is not None and not isinstance(v, (str, bool))


def apply_operator(operator, expected, actual):
    """True / False. Raises ValueError when the citizen's value cannot be compared (the engine reports that as INVALID).
    The kind of comparison (number or text) is decided by the RULE's expected value, so no field table is needed."""
    if operator in ("gte", "lte", "between"):
        a = to_number(actual)
        if a is None:
            raise ValueError("a number is needed")
        if operator == "between":
            return float(expected[0]) <= a <= float(expected[1])
        return a >= float(expected) if operator == "gte" else a <= float(expected)
    if operator in ("eq", "ne"):
        if _numeric(expected):
            a = to_number(actual)
            if a is None:
                raise ValueError("a number is needed")
            same = a == float(expected)
        else:
            same = str(actual) == str(expected)
        return same if operator == "eq" else not same
    if operator in ("in", "not_in"):
        items = list(expected)
        if items and all(_numeric(i) for i in items):
            a = to_number(actual)
            if a is None:
                raise ValueError("a number is needed")
            found = a in [float(i) for i in items]
        else:
            found = str(actual) in [str(i) for i in items]
        return found if operator == "in" else not found
    raise ValueError(f"unknown operator {operator!r}")
