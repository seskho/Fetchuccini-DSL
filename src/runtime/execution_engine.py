"""Orquestación del backend usando únicamente un plan independiente de ANTLR."""

from dataclasses import dataclass, field
from pathlib import Path

from src.output_paths import check_path_conflict, resolve_output_path, validate_export_path

from .errors import FetchucciniRuntimeError
from .exporter import export_records
from .expression_engine import apply_derived_fields
from .filter_engine import evaluate_filter
from .aggregation_engine import group_records
from .http_client import WebPageProvider
from .join_engine import hash_join
from .navigation_budget import NavigationBudget
from .pages_manifest import ManifestPageProvider
from .projection_engine import (
    distinct_records, output_columns, output_types, processing_types, project_records, result_types,
)
from .sort_engine import apply_window, sort_records
from .source_engine import collect_sources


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
    source_counts: dict | None = None
    total_extracted_count: int | None = None
    base_count: int | None = None
    join_counts: tuple = ()
    joined_count: int | None = None
    grouped_count: int | None = None
    having_count: int | None = None
    page_statistics: dict = field(default_factory=dict)
    source_navigation: dict = field(default_factory=dict)
    total_http_requests: int = 0
    total_downloaded_bytes: int = 0

    def __post_init__(self):
        # Mantener coherencia al construir el resultado con los cinco argumentos
        # históricos, además de conservar sus nombres e interfaces públicas.
        if self.source_counts is None:
            object.__setattr__(self, "source_counts", {"FETCH": self.found_count})
        if self.total_extracted_count is None:
            object.__setattr__(self, "total_extracted_count", sum(self.source_counts.values()))
        if self.base_count is None:
            object.__setattr__(self, "base_count", self.found_count)
        if self.joined_count is None:
            object.__setattr__(self, "joined_count", self.found_count)
        if self.having_count is None:
            object.__setattr__(self, "having_count", self.filtered_count if self.grouped_count is None else self.grouped_count)
        if self.projected_count is None:
            object.__setattr__(self, "projected_count", self.having_count)
        if self.distinct_count is None:
            object.__setattr__(self, "distinct_count", self.projected_count)

    @property
    def discarded_count(self):
        return self.found_count - self.filtered_count

    @property
    def duplicates_removed(self):
        return self.projected_count - self.distinct_count

    @property
    def where_discarded_count(self):
        return self.joined_count - self.filtered_count

    @property
    def having_discarded_count(self):
        return 0 if self.grouped_count is None else self.grouped_count - self.having_count

    @property
    def pages_by_source(self):
        return {name: summary.pages_processed for name, summary in self.source_navigation.items()}

    @property
    def total_pages_processed(self):
        return sum(self.pages_by_source.values())

    @property
    def navigation_stop_reasons(self):
        return {name: summary.stop_reason for name, summary in self.source_navigation.items()}


def execute_plan(plan, output_dir=None, http_client=None, html=None, source_html=None, *,
                 page_provider=None, allowed_origins=(), navigation_budget=None):
    # Rechazar destinos inseguros aun cuando alguien entregue una IR manual.
    try:
        validate_export_path(plan.export_path, plan.export_format)
        target = resolve_output_path(plan.export_path, output_dir)
    except (OSError, ValueError) as error:
        raise FetchucciniRuntimeError(f"Destino de exportación inválido: {error}", "R04") from error
    if isinstance(page_provider, ManifestPageProvider):
        try:
            for path in page_provider.input_paths:
                check_path_conflict(target, path)
        except (OSError, ValueError, RuntimeError) as error:
            raise FetchucciniRuntimeError(f"Colisión con un archivo del manifiesto: {error}", "R11") from error
    budget = navigation_budget
    if isinstance(page_provider, WebPageProvider):
        if budget is not None and budget is not page_provider.budget:
            raise FetchucciniRuntimeError("El proveedor HTTP debe compartir el presupuesto de la ejecución.", "R09")
        budget = page_provider.budget
    if budget is None:
        budget = NavigationBudget()
    tables, page_statistics, summaries = collect_sources(
        plan, budget, http_client=http_client, html=html, source_html=source_html,
        page_provider=page_provider, allowed_origins=allowed_origins,
    )
    source_counts = {name: summary.records_extracted for name, summary in summaries.items()}
    initial = tables[plan.base_source] if plan.sources else tables["FETCH"]
    joined = initial
    joins = []
    sources = {source.name: source for source in plan.sources}
    for join in plan.joins:
        right = sources[join.source_name]
        right_columns = tuple(f"{right.name}.{field.alias}" for field in right.fields)
        joined, statistics = hash_join(joined, tables[right.name], join, right_columns)
        joins.append(statistics)
    types = processing_types(plan)
    original_types = {name: data_type for name, data_type in types.items()
                      if name not in {field.alias for field in plan.derived_fields}}
    records = apply_derived_fields(joined, plan.derived_fields, original_types)
    retained = [
        record for index, record in enumerate(records, start=1)
        if evaluate_filter(plan.filter_expression, record, types, index)
    ]
    grouping = bool(plan.group_by or plan.aggregates)
    grouped = group_records(plan, retained, types) if grouping else retained
    grouped_types = result_types(plan)
    after_having = [
        record for index, record in enumerate(grouped, start=1)
        if evaluate_filter(plan.having_expression, record, grouped_types, index)
    ]
    projected = project_records(plan, after_having)
    columns = output_columns(plan)
    unique = distinct_records(projected, columns) if plan.distinct else projected
    ordered = sort_records(unique, plan.order_by, output_types(plan))
    selected, skipped, limited = apply_window(ordered, plan.offset, plan.limit)
    if budget.total_http_requests:
        budget.check_deadline()
    destination = export_records(plan, selected, output_dir, columns=columns)
    return ExecutionResult(
        len(joined), len(retained), len(selected), destination, selected,
        projected_count=len(projected), distinct_count=len(unique),
        offset_skipped=skipped, limit_removed=limited,
        source_counts=source_counts, total_extracted_count=sum(source_counts.values()),
        base_count=len(initial), join_counts=tuple(joins), joined_count=len(joined),
        grouped_count=len(grouped) if grouping else None, having_count=len(after_having),
        page_statistics=page_statistics, source_navigation=summaries,
        total_http_requests=budget.total_http_requests, total_downloaded_bytes=budget.total_downloaded_bytes,
    )
