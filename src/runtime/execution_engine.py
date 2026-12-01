"""Orquestación del backend usando únicamente un plan independiente de ANTLR."""

from dataclasses import dataclass
from pathlib import Path

from src.output_paths import resolve_output_path, validate_export_path

from .errors import FetchucciniRuntimeError
from .exporter import export_records
from .expression_engine import apply_derived_fields
from .extractor import extract_records
from .filter_engine import evaluate_filter
from .http_client import RequestsHttpClient
from .projection_engine import (
    distinct_records, output_columns, output_types, processing_types, project_records,
)
from .sort_engine import apply_window, sort_records


@dataclass(frozen=True)
class ExecutionResult:
    found_count: int
    filtered_count: int
    exported_count: int
    output_path: Path
    records: list
    projected_count: int | None = None
    distinct_count: int | None = None
    offset_skipped: int = 0
    limit_removed: int = 0

    def __post_init__(self):
        # Mantener coherencia al construir el resultado con los cinco argumentos
        # históricos, además de conservar sus nombres e interfaces públicas.
        if self.projected_count is None:
            object.__setattr__(self, "projected_count", self.filtered_count)
        if self.distinct_count is None:
            object.__setattr__(self, "distinct_count", self.projected_count)

    @property
    def discarded_count(self):
        return self.found_count - self.filtered_count

    @property
    def duplicates_removed(self):
        return self.projected_count - self.distinct_count


def execute_plan(plan, output_dir=None, http_client=None, html=None):
    # Rechazar destinos inseguros aun cuando alguien entregue una IR manual.
    try:
        validate_export_path(plan.export_path, plan.export_format)
        resolve_output_path(plan.export_path, output_dir)
    except (OSError, ValueError) as error:
        raise FetchucciniRuntimeError(f"Destino de exportación inválido: {error}", "R04") from error
    if html is None:
        client = http_client if http_client is not None else RequestsHttpClient()
        try:
            html = client.fetch(plan.source_url)
        except FetchucciniRuntimeError:
            raise
        except (OSError, ValueError) as error:
            raise FetchucciniRuntimeError(f"No se pudo obtener el HTML: {error}", "R01") from error
    extracted = extract_records(plan, html)
    records = apply_derived_fields(extracted, plan.derived_fields, plan.fields)
    types = processing_types(plan)
    retained = [
        record for index, record in enumerate(records, start=1)
        if evaluate_filter(plan.filter_expression, record, types, index)
    ]
    projected = project_records(plan, retained)
    columns = output_columns(plan)
    unique = distinct_records(projected, columns) if plan.distinct else projected
    ordered = sort_records(unique, plan.order_by, output_types(plan))
    selected, skipped, limited = apply_window(ordered, plan.offset, plan.limit)
    destination = export_records(plan, selected, output_dir, columns=columns)
    return ExecutionResult(
        len(extracted), len(retained), len(selected), destination, selected,
        projected_count=len(projected), distinct_count=len(unique),
        offset_skipped=skipped, limit_removed=limited,
    )
