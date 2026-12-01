"""Hash join tipado, estable y con presupuesto previo a materializar resultados."""

from dataclasses import dataclass

from src.scope_resolution import MAX_INTERMEDIATE_ROWS, normalized_join_keys

from .errors import FetchucciniRuntimeError
from .projection_engine import scalar_key


@dataclass(frozen=True)
class JoinStatistics:
    source_name: str
    join_type: str
    left_count: int
    right_count: int
    matched_left_count: int
    unmatched_left_count: int
    result_count: int


def hash_join(left_records, right_records, join, right_columns, *, max_rows=MAX_INTERMEDIATE_ROWS):
    if join.join_type not in {"INNER", "LEFT"} or join.operator != "==":
        raise FetchucciniRuntimeError("Plan de JOIN incoherente.", "R07", source=join.source_name)
    try:
        left_key, right_key = normalized_join_keys(join)
        if right_key not in right_columns:
            raise KeyError(right_key)
    except (AttributeError, KeyError) as error:
        raise FetchucciniRuntimeError("Clave JOIN no disponible en el esquema.", "R07", source=join.source_name) from error

    def key(record, name, index):
        try:
            value = record[name]
            return None if value is None else scalar_key(value)
        except (KeyError, FetchucciniRuntimeError) as error:
            raise FetchucciniRuntimeError(
                f"Clave JOIN inválida: {error}", "R07", source=join.source_name,
                field=name, record_index=index, line=join.line, column=join.column,
            ) from error

    if len(left_records) > max_rows or len(right_records) > max_rows:
        raise FetchucciniRuntimeError(f"JOIN supera el límite de {max_rows} registros intermedios.", "R07")
    index = {}
    for position, record in enumerate(right_records, start=1):
        item_key = key(record, right_key, position)
        if item_key is not None:
            index.setdefault(item_key, []).append(record)
    result = []
    matched = 0
    empty_right = dict.fromkeys(right_columns)
    for position, left in enumerate(left_records, start=1):
        item_key = key(left, left_key, position)
        matches = index.get(item_key, ()) if item_key is not None else ()
        if matches:
            matched += 1
        additions = len(matches) if matches else int(join.join_type == "LEFT")
        if len(result) + additions > max_rows:
            raise FetchucciniRuntimeError(
                f"JOIN supera el límite de {max_rows} registros intermedios.", "R07",
                source=join.source_name, line=join.line, column=join.column,
            )
        for right in matches if matches else ((empty_right,) if join.join_type == "LEFT" else ()):
            if left.keys() & right.keys():
                raise FetchucciniRuntimeError("JOIN no puede sobrescribir campos incorporados.", "R07")
            result.append({**left, **right})
    statistics = JoinStatistics(join.source_name, join.join_type, len(left_records), len(right_records),
                                matched, len(left_records) - matched, len(result))
    return result, statistics
