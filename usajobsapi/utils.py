"""
Helper utility functions.

Shared helpers keep endpoint payloads consistent and ergonomic. These utilities handle normalization, serialization, and data validation used throughout the client and endpoint models.
"""

import datetime as dt
from typing import Any

from pydantic import BaseModel


def _normalize_date(value: None | dt.datetime | dt.date | str) -> dt.date | None:
    """Normalize to `datetime.date`."""

    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        try:
            return dt.datetime.fromisoformat(value).date()
        except ValueError as exc:
            msg = f"Value must be an ISO 8601 date string (YYYY-MM-DD). Found {value if len(value) <= 26 else value[:23] + '...'}"
            raise ValueError(msg) from exc
    msg = "Expected value type of datetime, date, or ISO date string"
    raise TypeError(msg)


def _normalize_response_bool(value: Any) -> bool | None:
    """Leniently normalize a boolean-like response value (`"Y"`/`"N"`, `"True"`/`"False"`, `bool`).

    Blank or unrecognized values become `None` so that one unexpected value never fails parsing of a whole response.
    """

    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().upper()
        if normalized in {"Y", "YES", "TRUE", "1"}:
            return True
        if normalized in {"N", "NO", "FALSE", "0"}:
            return False
    return None


def _normalize_param(value: Any) -> str | None:
    """Format a JSON-mode dumped value as a USAJOBS query parameter.

    Booleans become `"True"`/`"False"`, lists are joined with `;` (an empty list is omitted), and other values are
    stringified.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, list):
        return ";".join(map(str, value)) or None
    return str(value)


def _dump_by_alias(model: BaseModel) -> dict[str, str]:
    """Dump a Pydantic model to a query-param dict using the model's field aliases and USAJOBS formatting rules (lists + bools).

    :param model: Pydantic model instance to export using field aliases
    :type model: BaseModel
    :return: Mapping of alias names to normalized parameter values
    :rtype: dict[str, str]
    """
    # Use the API's wire names and drop `None`s
    raw = model.model_dump(by_alias=True, exclude_none=True, mode="json")

    # Normalize values
    out: dict[str, str] = {}
    for k, v in raw.items():
        norm_val = _normalize_param(v)
        if norm_val:
            out[k] = norm_val
    return out
