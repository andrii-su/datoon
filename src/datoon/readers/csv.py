"""CSV reader with basic type coercion."""

from __future__ import annotations

import csv
import io
from typing import Any

from datoon.errors import DatoonError
from datoon.readers._coerce import coerce_scalar

# Key that holds the cells of a row longer than the header.
EXTRA_CELLS_KEY = "_extra"


class _InvalidCsvError(DatoonError, csv.Error):
    """A CSV parse failure.

    A ``DatoonError`` like every other malformed payload, and still a
    ``csv.Error``, which is what ``read_csv`` raised before.
    """


def read_csv(text: str, *, coerce_types: bool = True) -> list[dict[str, Any]]:
    """Parse CSV text into a list of row dicts.

    A row shorter than the header gets ``None`` for its missing cells. The
    cells of a row longer than the header are kept as a list under
    ``EXTRA_CELLS_KEY``. Text the ``csv`` module cannot parse, such as a field
    over ``csv.field_size_limit()``, raises ``DatoonError``.
    """
    reader = csv.DictReader(io.StringIO(text), restkey=EXTRA_CELLS_KEY)
    try:
        rows = [dict(row) for row in reader]
    except csv.Error as exc:
        raise _InvalidCsvError(f"Invalid CSV: {exc}.") from exc
    if not coerce_types:
        return rows
    return [{key: _coerce_cell(value) for key, value in row.items()} for row in rows]


def _coerce_cell(value: Any) -> Any:
    """Coerce one DictReader value: a cell string, a list of extra cells, or None."""
    if isinstance(value, str):
        return coerce_scalar(value)
    if isinstance(value, list):
        return [coerce_scalar(cell) for cell in value]
    return value
