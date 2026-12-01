"""Diagnósticos controlados de lectura, esquema y semántica del FIR."""


class IRValidationError(Exception):
    """Error de fase ir con una ruta estructural, sin inventar posiciones fuente."""

    phase = "ir"

    def __init__(self, code: str, message: str, path: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path

    def __str__(self):
        location = f" en {self.path}" if self.path else ""
        return f"[{self.code}] Error de IR (fase ir){location}: {self.message}"
