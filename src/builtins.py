"""Firmas de las funciones escalares y conversiones comunes a las dos etapas."""

from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType

from src.domain_validation import DomainValidationError


@dataclass(frozen=True)
class FunctionSpec:
    min_args: int
    max_args: int | None
    result_type: str
    argument_type: str


BUILTIN_FUNCTIONS = MappingProxyType({
    "UPPER": FunctionSpec(1, 1, "STRING", "STRING"),
    "LOWER": FunctionSpec(1, 1, "STRING", "STRING"),
    "TRIM": FunctionSpec(1, 1, "STRING", "STRING"),
    "LENGTH": FunctionSpec(1, 1, "NUMBER", "STRING"),
    "REPLACE": FunctionSpec(3, 3, "STRING", "STRING"),
    "CONCAT": FunctionSpec(2, None, "STRING", "STRING"),
    "TO_NUMBER": FunctionSpec(1, 1, "NUMBER", "ANY"),
    "TO_STRING": FunctionSpec(1, 1, "STRING", "ANY"),
    "ADD": FunctionSpec(2, 2, "NUMBER", "NUMBER"),
    "SUB": FunctionSpec(2, 2, "NUMBER", "NUMBER"),
    "MUL": FunctionSpec(2, 2, "NUMBER", "NUMBER"),
    "DIV": FunctionSpec(2, 2, "NUMBER", "NUMBER"),
    "ROUND": FunctionSpec(1, 2, "NUMBER", "NUMBER"),
    "COALESCE": FunctionSpec(2, None, "AUTO", "ANY"),
})


def validate_function_arity(name, count):
    spec = BUILTIN_FUNCTIONS.get(name)
    if spec is None:
        raise DomainValidationError(f"La función {name!r} no está admitida.", "S19")
    if count < spec.min_args or (spec.max_args is not None and count > spec.max_args):
        if spec.max_args == spec.min_args:
            expected = str(spec.min_args)
        elif spec.max_args is None:
            expected = f"al menos {spec.min_args}"
        else:
            expected = f"de {spec.min_args} a {spec.max_args}"
        raise DomainValidationError(f"{name} requiere {expected} argumento(s), recibió {count}.", "S19")
    return spec


def finite_number(value):
    """Convierte STRING o NUMBER a float finito sin usar la configuración regional."""
    if type(value) not in (str, int, float):
        raise ValueError("Se requiere un número o una cadena convertible.")
    try:
        number = float(value)
    except (ValueError, OverflowError) as error:
        raise ValueError("Se requiere un número finito.") from error
    if not isfinite(number):
        raise ValueError("Se requiere un número finito.")
    return number


def round_precision(value):
    precision = finite_number(value)
    if not precision.is_integer() or not 0 <= precision <= 15:
        raise ValueError("La precisión de ROUND debe ser un entero entre 0 y 15.")
    return int(precision)

