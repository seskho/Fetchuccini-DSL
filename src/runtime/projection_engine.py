"""Esquema final, proyección y DISTINCT tipado que conserva la primera aparición."""

import math

from .errors import FetchucciniRuntimeError


def processing_types(plan):
    return {
        **{field.alias: field.declared_type for field in plan.fields},
        **{field.alias: field.inferred_type for field in plan.derived_fields},
    }


def output_columns(plan):
    if plan.projection is not None:
        return tuple(item.output_name for item in plan.projection)
    return tuple(field.alias for field in (*plan.fields, *plan.derived_fields))


def output_types(plan):
    types = processing_types(plan)
    if plan.projection is not None:
        return {item.output_name: types[item.source_name] for item in plan.projection}
    return types


def project_records(plan, records):
    names = output_columns(plan)
    if len(names) != len(set(names)):
        raise FetchucciniRuntimeError("La proyección contiene alias de salida duplicados.", "R06")
    sources = tuple(item.source_name for item in plan.projection) if plan.projection is not None else names
    result = []
    for index, record in enumerate(records, start=1):
        try:
            result.append({output: record[source] for source, output in zip(sources, names)})
        except KeyError as error:
            raise FetchucciniRuntimeError(
                "La proyección referencia un campo no disponible.", "R06",
                field=str(error.args[0]), record_index=index,
            ) from error
    return result


def scalar_key(value):
    if value is None:
        return ("NULL", None)
    if isinstance(value, str):
        return ("STRING", value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            finite = math.isfinite(value)
        except OverflowError:
            finite = False
        if finite:
            return ("NUMBER", value)
    raise FetchucciniRuntimeError("Se esperaba un escalar STRING, NUMBER finito o None.", "R06")


def distinct_records(records, columns):
    seen = set()
    result = []
    for record in records:
        key = tuple(scalar_key(record[column]) for column in columns)
        if key not in seen:
            seen.add(key)
            result.append(record)
    return result
