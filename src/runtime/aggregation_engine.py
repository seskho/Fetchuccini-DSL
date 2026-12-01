"""Agrupación hash estable y agregaciones sobre el ámbito previo a agrupar."""

import math

from src.builtins import finite_number
from src.scope_resolution import reference_name, resolve_field

from .errors import FetchucciniRuntimeError
from .projection_engine import scalar_key


def aggregate_value(call, records, types, *, alias=None, group_index=1):
    function = call.function_name

    def failure(message, *, field=None, record_index=None):
        return FetchucciniRuntimeError(
            message, "R08", field=field or alias, record_index=record_index,
            function=function, group_index=group_index, line=call.line, column=call.column,
            source=getattr(call.argument, "source", None),
        )

    if function not in {"COUNT", "SUM", "AVG", "MIN", "MAX"}:
        raise failure("Función de agregación no admitida.")
    if call.count_all:
        if function != "COUNT" or call.argument is not None:
            raise failure("Solo COUNT(*) admite el argumento *.")
        return len(records)
    if call.argument is None:
        raise failure("La agregación requiere una referencia a un campo.")
    try:
        name = resolve_field(reference_name(call.argument), types)
    except (KeyError, AttributeError) as error:
        raise failure("Campo de agregación no disponible.") from error
    if function in {"SUM", "AVG"} and types[name] == "STRING":
        raise failure("SUM y AVG no admiten campos STRING explícitos.", field=name)
    values = []
    kinds = set()
    for position, record in enumerate(records, start=1):
        if name not in record:
            raise failure("El registro no contiene el campo de agregación.", field=name, record_index=position)
        value = record[name]
        if value is None:
            continue
        try:
            if function in {"SUM", "AVG"}:
                value = finite_number(value)
            elif function in {"MIN", "MAX"}:
                kind, _ = scalar_key(value)
                if types[name] not in {"AUTO", kind}:
                    raise ValueError("El valor no corresponde al tipo declarado.")
                kinds.add(kind)
                if len(kinds) > 1:
                    raise ValueError("MIN y MAX requieren valores AUTO de tipos compatibles.")
            values.append(value)
        except (ValueError, FetchucciniRuntimeError) as error:
            raise failure(f"Valor de agregación inválido: {error}", field=name, record_index=position) from error
    if function == "COUNT":
        return len(values)
    if not values:
        return None
    try:
        if function == "MIN":
            return min(values)
        if function == "MAX":
            return max(values)
        if function == "SUM":
            result = math.fsum(values)
        else:
            try:
                # Sumar primero conserva valores subnormales que podrían
                # redondearse a cero al dividir cada elemento de antemano.
                result = math.fsum(values) / len(values)
            except OverflowError:
                # El promedio aún puede ser finito aunque la suma desborde.
                result = math.fsum(value / len(values) for value in values)
        return finite_number(result)
    except (ValueError, OverflowError) as error:
        raise failure(f"Resultado numérico no finito: {error}", field=name) from error


def group_records(plan, records, types):
    """Una fila por grupo; el grupo global vacío existe solo si hay AGGREGATE."""
    key_names = []
    output_names = []
    for key in plan.group_by:
        try:
            key_names.append(resolve_field(reference_name(key.source_reference), types))
        except (KeyError, AttributeError) as error:
            raise FetchucciniRuntimeError("Clave GROUP BY no disponible.", "R08",
                                         field=key.output_name, line=key.line, column=key.column) from error
        output_names.append(key.output_name)
    aliases = output_names + [field.alias for field in plan.aggregates]
    if len(set(aliases)) != len(aliases) or len(set(key_names)) != len(key_names):
        raise FetchucciniRuntimeError("GROUP BY o AGGREGATE contienen referencias o alias repetidos.", "R08")
    groups = {}
    if not plan.group_by:
        groups[()] = ((), records)
    else:
        for position, record in enumerate(records, start=1):
            try:
                values = tuple(record[name] for name in key_names)
                key = tuple(scalar_key(value) for value in values)
            except (KeyError, FetchucciniRuntimeError) as error:
                raise FetchucciniRuntimeError("Clave GROUP BY no es un escalar admitido.", "R08",
                                             record_index=position) from error
            if key not in groups:
                groups[key] = (values, [])
            groups[key][1].append(record)
    result = []
    for index, (values, members) in enumerate(groups.values(), start=1):
        row = dict(zip(output_names, values))
        for field in plan.aggregates:
            row[field.alias] = aggregate_value(field.call, members, types, alias=field.alias, group_index=index)
        result.append(row)
    return result
