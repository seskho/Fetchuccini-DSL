"""Implementaciones escalares controladas; las firmas vienen de src.builtins."""

from src.builtins import BUILTIN_FUNCTIONS, round_precision, validate_function_arity

from .errors import FetchucciniRuntimeError
from .type_conversion import to_number


def _divide(values):
    if values[1] == 0:
        raise ValueError("DIV no admite división por cero.")
    return values[0] / values[1]


def _round(values):
    precision = round_precision(values[1]) if len(values) == 2 else 0
    return float(round(values[0], precision))


# Ningún nombre recibido de FIR resuelve atributos, imports o código arbitrario.
FUNCTION_IMPLEMENTATIONS = {
    "UPPER": lambda values: values[0].upper(),
    "LOWER": lambda values: values[0].lower(),
    "TRIM": lambda values: values[0].strip(),
    "LENGTH": lambda values: float(len(values[0])),
    "REPLACE": lambda values: values[0].replace(values[1], values[2]),
    "CONCAT": lambda values: "".join(values),
    "TO_NUMBER": lambda values: to_number(values[0]),
    "TO_STRING": lambda values: str(values[0]),
    "ADD": lambda values: values[0] + values[1],
    "SUB": lambda values: values[0] - values[1],
    "MUL": lambda values: values[0] * values[1],
    "DIV": _divide,
    "ROUND": _round,
    # El motor de expresiones se ocupa de la evaluación diferida de COALESCE.
    "COALESCE": lambda values: next((value for value in values if value is not None), None),
}


def invoke_function(name, arguments, argument_types=None, *, field=None, record_index=1):
    """Aplica una función a argumentos ya evaluados, sin conversiones implícitas de texto."""
    try:
        spec = validate_function_arity(name, len(arguments))
        if name not in FUNCTION_IMPLEMENTATIONS or name not in BUILTIN_FUNCTIONS:
            raise ValueError("Función no admitida.")
        types = argument_types if argument_types is not None else ["AUTO"] * len(arguments)
        # Comprobar tipos explícitos aun si otro argumento será None.
        if spec.argument_type in {"STRING", "NUMBER"}:
            for data_type in types:
                if data_type not in {spec.argument_type, "AUTO"}:
                    raise ValueError(f"Se requiere {spec.argument_type}; utilice una conversión explícita.")
        if name == "COALESCE":
            known = set(types) - {"AUTO"}
            if len(known) > 1:
                raise ValueError("COALESCE no admite mezclar STRING y NUMBER explícitos.")
        if name != "COALESCE" and any(value is None for value in arguments):
            return None
        if spec.argument_type == "STRING":
            if any(not isinstance(value, str) for value in arguments):
                raise ValueError("Los argumentos textuales deben ser cadenas; utilice TO_STRING.")
            values = arguments
        elif spec.argument_type == "NUMBER":
            values = [to_number(value, field=field, record_index=record_index) for value in arguments]
        else:
            # Los campos exportables son escalares de texto, número o ausencia.
            if any(
                value is not None and (isinstance(value, bool) or not isinstance(value, (str, int, float)))
                for value in arguments
            ):
                raise ValueError("Los argumentos deben ser valores escalares STRING o NUMBER.")
            values = arguments
        result = FUNCTION_IMPLEMENTATIONS[name](values)
        if isinstance(result, (int, float)) and not isinstance(result, bool):
            return to_number(result, field=field, record_index=record_index)
        return result
    except FetchucciniRuntimeError as error:
        error.message = f"Función {name}: {error.message}"
        if error.field is None:
            error.field = field
        if error.record_index is None:
            error.record_index = record_index
        raise
    except (ValueError, TypeError, OverflowError, ZeroDivisionError) as error:
        raise FetchucciniRuntimeError(
            f"Función {name}: {error}", "R05", field=field, record_index=record_index,
        ) from error
