"""Obtención y extracción por fuente, separadas del procesamiento relacional."""

from collections.abc import Mapping

from src.ir.models import QualifiedIdentifier
from src.scope_resolution import MAX_INTERMEDIATE_ROWS, MAX_SOURCES

from .errors import FetchucciniRuntimeError
from .extractor import extract_records
from .http_client import RequestsHttpClient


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


def obtain_sources(plan, *, http_client=None, html=None, source_html=None):
    """Devuelve tablas por fuente y conteos; nunca interpreta contenido como ruta."""
    _check_sources(plan, html, source_html)
    client = http_client

    def obtain(url):
        nonlocal client
        if client is None:
            client = RequestsHttpClient()
        try:
            return client.fetch(url)
        except FetchucciniRuntimeError:
            raise
        except (OSError, ValueError) as error:
            raise FetchucciniRuntimeError(f"No se pudo obtener el HTML: {error}", "R01") from error

    if not plan.sources:
        document = html if html is not None else obtain(plan.source_url)
        records = extract_records(plan, document)
        return {"FETCH": records}, {"FETCH": len(records)}
    tables = {}
    for source in plan.sources:
        try:
            document = source_html[source.name] if source_html is not None else obtain(source.source_url)
            records = extract_records(source, document, max_records=MAX_INTERMEDIATE_ROWS)
        except FetchucciniRuntimeError as error:
            error.source = source.name
            raise
        tables[source.name] = [
            {f"{source.name}.{field.alias}": record[field.alias] for field in source.fields}
            for record in records
        ]
    return tables, {name: len(records) for name, records in tables.items()}
