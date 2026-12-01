"""Reglas estáticas S20 compartidas por el compilador, FIR y la navegación."""

import re

from src.domain_validation import DomainValidationError, validate_selector


MIN_PAGES = 1
MAX_PAGES = 20


def validate_next_selector(value: str) -> None:
    """NEXT exige CSS no vacío, utilizando el mismo compilador que EACH/EXTRACT."""
    if type(value) is not str or not value.strip():
        raise DomainValidationError("NEXT requiere un selector CSS no vacío.", "S20")
    try:
        validate_selector(value)
    except DomainValidationError as error:
        raise DomainValidationError(f"El selector NEXT no es válido: {error}", "S20") from error


def parse_max_pages(lexeme: str) -> int:
    """Valida la escritura decimal sin convertir fracciones ni números enormes."""
    if type(lexeme) is str and re.fullmatch(r"[0-9]+", lexeme):
        digits = lexeme.lstrip("0") or "0"
        if len(digits) <= 2:
            value = int(digits)
            if MIN_PAGES <= value <= MAX_PAGES:
                return value
    raise DomainValidationError(f"MAX requiere un entero decimal entre {MIN_PAGES} y {MAX_PAGES} páginas.", "S20")


def validate_pagination_config(next_selector: str, max_pages: int) -> None:
    """La IR conserva enteros reales, sin aceptar booleanos ni fracciones."""
    validate_next_selector(next_selector)
    validate_max_pages(max_pages)


def validate_max_pages(max_pages: int) -> None:
    """Valida el entero de la IR sin confundir bool con int."""
    if type(max_pages) is not int or not MIN_PAGES <= max_pages <= MAX_PAGES:
        raise DomainValidationError(f"MAX requiere un entero entre {MIN_PAGES} y {MAX_PAGES} páginas.", "S20")
