"""Presupuestos compartidos y pausas secuenciales con reloj y espera inyectables."""

import math
import time

from src.scope_resolution import MAX_INTERMEDIATE_ROWS

from .errors import FetchucciniRuntimeError


MAX_TOTAL_PAGES = 50
MAX_HTTP_REQUESTS = 100
MAX_TOTAL_BYTES = 50 * 1024 * 1024
MAX_WEB_SECONDS = 120


class NavigationBudget:
    def __init__(self, *, clock=None, sleeper=None, max_pages=MAX_TOTAL_PAGES,
                 max_requests=MAX_HTTP_REQUESTS, max_bytes=MAX_TOTAL_BYTES,
                 max_rows=MAX_INTERMEDIATE_ROWS, total_timeout=MAX_WEB_SECONDS,
                 min_interval=1):
        self.clock = clock if clock is not None else time.monotonic
        self.sleeper = sleeper if sleeper is not None else time.sleep
        for name, value, maximum in (
            ("max_pages", max_pages, MAX_TOTAL_PAGES),
            ("max_requests", max_requests, MAX_HTTP_REQUESTS),
            ("max_bytes", max_bytes, MAX_TOTAL_BYTES),
            ("max_rows", max_rows, MAX_INTERMEDIATE_ROWS),
        ):
            if type(value) is not int or not 0 <= value <= maximum:
                raise ValueError(f"{name} debe ser un entero entre 0 y {maximum}.")
            setattr(self, name, value)
        if type(total_timeout) not in {int, float} or not math.isfinite(total_timeout) or not 0 < total_timeout <= MAX_WEB_SECONDS:
            raise ValueError("El plazo global debe ser positivo y no superar 120 segundos.")
        if type(min_interval) not in {int, float} or not math.isfinite(min_interval) or min_interval < 1:
            raise ValueError("El intervalo mínimo HTTP debe ser de al menos un segundo.")
        self.total_timeout = total_timeout
        self.min_interval = min_interval
        self.started_at = self.clock()
        self.total_http_requests = 0
        self.total_downloaded_bytes = 0
        self.total_local_bytes = 0
        self.total_pages_processed = 0
        self.total_rows = 0
        self._last_request = {}

    @property
    def total_data_bytes(self):
        return self.total_downloaded_bytes + self.total_local_bytes

    def check_deadline(self):
        if self.clock() - self.started_at >= self.total_timeout:
            raise FetchucciniRuntimeError("Se superó el plazo global cooperativo de navegación.", "R10")

    def check_page_available(self):
        if self.total_pages_processed >= self.max_pages:
            raise FetchucciniRuntimeError("Se superó el presupuesto global de páginas HTML.", "R10")

    def consume_page(self):
        self.check_page_available()
        self.total_pages_processed += 1

    @staticmethod
    def _count(count):
        if type(count) is not int or count < 0:
            raise ValueError("El consumo debe ser un entero no negativo.")

    def consume_bytes(self, count):
        self._consume_bytes(count, local=False)

    def consume_local_bytes(self, count):
        self._consume_bytes(count, local=True)

    def _consume_bytes(self, count, *, local):
        self._count(count)
        # Los bytes ya recibidos se cuentan aun si este bloque supera el límite.
        if local:
            self.total_local_bytes += count
        else:
            self.total_downloaded_bytes += count
        if not local:
            self.check_deadline()
        if self.total_data_bytes > self.max_bytes:
            raise FetchucciniRuntimeError("Se superó el presupuesto global de bytes de documentos.", "R10")

    def consume_rows(self, count):
        self._count(count)
        if self.total_rows + count > self.max_rows:
            raise FetchucciniRuntimeError("Se superó el presupuesto acumulado de filas intermedias.", "R10")
        self.total_rows += count

    def before_request(self, origin, delay=1):
        """Reserva un intento justo antes de GET; los fallos también consumen."""
        self.check_deadline()
        if self.total_http_requests >= self.max_requests:
            raise FetchucciniRuntimeError("Se superó el presupuesto global de peticiones HTTP.", "R10")
        if not isinstance(delay, (int, float)) or not math.isfinite(delay) or delay < 0:
            raise FetchucciniRuntimeError("Intervalo de acceso no interpretable de robots.txt.", "R01")
        now = self.clock()
        previous = self._last_request.get(origin)
        wait = 0 if previous is None else max(0, max(self.min_interval, delay) - (now - previous))
        if now + wait - self.started_at >= self.total_timeout:
            raise FetchucciniRuntimeError("La pausa requerida excede el plazo global de navegación.", "R10")
        if wait:
            self.sleeper(wait)
            self.check_deadline()
        self._last_request[origin] = self.clock()
        self.total_http_requests += 1
