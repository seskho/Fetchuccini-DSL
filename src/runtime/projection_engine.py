"""Esquema final, proyección y DISTINCT tipado que conserva la primera aparición."""

import math

from src.scope_resolution import processing_scope, reference_name, resolve_field

from .errors import FetchucciniRuntimeError


def processing_types(plan):
    return processing_scope(plan)


def result_types(plan):
    types = processing_types(plan)
    if plan.group_by or plan.aggregates:
        return {
            **{key.output_name: types[resolve_field(reference_name(key.source_reference), types)]
               for key in plan.group_by},
            **{field.alias: field.inferred_type for field in plan.aggregates},
        }
    return types


def output_columns(plan):
    if plan.projection is not None:
        return tuple(item.output_name for item in plan.projection)
    return tuple(result_types(plan))


def output_types(plan):
    types = result_types(plan)
    if plan.projection is not None:
        return {item.output_name: types[resolve_field(item.source_name, types)] for item in plan.projection}
    return types


def project_records(plan, records):
    names = output_columns(plan)
    if len(names) != len(set(names)):
        raise FetchucciniRuntimeError("La proyección contiene alias de salida duplicados.", "R06")
    try:
        types = result_types(plan)
        sources = tuple(resolve_field(item.source_name, types) for item in plan.projection) if plan.projection is not None else names
    except KeyError as error:
        raise FetchucciniRuntimeError("La proyección referencia un campo no disponible o ambiguo.", "R06") from error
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
