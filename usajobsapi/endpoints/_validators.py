"""Reusable validators for endpoint query parameters."""

from usajobsapi.utils import _is_inrange


def isvalid_pay_grade(value: str | None) -> str | None:
    """Validate a GS pay grade and normalize it to two digits (e.g. `"7"` -> `"07"`)."""
    if value is None:
        return None
    if value.isdigit() and _is_inrange(int(value), 1, 15):
        return f"{int(value):02d}"
    raise ValueError(f"{value} must be a GS pay grade (01-15)")


def isvalid_pos_sensitivity(value: list[int]):
    if all(_is_inrange(x, 1, 7) for x in value):
        return value
    raise ValueError(
        "Acceptable values for Position Sensitivity and Risk parameter are 1 through 7."
    )
