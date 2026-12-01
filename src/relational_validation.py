"""Reglas estáticas para las fuentes, uniones y agregaciones de FIR v3."""

from src.domain_validation import DomainValidationError, validate_identifier
from src.ir.models import QualifiedIdentifier
from src.scope_resolution import MAX_SOURCES, reference_name, source_field_types

AGGREGATE_NAMES = frozenset({"COUNT", "SUM", "AVG", "MIN", "MAX"})


def aggregate_result_type(name, argument_type, count_all):
    """Firmas escalares del resultado de una agregación de grupo."""
    if name not in AGGREGATE_NAMES:
        raise DomainValidationError(f"Agregación no admitida: {name}.", "S16")
    if count_all:
        if name != "COUNT" or argument_type is not None:
            raise DomainValidationError("Solo COUNT(*) admite el asterisco sin campo.", "S16")
        return "NUMBER"
    if argument_type is None:
        raise DomainValidationError(f"{name} requiere un campo del ámbito previo.", "S16")
    if name in {"SUM", "AVG"} and argument_type == "STRING":
        raise DomainValidationError(f"{name} requiere NUMBER o AUTO convertible.", "S16")
    return "NUMBER" if name in {"COUNT", "SUM", "AVG"} else argument_type


def check_sources(plan, error, version):
    """Valida cada incorporación en orden y devuelve el esquema acumulado."""
    if not plan.sources:
        if plan.source_url is None or plan.base_source is not None or plan.joins:
            error("S12", "La modalidad de fuentes es incoherente.", "plan.sources")
        traditional = {}
        for item in plan.fields:
            traditional.setdefault(item.alias, item.declared_type)
        return traditional

    if plan.source_url is not None or plan.fields or plan.each_selector is not None:
        error("S12", "SOURCE no puede combinarse con una fuente tradicional.", "plan.sources")
    if len(plan.sources) > MAX_SOURCES:
        error("S12", f"Se permiten como máximo {MAX_SOURCES} fuentes.", "plan.sources")
    sources = {}
    for index, source in enumerate(plan.sources):
        path = f"plan.sources[{index}].name"
        try:
            validate_identifier(source.name, version=version)
        except DomainValidationError as issue:
            error("S12", str(issue), path, source)
        if source.name in sources:
            error("S11", f"La fuente '{source.name}' ya fue declarada.", path, source)
        else:
            sources[source.name] = (source, index)
    if plan.base_source not in sources:
        error("S12", f"La fuente inicial '{plan.base_source}' no fue declarada.", "plan.base_source")
        return {}

    incorporated = {plan.base_source}
    fields = source_field_types(sources[plan.base_source][0])
    for index, join in enumerate(plan.joins):
        path = f"plan.joins[{index}]"
        if join.source_name not in sources or join.source_name in incorporated:
            error("S12", f"La fuente '{join.source_name}' no fue declarada o ya fue incorporada.",
                  path + ".source_name", join)
            continue
        right = source_field_types(sources[join.source_name][0])
        _check_join(join, path, incorporated, fields, right, error)
        incorporated.add(join.source_name)
        fields.update(right)
    for name, (source, index) in sources.items():
        if name not in incorporated:
            error("S12", f"La fuente '{name}' no participa en la consulta.", f"plan.sources[{index}].name", source)
    return fields


def _check_join(join, path, incorporated, left, right, error):
    if join.join_type not in {"INNER", "LEFT"}:
        error("S14", "El tipo de unión debe ser INNER o LEFT.", path + ".join_type", join)
    if join.operator != "==":
        error("S14", "JOIN requiere una condición de igualdad con ==.", path + ".operator", join)
    permitted_sources = incorporated | {join.source_name}
    types = []
    right_count = 0
    for key, side in ((join.left_key, ".left_key"), (join.right_key, ".right_key")):
        if not isinstance(key, QualifiedIdentifier):
            error("S14", "Las claves de JOIN deben ser referencias cualificadas.", path + side, join)
            continue
        if key.source not in permitted_sources:
            error("S12", f"La fuente '{key.source}' todavía no está disponible para JOIN.", path + side, join)
            continue
        belongs_to_right = key.source == join.source_name
        scope = right if belongs_to_right else left
        name = reference_name(key)
        if name not in scope:
            error("S02", f"El campo '{name}' no existe.", path + side, join)
            continue
        right_count += belongs_to_right
        types.append(scope[name])
    if len(types) == 2:
        if right_count != 1:
            error("S14", "JOIN requiere una clave de la fuente nueva y otra del conjunto previo.", path, join)
        elif "AUTO" not in types and types[0] != types[1]:
            error("S14", "Las dos claves de JOIN tienen tipos explícitos incompatibles.", path, join)


def check_grouping(plan, lookup, identifier, error, check_inferred):
    """Construye un esquema nuevo a partir de claves y alias agregados."""
    grouped = {}
    inferred = {}
    keys = set()
    aggregate_aliases = {item.alias for item in plan.aggregates}
    for index, item in enumerate(plan.group_by):
        path = f"plan.group_by[{index}]"
        identity, data_type = lookup(reference_name(item.source_reference), path + ".source_reference", item, "S15")
        identifier(item.output_name, path + ".output_name", item, "S15")
        if identity is not None:
            if identity in keys:
                error("S15", f"GROUP BY repite el campo '{identity}'.", path + ".source_reference", item)
            keys.add(identity)
        if item.output_name in grouped:
            error("S15", f"GROUP BY repite la columna '{item.output_name}'.", path + ".output_name", item)
        else:
            grouped[item.output_name] = data_type
    for index, item in enumerate(plan.aggregates):
        path = f"plan.aggregates[{index}]"
        identifier(item.alias, path + ".alias", item, "S16")
        call = item.call
        result = None
        if call.argument is None:
            argument_type = None
            valid_argument = True
        else:
            name = reference_name(call.argument)
            identity, argument_type = lookup(name, path + ".call.argument", call,
                                             "S16" if name in aggregate_aliases else "S02")
            valid_argument = identity is not None and argument_type is not None
        if call.count_all and call.argument is not None:
            error("S16", "COUNT(*) debe carecer de argumento de campo.", path + ".call.argument", call)
        elif valid_argument:
            try:
                result = aggregate_result_type(call.function_name, argument_type, call.count_all)
            except DomainValidationError as issue:
                component = "function_name" if call.function_name not in AGGREGATE_NAMES else "argument"
                error("S16", str(issue), f"{path}.call.{component}", call)
        if item.alias in grouped:
            error("S18", f"El alias de agregación '{item.alias}' ya existe.", path + ".alias", item)
            continue
        grouped[item.alias] = result
        if result is not None:
            inferred[item.alias] = result
            if check_inferred and item.inferred_type != result:
                error("S16", f"El tipo inferido de '{item.alias}' debe ser {result}.", path + ".inferred_type", item)
    return grouped, inferred

