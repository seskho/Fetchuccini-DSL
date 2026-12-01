"""Ordenamiento estable y ventanas sobre el esquema final proyectado."""

from .errors import FetchucciniRuntimeError
from .projection_engine import scalar_key


def sort_records(records, criteria, column_types=None):
    result = list(records)
    types = column_types or {}
    for criterion in reversed(criteria):
        if criterion.direction not in {"ASC", "DESC"}:
            raise FetchucciniRuntimeError("Dirección de ordenamiento no admitida.", "R06",
                                         field=criterion.field_name)
        present, absent = [], []
        kinds = set()
        for index, record in enumerate(result, start=1):
            if criterion.field_name not in record:
                raise FetchucciniRuntimeError("Columna de ordenamiento no disponible.", "R06",
                                             field=criterion.field_name, record_index=index)
            value = record[criterion.field_name]
            if value is None:
                absent.append(record)
                continue
            try:
                kind, _ = scalar_key(value)
                if types.get(criterion.field_name, "AUTO") not in {"AUTO", kind}:
                    raise FetchucciniRuntimeError("El valor no corresponde al tipo de la columna.", "R06")
                kinds.add(kind)
                if len(kinds) > 1:
                    raise FetchucciniRuntimeError("La columna AUTO contiene tipos incompatibles para ordenar.", "R06")
            except FetchucciniRuntimeError as error:
                error.field = criterion.field_name
                error.record_index = index
                error.line, error.column = criterion.line, criterion.column
                raise
            present.append(record)
        # Orden estable desde el criterio menos prioritario. Los nulos siempre
        # se agregan al final, sin invertirlos al pedir dirección DESC.
        result = sorted(present, key=lambda record: record[criterion.field_name],
                        reverse=criterion.direction == "DESC") + absent
    return result


def apply_window(records, offset=0, limit=None):
    if (
        type(offset) is not int or not 0 <= offset <= 2147483647
        or limit is not None and (type(limit) is not int or not 0 <= limit <= 2147483647)
        or limit is None and offset != 0
    ):
        raise FetchucciniRuntimeError("LIMIT y OFFSET requieren enteros admitidos y OFFSET necesita LIMIT.", "R06")
    skipped = min(offset, len(records))
    remaining = records[skipped:]
    selected = remaining if limit is None else remaining[:limit]
    return selected, skipped, len(remaining) - len(selected)
