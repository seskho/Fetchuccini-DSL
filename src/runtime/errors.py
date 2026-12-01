"""Errores de ejecución separados de las fases de compilación."""

from urllib.parse import urlsplit, urlunsplit


def display_url(value):
    """Mostrar la URL sin credenciales, parámetros ni fragmento."""
    try:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return "<URL no válida>"
        authority = parsed.netloc.rsplit("@", 1)[-1]
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            return "<URL no válida>"
        return urlunsplit((parsed.scheme, authority, parsed.path, "", ""))
    except (TypeError, ValueError):
        return "<URL no válida>"


class FetchucciniRuntimeError(Exception):
    phase = "runtime"

    def __init__(self, message, code="R01", *, field=None, record_index=None, line=None, column=None,
                 source=None, function=None, group_index=None, page=None, url=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.field = field
        self.record_index = record_index
        self.line = line
        self.column = column
        self.source = source
        self.function = function
        self.group_index = group_index
        self.page = page
        self.url = url

    def __str__(self):
        location = ""
        if self.line is not None and self.line > 0:
            location += f"; línea {self.line}, columna {self.column}"
        if self.field is not None:
            location += f"; campo '{self.field}'"
        if self.record_index is not None:
            location += f"; registro {self.record_index}"
        if self.source is not None:
            location += f"; fuente '{self.source}'"
        if self.function is not None:
            location += f"; función {self.function}"
        if self.group_index is not None:
            location += f"; grupo {self.group_index}"
        if self.page is not None:
            location += f"; página {self.page}"
        if self.url is not None:
            location += f"; URL {display_url(self.url)}"
        return f"[{self.code}] Error de ejecución (fase runtime{location}): {self.message}"
