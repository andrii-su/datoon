"""YAML reader (requires pyyaml extra: pip install 'datoon[yaml]')."""

from __future__ import annotations

from typing import Any

from datoon.errors import DatoonError, _NestingTooDeepError

_SHAPE_ERROR = (
    "YAML must be a list of objects, or a mapping with exactly one list value."
)

# ``safe_load`` turns aliases into shared references, which is cheap, but
# ``rows_to_json`` writes every reference out in full. Nested aliases can make
# a few hundred bytes expand to billions of values. The rows' expanded value
# count is capped at a floor plus a multiple of the input size. Plain YAML holds
# fewer values than characters, and heavy anchor reuse (one 2000-item anchor in
# 120 rows is about 17 values per character) fits with room to spare; only
# exponential growth reaches the cap.
_MIN_EXPANDED_VALUES = 1_000_000
_EXPANDED_VALUES_PER_CHAR = 100


class _YamlExpansionError(DatoonError, ValueError):
    """YAML whose aliases expand past the budget, or refer to themselves.

    A ``DatoonError``, and a ``ValueError`` because a recursive alias used to
    surface as ``ValueError: Circular reference detected`` from ``rows_to_json``.
    """


def read_yaml(text: str) -> list[dict[str, Any]]:
    """Parse YAML text into a list of row dicts."""
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise ImportError(
            "YAML support requires the 'yaml' extra: pip install 'datoon[yaml]'"
        ) from exc

    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise DatoonError(f"Invalid YAML: {exc}") from exc
    except RecursionError as exc:
        raise _NestingTooDeepError("Invalid YAML: nested too deeply.") from exc
    rows = _normalize(data)
    if "*" in text:  # every alias starts with "*"; skip the walk otherwise
        _check_expansion(
            rows, max(_MIN_EXPANDED_VALUES, len(text) * _EXPANDED_VALUES_PER_CHAR)
        )
    return rows


def _check_expansion(data: Any, budget: int) -> None:
    """Raise ``DatoonError`` if ``data`` holds more than ``budget`` values in full.

    Only the rows are walked: they are all ``rows_to_json`` writes out, so an
    anchor defined elsewhere in the document costs only where it is used.

    Counts every value as it would be written out, so a shared reference counts
    each time it appears. Iterative, so deep nesting cannot exhaust the stack,
    and a recursive alias (a list that contains itself) exceeds any budget.
    """
    remaining = budget
    stack = [data]
    while stack:
        node = stack.pop()
        remaining -= 1
        if remaining < 0:
            raise _YamlExpansionError(
                f"YAML expands to more than {budget} values once its aliases "
                "are resolved (recursive or deeply nested aliases); refusing it."
            )
        if isinstance(node, dict):
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)


def _normalize(data: Any) -> list[dict[str, Any]]:
    rows: list[Any] | None = None
    if isinstance(data, list):
        rows = data
    elif isinstance(data, dict):
        lists = [v for v in data.values() if isinstance(v, list) and v]
        if len(lists) == 1:
            rows = lists[0]

    if rows is None:
        raise DatoonError(_SHAPE_ERROR)
    if not all(isinstance(item, dict) for item in rows):
        raise DatoonError(_SHAPE_ERROR)
    return rows
