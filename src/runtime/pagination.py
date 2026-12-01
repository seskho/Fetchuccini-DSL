"""Navegación secuencial de documentos, sin acoplarla a la extracción de filas."""

import re
from urllib.parse import urljoin

from src.pagination_validation import validate_pagination_config

from .errors import FetchucciniRuntimeError, display_url
from .html_parser import parse_html
from .http_client import PageDocument, WebPageProvider, canonicalize_url, normalize_origin
from .navigation_budget import NavigationBudget

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024


class PaginationTraversal:
    """Iterador de una fuente con identidad de URL, presupuesto y motivo de cierre.

    El proveedor real aplica las restricciones recibidas antes de cada GET,
    también en redirecciones. Las comprobaciones posteriores protegen además
    el contrato de proveedores simulados sin inventar su URL efectiva.
    """

    def __init__(self, initial_url, pagination, provider, *, budget=None, source="FETCH"):
        self.initial_url = initial_url
        self.pagination = pagination
        self.provider = provider
        self.budget = budget if budget is not None else NavigationBudget()
        self.source = source
        self.pages_processed = 0
        self.stop_reason = None
        self.requested_urls = []
        self.processed_urls = []
        self._started = False

    def _error(self, message, *, url=None, page_index=None, code="R09"):
        return FetchucciniRuntimeError(
            message, code, source=self.source,
            line=getattr(self.pagination, "line", None),
            column=getattr(self.pagination, "column", None),
            page=page_index, url=url,
        )

    def _identity(self, url, *, page_index):
        try:
            return canonicalize_url(url)
        except (FetchucciniRuntimeError, ValueError, TypeError, UnicodeError) as error:
            raise self._error("La navegación requiere una URL HTTP(S) válida y sin credenciales.",
                              page_index=page_index) from error

    def _contextualize(self, error, url, page_index):
        # Un proveedor simulado puede incluir la URL completa dentro del
        # mensaje. Mantener allí la misma redacción que en el campo contextual.
        error.message = re.sub(r"https?://[^\s\"'<>]+", lambda match: display_url(match.group(0)), error.message)
        error.args = (error.message,)
        if error.source is None:
            error.source = self.source
        if error.line is None:
            error.line = getattr(self.pagination, "line", None)
            error.column = getattr(self.pagination, "column", None)
        error.url = error.url or url
        error.page = error.page or page_index
        return error

    def _budget(self, operation, *, url, page_index, count=None):
        try:
            if count is None:
                getattr(self.budget, operation)()
            else:
                getattr(self.budget, operation)(count)
        except FetchucciniRuntimeError as error:
            raise self._contextualize(error, url, page_index)

    def _document(self, url, origin, page_index):
        fetch = getattr(self.provider, "fetch_page", None)
        policy_aware = callable(fetch)
        if not policy_aware:
            fetch = getattr(self.provider, "fetch_document", None)
        if not callable(fetch):
            raise self._error("El proveedor debe devolver PageDocument y su URL efectiva.",
                              url=url, page_index=page_index)
        try:
            if policy_aware:
                document = fetch(url, required_origin=origin, forbid_downgrade=self.pagination is not None)
            else:
                # Proveedores simulados pueden ofrecer únicamente metadatos.
                # El proveedor HTTP real siempre expone fetch_page con guardas.
                document = fetch(url)
        except FetchucciniRuntimeError as error:
            raise self._contextualize(error, url, page_index)
        except (OSError, ValueError, TypeError) as error:
            raise self._error("El proveedor no pudo obtener un documento con políticas de navegación válidas.",
                              url=url, page_index=page_index) from error
        if not isinstance(document, PageDocument):
            raise self._error("El proveedor no devolvió PageDocument con URL efectiva.", url=url, page_index=page_index)
        if (
            type(document.html) is not str
            or type(document.byte_count) is not int or document.byte_count < 0
            or type(document.request_count) is not int or document.request_count < 0
        ):
            raise self._error("El proveedor devolvió contenido o contadores inválidos.", url=url, page_index=page_index)
        if document.byte_count > MAX_DOCUMENT_BYTES:
            raise self._error("El documento supera el tamaño máximo de 5 MiB.", url=url, page_index=page_index)
        if not isinstance(self.provider, WebPageProvider):
            try:
                excessive = len(document.html.encode("utf-8")) > MAX_DOCUMENT_BYTES
            except UnicodeError as error:
                raise self._error("El proveedor devolvió texto Unicode inválido.", url=url, page_index=page_index) from error
            if excessive:
                raise self._error("El HTML del proveedor supera el tamaño máximo de 5 MiB.", url=url, page_index=page_index)
        if self._identity(document.requested_url, page_index=page_index) != url:
            raise self._error("La URL solicitada informada por el proveedor no coincide.", url=url, page_index=page_index)
        return document

    def __iter__(self):
        if self._started:
            raise self._error("Una navegación ya iniciada no puede reutilizarse.")
        self._started = True
        return self._iterate()

    def _iterate(self):
        if self.pagination is not None:
            try:
                validate_pagination_config(self.pagination.next_selector, self.pagination.max_pages)
            except (ValueError, TypeError, AttributeError, RecursionError) as error:
                raise self._error("La configuración de PAGINATE no es válida.") from error
        current = self._identity(self.initial_url, page_index=1)
        initial_origin = normalize_origin(current)
        origin = None
        requested = set()
        processed = set()
        maximum = self.pagination.max_pages if self.pagination is not None else 1
        local = getattr(self.provider, "is_local", False)
        web = isinstance(self.provider, WebPageProvider)
        while True:
            page_index = self.pages_processed + 1
            if current in requested or current in processed:
                self.stop_reason = "cycle_detected"
                return
            if not local:
                self._budget("check_deadline", url=current, page_index=page_index)
            self._budget("check_page_available", url=current, page_index=page_index)
            requested.add(current)
            self.requested_urls.append(current)
            document = self._document(current, origin, page_index)
            final = self._identity(document.final_url, page_index=page_index)
            effective_origin = normalize_origin(final)
            if self.pagination is not None:
                if origin is None:
                    if initial_origin[0] == "https" and effective_origin[0] != "https":
                        raise self._error("La navegación paginada no admite degradar HTTPS a HTTP.",
                                          url=final, page_index=page_index)
                    origin = effective_origin
                elif effective_origin != origin:
                    raise self._error("La redirección salió del origen fijado para la fuente.",
                                      url=final, page_index=page_index)
            if not web:
                self._budget("consume_local_bytes", count=document.byte_count, url=final, page_index=page_index)
            if not local:
                self._budget("check_deadline", url=final, page_index=page_index)
            if final in processed:
                self.stop_reason = "cycle_detected"
                return
            self._budget("consume_page", url=final, page_index=page_index)
            processed.add(final)
            self.processed_urls.append(final)
            self.pages_processed += 1
            yield document
            if self.pagination is None:
                self.stop_reason = "single_page"
                return
            if self.pages_processed >= maximum:
                self.stop_reason = "max_pages_reached"
                return
            # NEXT busca siempre en el documento completo. No interpreta base href.
            try:
                element = parse_html(document.html).select_one(self.pagination.next_selector)
            except (ValueError, RecursionError) as error:
                raise self._error("No se pudo evaluar el selector NEXT.", url=final, page_index=page_index) from error
            if element is None:
                self.stop_reason = "no_next_link"
                return
            href = element.get("href")
            if type(href) is not str or not href or any(character.isspace() or ord(character) < 32 or ord(character) == 127 for character in href):
                raise self._error("El primer elemento NEXT debe contener un href válido y no vacío.",
                                  url=final, page_index=page_index)
            try:
                destination = urljoin(final, href)
            except (ValueError, TypeError) as error:
                raise self._error("No se pudo resolver la URL del enlace NEXT.",
                                  url=final, page_index=page_index) from error
            following = self._identity(destination, page_index=page_index + 1)
            if normalize_origin(following) != origin:
                raise self._error("NEXT salió del origen fijado para la fuente.",
                                  url=following, page_index=page_index + 1)
            current = following
