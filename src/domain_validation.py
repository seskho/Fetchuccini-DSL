"""Reglas del lenguaje compartidas por el Visitor y la validación FIR.

Este módulo no importa ANTLR, el compilador ni el runtime. Sus validaciones
son estáticas: no resuelven DNS, no abren conexiones ni modifican archivos.
"""

import ipaddress
import math
import re
from urllib.parse import urlsplit

import soupsieve


DECLARED_TYPES = frozenset({"AUTO", "STRING", "NUMBER"})
EXTRACTOR_TYPES = frozenset({"text", "attr", "regex"})
ORDER_OPERATORS = frozenset({"<", "<=", ">", ">="})
COMPARISON_OPERATORS = ORDER_OPERATORS | {"==", "!="}
# Mismos literales reservados que grammar/FetchucciniLexer.g4. Se distingue
# mayúsculas de minúsculas: FETCH no es ID; fetch sí puede serlo.
RESERVED_IDENTIFIERS_V1 = frozenset({
    "FETCH", "EACH", "EXTRACT", "FROM", "WHERE", "EXPORT", "AS", "TO",
    "JSON", "CSV", "text", "attr", "regex", "NUMBER", "STRING", "AND", "OR",
})
RESERVED_IDENTIFIERS_V2 = RESERVED_IDENTIFIERS_V1 | frozenset({
    "DERIVE", "SELECT", "DISTINCT", "ORDER", "BY", "ASC", "DESC", "LIMIT", "OFFSET",
    "NOT", "IN", "CONTAINS", "IS", "NULL",
    "UPPER", "LOWER", "TRIM", "LENGTH", "REPLACE", "CONCAT", "TO_NUMBER", "TO_STRING",
    "ROUND", "COALESCE", "ADD", "SUB", "MUL", "DIV",
})
RESERVED_IDENTIFIERS_V3 = RESERVED_IDENTIFIERS_V2 | frozenset({
    "SOURCE", "JOIN", "INNER", "LEFT", "ON", "GROUP", "AGGREGATE",
    "COUNT", "SUM", "AVG", "MIN", "MAX", "HAVING",
})
RESERVED_IDENTIFIERS_V4 = RESERVED_IDENTIFIERS_V3 | frozenset({"PAGINATE", "NEXT"})
RESERVED_IDENTIFIERS = RESERVED_IDENTIFIERS_V4


class DomainValidationError(ValueError):
    """Regla inválida con su código Sxx cuando existe en el lenguaje actual."""

    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def validate_source_url(value: str) -> None:
    """Comprueba sintaxis HTTP(S), hostname y puerto sin hacer DNS ni HTTP."""
    def invalid(message):
        return DomainValidationError(message, "S03")

    if not isinstance(value, str):
        raise invalid("La URL de FETCH debe ser una cadena")
    if any(character.isspace() or ord(character) < 32 or ord(character) == 127 for character in value):
        raise invalid("La URL no puede contener espacios ni caracteres de control")
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as error:
        raise invalid("La URL contiene un hostname o puerto inválido") from error
    if parsed.scheme not in {"http", "https"} or not hostname:
        raise invalid("FETCH requiere una URL HTTP o HTTPS con hostname válido")
    if parsed.username is not None or parsed.password is not None:
        raise invalid("FETCH no admite credenciales en la URL")
    if port is not None and not 1 <= port <= 65535:
        raise invalid("La URL contiene un puerto fuera del rango 1-65535")
    try:
        ipaddress.ip_address(hostname)
        return
    except ValueError:
        pass
    if re.fullmatch(r"[0-9.]+", hostname):
        raise invalid("La dirección IPv4 de FETCH no es válida")
    try:
        # Un único punto DNS final es válido; los segmentos vacíos no lo son.
        domain = hostname[:-1] if hostname.endswith(".") else hostname
        ascii_hostname = domain.encode("idna").decode("ascii")
    except UnicodeError as error:
        raise invalid("El hostname de FETCH no es válido") from error
    labels = ascii_hostname.split(".")
    if len(ascii_hostname) > 253 or any(
        not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
        for label in labels
    ):
        raise invalid("El hostname de FETCH no es válido")


def validate_identifier(value: str, *, version: int = 4) -> None:
    """Respeta las palabras reservadas propias de cada versión FIR histórica."""
    if type(version) is not int or version not in {1, 2, 3, 4}:
        raise DomainValidationError("Versión de identificadores no admitida")
    reserved = {
        1: RESERVED_IDENTIFIERS_V1, 2: RESERVED_IDENTIFIERS_V2,
        3: RESERVED_IDENTIFIERS_V3, 4: RESERVED_IDENTIFIERS_V4,
    }[version]
    if (
        not isinstance(value, str)
        or re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", value) is None
        or value in reserved
    ):
        raise DomainValidationError("El alias debe ser un identificador válido y no reservado")


def validate_selector(value: str) -> None:
    if not isinstance(value, str):
        raise DomainValidationError("El selector CSS debe ser una cadena", "S04")
    try:
        soupsieve.compile(value)
    except (soupsieve.SelectorSyntaxError, OverflowError, RecursionError) as error:
        raise DomainValidationError(str(error), "S04") from error


def validate_regex(value: str) -> None:
    if not isinstance(value, str):
        raise DomainValidationError("El patrón regex debe ser una cadena", "S05")
    try:
        re.compile(value)
    except (re.error, OverflowError, RecursionError) as error:
        raise DomainValidationError(str(error), "S05") from error


def validate_attribute_name(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise DomainValidationError("El nombre de atributo está vacío", "S06")


def validate_extractor(extractor_type: str, argument) -> None:
    if not isinstance(extractor_type, str) or extractor_type not in EXTRACTOR_TYPES:
        raise DomainValidationError("Mecanismo de extracción no admitido: use text, attr o regex")
    if extractor_type == "text":
        if argument is not None:
            raise DomainValidationError("El extractor text no admite argumentos")
    elif extractor_type == "attr":
        validate_attribute_name(argument)
    else:
        validate_regex(argument)


def validate_declared_type(value: str) -> None:
    if not isinstance(value, str) or value not in DECLARED_TYPES:
        raise DomainValidationError("Tipo de campo no admitido: use AUTO, STRING o NUMBER")


def validate_operator(value: str) -> None:
    if not isinstance(value, str) or value not in COMPARISON_OPERATORS:
        raise DomainValidationError("Operador no admitido: use ==, !=, <, <=, > o >=")


def validate_number_literal(value) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DomainValidationError("El literal NUMBER debe ser numérico y no booleano", "S08")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        raise DomainValidationError("El literal NUMBER excede el rango numérico finito admitido", "S08")


def _numeric_compatible(data_type, string_literal):
    if string_literal is not None:
        try:
            return math.isfinite(float(string_literal))
        except (ValueError, TypeError, OverflowError):
            return False
    return data_type in {"AUTO", "NUMBER"}


def validate_comparison(
    operator: str, left_type: str, right_type: str,
    left_string_literal=None, right_string_literal=None,
) -> None:
    """Preserva las conversiones estáticas del Hito 2.

    Un literal STRING proporciona su texto (también si está vacío). Un campo
    proporciona None en ese argumento: AS STRING prohíbe comparaciones de
    orden aunque su contenido futuro pudiera parecer numérico.
    """
    validate_operator(operator)
    validate_declared_type(left_type)
    validate_declared_type(right_type)
    if operator in ORDER_OPERATORS:
        if (
            not _numeric_compatible(left_type, left_string_literal)
            or not _numeric_compatible(right_type, right_string_literal)
        ):
            raise DomainValidationError(
                f"El operador '{operator}' requiere operandos numéricos o convertibles; no admite campos AS STRING",
                "S08",
            )
    elif left_type != "AUTO" and right_type != "AUTO" and left_type != right_type:
        raise DomainValidationError(
            f"Tipos incompatibles en '{operator}': {left_type} y {right_type}", "S08",
        )
