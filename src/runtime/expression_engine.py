"""Evaluación de valores DERIVE, funciones anidadas y COALESCE diferido."""

from collections.abc import Mapping

from src.builtins import BUILTIN_FUNCTIONS, validate_function_arity
from src.ir.models import FunctionCall, Identifier, NumberLiteral, QualifiedIdentifier, StringLiteral
from src.scope_resolution import reference_name, resolve_field

from .errors import FetchucciniRuntimeError
from .functions import invoke_function
from .type_conversion import to_number


def field_types(fields):
    if isinstance(fields, Mapping):
        return dict(fields)
    return {
        field.alias: getattr(field, "declared_type", getattr(field, "inferred_type", "AUTO"))
        for field in fields
    }


def expression_type(expression, types):
    if isinstance(expression, (Identifier, QualifiedIdentifier)):
        try:
            return types[resolve_field(reference_name(expression), types)]
        except KeyError:
            return "AUTO"  # La evaluación informa referencias ausentes o ambiguas.
    if isinstance(expression, StringLiteral):
        return "STRING"
    if isinstance(expression, NumberLiteral):
        return "NUMBER"
    if isinstance(expression, FunctionCall):
        spec = BUILTIN_FUNCTIONS.get(expression.name)
        if spec is None:
            return "AUTO"  # La evaluación producirá el diagnóstico de función.
        if expression.name == "COALESCE":
            arguments = [expression_type(argument, types) for argument in expression.arguments]
            return arguments[0] if arguments and len(set(arguments)) == 1 else "AUTO"
        return spec.result_type
    return "AUTO"


def evaluate_expression(expression, record, fields=(), record_index=1, target_field=None):
    types = {**dict.fromkeys(record, "AUTO"), **field_types(fields)}

    def evaluate(node):
        try:
            if isinstance(node, (Identifier, QualifiedIdentifier)):
                try:
                    name = resolve_field(reference_name(node), types)
                except KeyError as error:
                    raise FetchucciniRuntimeError(
                        f"El campo '{reference_name(node)}' no está disponible o es ambiguo.", "R03",
                        field=target_field or reference_name(node), record_index=record_index,
                    ) from error
                if name not in record:
                    raise FetchucciniRuntimeError("El campo todavía no está disponible.", "R03", field=name,
                                                 record_index=record_index)
                return record[name]
            if isinstance(node, StringLiteral):
                return node.value
            if isinstance(node, NumberLiteral):
                return to_number(node.value, field=target_field, record_index=record_index)
            if not isinstance(node, FunctionCall):
                raise FetchucciniRuntimeError("Expresión de valor no admitida.", "R03")
            try:
                validate_function_arity(node.name, len(node.arguments))
            except ValueError as error:
                raise FetchucciniRuntimeError(str(error), "R05", field=target_field,
                                             record_index=record_index) from error
            argument_types = [expression_type(argument, types) for argument in node.arguments]
            if node.name == "COALESCE":
                # Validar compatibilidad estática sin evaluar ramas posteriores.
                if len(set(argument_types) - {"AUTO"}) > 1:
                    raise FetchucciniRuntimeError(
                        "Función COALESCE: tipos explícitos incompatibles.", "R05",
                        field=target_field, record_index=record_index,
                    )
                for argument in node.arguments:
                    value = evaluate(argument)
                    if value is not None:
                        return value
                return None
            # No detenerse en None: las funciones ordinarias evalúan TODOS sus
            # argumentos de izquierda a derecha antes de propagar la ausencia.
            arguments = [evaluate(argument) for argument in node.arguments]
            return invoke_function(node.name, arguments, argument_types,
                                   field=target_field, record_index=record_index)
        except FetchucciniRuntimeError as error:
            if error.line is None and isinstance(node, FunctionCall):
                error.line, error.column = node.line, node.column
            if error.record_index is None:
                error.record_index = record_index
            if error.field is None:
                error.field = target_field
            raise

    return evaluate(expression)


def apply_derived_fields(records, derived_fields, fields=()):
    """Amplía copias de los registros, respetando las declaraciones sucesivas."""
    result = []
    original_types = field_types(fields)
    for index, original in enumerate(records, start=1):
        record = dict(original)
        types = dict(original_types)
        for field in derived_fields:
            if field.alias in record or any(name.endswith(f".{field.alias}") for name in record):
                raise FetchucciniRuntimeError(
                    "DERIVE no puede sobrescribir un campo existente.", "R05",
                    field=field.alias, record_index=index, line=field.line, column=field.column,
                )
            try:
                record[field.alias] = evaluate_expression(field.expression, record, types, index, field.alias)
            except FetchucciniRuntimeError as error:
                if error.line is None:
                    error.line, error.column = field.line, field.column
                raise
            types[field.alias] = field.inferred_type
        result.append(record)
    return result
