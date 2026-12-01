"""Obtención y extracción por fuente, separadas del procesamiento relacional."""

from collections.abc import Mapping
from dataclasses import dataclass

from src.domain_validation import DomainValidationError
from src.ir.models import PaginationPlan, QualifiedIdentifier
from src.pagination_validation import validate_pagination_config
from src.scope_resolution import MAX_INTERMEDIATE_ROWS, MAX_SOURCES

from .errors import FetchucciniRuntimeError
from .extractor import extract_records
from .http_client import PageDocument, RequestsHttpClient, WebPageProvider
from .navigation_budget import NavigationBudget
from .pagination import PaginationTraversal


@dataclass(frozen=True)
class PageStatistics:
    page_number: int
    requested_url: str
    final_url: str
    records_extracted: int
    byte_count: int


@dataclass(frozen=True)
class SourceNavigation:
    initial_url: str
    pages_processed: int
    records_extracted: int
    stop_reason: str


def _check_sources(plan, html, source_html):
    """Validar el mapa completo antes de cualquier petición o extracción."""
    if not plan.sources:
        if source_html is not None:
            raise FetchucciniRuntimeError("--source-html requiere una consulta SOURCE.", "R07")
        if plan.base_source is not None or plan.joins:
            raise FetchucciniRuntimeError("Modalidades de fuente contradictorias en el plan.", "R07")
        if not isinstance(plan.source_url, str) or not plan.source_url:
            raise FetchucciniRuntimeError("La consulta tradicional requiere una URL de origen.", "R07")
        return
    if plan.source_url is not None or plan.each_selector is not None or plan.fields:
        raise FetchucciniRuntimeError("SOURCE no admite una extracción tradicional simultánea.", "R07")
    if plan.pagination is not None:
        raise FetchucciniRuntimeError("SOURCE no admite una paginación tradicional simultánea.", "R09")
    if html is not None:
        raise FetchucciniRuntimeError("SOURCE requiere source_html por nombre, no un único HTML.", "R07")
    names = [source.name for source in plan.sources]
    if len(names) > MAX_SOURCES or len(names) != len(set(names)):
        raise FetchucciniRuntimeError(f"Se requieren fuentes únicas, hasta {MAX_SOURCES}.", "R07")
    if plan.base_source not in names:
        raise FetchucciniRuntimeError("La fuente inicial no está disponible.", "R07")
    available = {plan.base_source}
    schemas = {source.name: {field.alias for field in source.fields} for source in plan.sources}
    for join in plan.joins:
        if join.source_name not in schemas or join.source_name in available:
            raise FetchucciniRuntimeError("JOIN debe incorporar una fuente nueva declarada.", "R07",
                                         source=join.source_name)
        if join.join_type not in {"INNER", "LEFT"} or join.operator != "==":
            raise FetchucciniRuntimeError("JOIN requiere INNER/LEFT y operador ==.", "R07")
        references = (join.left_key, join.right_key)
        if not all(isinstance(reference, QualifiedIdentifier) for reference in references):
            raise FetchucciniRuntimeError("Las claves JOIN deben estar cualificadas.", "R07")
        if sum(reference.source == join.source_name for reference in references) != 1:
            raise FetchucciniRuntimeError("Una clave debe pertenecer a la nueva fuente de JOIN.", "R07")
        for reference in references:
            if reference.source not in available | {join.source_name} or reference.name not in schemas.get(reference.source, set()):
                raise FetchucciniRuntimeError("Clave JOIN no disponible en su ámbito.", "R07",
                                             source=reference.source, field=reference.name)
        available.add(join.source_name)
    if available != set(names):
        raise FetchucciniRuntimeError("Todas las fuentes deben participar exactamente una vez.", "R07")
    if source_html is not None:
        if not isinstance(source_html, Mapping) or set(source_html) != set(names):
            raise FetchucciniRuntimeError("source_html debe asignar exactamente todas las fuentes declaradas.", "R07")
        if any(not isinstance(value, (str, bytes)) for value in source_html.values()):
            raise FetchucciniRuntimeError("source_html recibe contenido HTML, no rutas ni otros objetos.", "R07")


def _standalone_page(url, html):
    if not isinstance(html, (str, bytes)):
        raise FetchucciniRuntimeError("Se esperaba el contenido del documento HTML.", "R09")
    size = len(html.encode("utf-8")) if isinstance(html, str) else len(html)
    if size > 5 * 1024 * 1024:
        raise FetchucciniRuntimeError("El documento supera el límite de 5 MiB.", "R10", url=url)
    return PageDocument(url, url, html, size, 0)


def _source_pages(name, source, provider, client, local_html, budget):
    url = source.source_url
    if provider is not None:
        return PaginationTraversal(url, source.pagination, provider, budget=budget, source=name)

    def single_page():
        budget.consume_page()
        if local_html is None:
            try:
                document = client.fetch(url)
            except (OSError, ValueError) as error:
                raise FetchucciniRuntimeError("No se pudo obtener el HTML.", "R01", url=url) from error
        else:
            document = local_html
        page = _standalone_page(url, document)
        budget.consume_local_bytes(page.byte_count)
        yield page

    return single_page()


def _validate_pagination(sources, standalone):
    for name, source in sources.items():
        pagination = source.pagination
        if pagination is None:
            continue
        if not isinstance(pagination, PaginationPlan):
            raise FetchucciniRuntimeError("Configuración de PAGINATE inválida.", "R09", source=name)
        try:
            validate_pagination_config(pagination.next_selector, pagination.max_pages)
        except DomainValidationError as error:
            raise FetchucciniRuntimeError(str(error), "R09", source=name, line=pagination.line,
                                         column=pagination.column) from error
        if standalone:
            raise FetchucciniRuntimeError("PAGINATE requiere un proveedor que identifique la URL efectiva. "
                                         "Para HTML local, utilice --pages-manifest.", "R09", source=name,
                                         line=pagination.line, column=pagination.column)


def collect_sources(plan, budget, *, http_client=None, html=None, source_html=None,
                    page_provider=None, allowed_origins=()):
    """Obtiene y transforma cada página antes de resolver la siguiente."""
    _check_sources(plan, html, source_html)
    if sum(value is not None for value in (html, source_html, page_provider)) > 1:
        raise FetchucciniRuntimeError("Las modalidades de entrada de HTML son incompatibles.", "R09")
    sources = {source.name: source for source in plan.sources} if plan.sources else {"FETCH": plan}
    individual = html is not None or source_html is not None
    if allowed_origins and (individual or page_provider is not None):
        raise FetchucciniRuntimeError("La autorización de orígenes requiere un cliente HTTP real.", "R09")
    if isinstance(page_provider, RequestsHttpClient):
        page_provider = WebPageProvider(page_provider, budget)
    if not individual and page_provider is None:
        if http_client is None:
            http_client = RequestsHttpClient()
        if isinstance(http_client, RequestsHttpClient):
            if allowed_origins:
                http_client = http_client.with_allowed_origins(allowed_origins)
            page_provider = WebPageProvider(http_client, budget)
        elif allowed_origins:
            raise FetchucciniRuntimeError("La autorización de orígenes requiere un cliente HTTP real.", "R09")
        elif not callable(getattr(http_client, "fetch", None)):
            page_provider = http_client

    _validate_pagination(sources, page_provider is None)
    validate_initial = getattr(page_provider, "validate_initial_urls", None)
    if validate_initial is not None:
        for name, source in sources.items():
            try:
                validate_initial((source.source_url,))
            except FetchucciniRuntimeError as error:
                error.source = name
                if error.page is None:
                    error.page = 1
                if error.url is None:
                    error.url = source.source_url
                raise

    tables, page_statistics, summaries = {}, {}, {}
    for name, source in sources.items():
        local_html = source_html[name] if source_html is not None else html
        traversal = _source_pages(name, source, page_provider, http_client, local_html, budget)
        records, statistics = [], []
        current_url = source.source_url
        try:
            for page in traversal:
                current_url = page.final_url
                remaining = budget.max_rows - budget.total_rows
                legacy_limit = plan.sources and source.pagination is None and MAX_INTERMEDIATE_ROWS < remaining
                rows = extract_records(source, page.html, max_records=MAX_INTERMEDIATE_ROWS if legacy_limit else remaining,
                                       budget_error_code="R07" if legacy_limit else "R10")
                budget.consume_rows(len(rows))
                if isinstance(page_provider, WebPageProvider):
                    budget.check_deadline()
                statistics.append(PageStatistics(len(statistics) + 1, page.requested_url, page.final_url,
                                                 len(rows), page.byte_count))
                records.extend(rows)
        except FetchucciniRuntimeError as error:
            error.source = name
            if error.page is None:
                error.page = len(statistics) + 1
            if error.url is None:
                error.url = current_url
            if error.line is None and source.pagination is not None:
                error.line = source.pagination.line
                error.column = source.pagination.column
            raise
        if plan.sources:
            for index, record in enumerate(records):
                records[index] = {f"{name}.{field}": value for field, value in record.items()}
        tables[name] = records
        page_statistics[name] = tuple(statistics)
        stop_reason = traversal.stop_reason if page_provider is not None else "single_page"
        summaries[name] = SourceNavigation(source.source_url, len(statistics), len(records), stop_reason)
    return tables, page_statistics, summaries


def obtain_sources(plan, *, http_client=None, html=None, source_html=None, page_provider=None,
                   navigation_budget=None):
    """Conserva la interfaz de tablas y conteos de las fases anteriores."""
    budget = navigation_budget if navigation_budget is not None else NavigationBudget()
    tables, _, summaries = collect_sources(plan, budget, http_client=http_client, html=html,
                                          source_html=source_html, page_provider=page_provider)
    return tables, {name: summary.records_extracted for name, summary in summaries.items()}
