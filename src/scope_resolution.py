"""Nombres canónicos y esquemas de filas compartidos con el runtime."""

from src.ir.models import QualifiedIdentifier

MAX_SOURCES = 16
MAX_INTERMEDIATE_ROWS = 100_000


class AmbiguousField(KeyError):
    def __init__(self, alternatives):
        super().__init__(*alternatives)
        self.alternatives = tuple(alternatives)


def reference_name(reference):
    if isinstance(reference, str):
        return reference
    if isinstance(reference, QualifiedIdentifier):
        return f"{reference.source}.{reference.name}"
    return reference.name


def resolve_field(name, types):
    """Devuelve la clave de fila exacta o la única coincidencia sin cualificar."""
    if name in types:
        return name
    if "." not in name:
        matches = [key for key in types if key.endswith(f".{name}")]
        if len(matches) == 1:
            return matches[0]
        if matches:
            raise AmbiguousField(matches)
    raise KeyError(name)


def source_field_types(source):
    types = {}
    for item in source.fields:
        types.setdefault(f"{source.name}.{item.alias}", item.declared_type)
    return types


def processing_scope(plan):
    """Campos de un plan válido en orden FROM, JOIN y DERIVE."""
    if plan.sources:
        sources = {source.name: source for source in plan.sources}
        result = source_field_types(sources[plan.base_source])
        for join in plan.joins:
            result.update(source_field_types(sources[join.source_name]))
    else:
        result = {}
        for item in plan.fields:
            result.setdefault(item.alias, item.declared_type)
    result.update((field.alias, field.inferred_type) for field in plan.derived_fields)
    return result


def normalized_join_keys(join):
    """Identifica la clave acumulada y la de la fuente que se incorpora."""
    if join.left_key.source == join.source_name:
        return reference_name(join.right_key), reference_name(join.left_key)
    return reference_name(join.left_key), reference_name(join.right_key)

