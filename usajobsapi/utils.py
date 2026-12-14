"""
Helper utility functions.

Shared helpers keep endpoint payloads consistent and ergonomic. These utilities handle normalization, serialization, and data validation used throughout the client and endpoint models.
"""

import datetime as dt
import warnings
from collections.abc import Mapping
from enum import Enum
from pathlib import Path
from typing import Any

import pydantic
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


def _normalize_yn_bool(value: None | bool | str) -> bool | None:
    """Normalize `"Y"`/`"N"` to `bool`."""

    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().upper()
        if normalized in {"Y", "YES", "TRUE", "1"}:
            return True
        if normalized in {"N", "NO", "FALSE", "0"}:
            return False
        raise ValueError("Value must be a Y/YES/TRUE/1 or N/NO/FALSE/0 string")
    raise TypeError("Expected value type of bool or Y/N string")


def _normalize_response_bool(value: None | bool | str) -> bool | None:
    """Leniently normalize a boolean-like response value.

    Blank or unrecognized values become `None` so that one unexpected value never fails parsing of a whole response.
    """

    if isinstance(value, str) and not value.strip():
        return None
    try:
        return _normalize_yn_bool(value)
    except TypeError, ValueError:
        return None


def _normalize_param(value: Any) -> str | None:
    """Normalize query parameters to the format expected by USAJOBS.

    :param value: Query parameter to normalize
    :type value: Any
    :return: Query parameter normalized for the USAJOBS REST API.
    :rtype: str | None
    """
    if value is None:
        # None -> omit
        return None
    if isinstance(value, bool):
        # bools -> 'True'/'False'
        return "True" if value else "False"
    if isinstance(value, Enum):
        # enums -> use the serialized value
        return str(value.value)
    if isinstance(value, list):
        # lists -> ';'
        if not value:
            return None
        normalized_items = []
        for item in value:
            if isinstance(item, bool):
                normalized_items.append("True" if item else "False")
            elif isinstance(item, Enum):
                normalized_items.append(str(item.value))
            else:
                normalized_items.append(str(item))
        return ";".join(normalized_items)
    # Everything else as a string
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


def _is_inrange(n: int | float, lower: int | float, upper: int | float):
    """A simple utility function that checks a given value is within the given closed interval.

    A closed interval [a, b] represents the set of all real numbers greater or equal to a and less or equal to b.

    :param n: Value to check
    :type n: int
    :param lower: Lower bound of the interval
    :type lower: int
    :param upper: Upper bound of the interval
    :type upper: int
    :return: `True` if the value falls inside the closed interval `[lower, upper]`
    :rtype: bool
    """
    return n >= lower and n <= upper


# Deprecation warnings point past these frames, at the caller's own code
_WARNING_SKIP_PREFIXES = (
    str(Path(__file__).parent),
    str(Path(pydantic.__file__).parent),
)


def _rename_deprecated_keys(
    model: type[BaseModel], data: Any, renamed: Mapping[str, str]
) -> Any:
    """Replace deprecated input names in `data` with their current names.

    :param model: The model being validated, named in the warning.
    :param data: Raw input passed to the model.
    :param renamed: Mapping of deprecated name to current name.
    :raises ValueError: If both a deprecated name and its replacement are given.
    :return: The input with deprecated names replaced.
    """

    if not isinstance(data, dict):
        return data
    used = renamed.keys() & data.keys()
    if not used:
        return data

    data = dict(data)
    for old in sorted(used):
        new = renamed[old]
        if new in data:
            raise ValueError(
                f"Pass only one of '{new}' and its deprecated name '{old}'."
            )
        warnings.warn(
            f"{model.__qualname__}: '{old}' is deprecated; use '{new}' instead.",
            DeprecationWarning,
            skip_file_prefixes=_WARNING_SKIP_PREFIXES,
        )
        data[new] = data.pop(old)
    return data
