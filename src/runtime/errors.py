"""Errores de ejecución separados de las fases de compilación."""


class FetchucciniRuntimeError(Exception):
    phase = "runtime"

    def __init__(self, message, code="R01", *, field=None, record_index=None, line=None, column=None,
                 source=None, function=None, group_index=None):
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
        return f"[{self.code}] Error de ejecución (fase runtime{location}): {self.message}"
