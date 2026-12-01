"""Navegación local, procesamiento acumulado y equivalencia de ejecución FIR v4."""

import csv
import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.compiler import compile_file, compile_source
from src.ir.serialization import export_plan, load_plan, plan_version
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.execution_engine import execute_plan
from src.runtime.navigation_budget import NavigationBudget
from src.runtime.pages_manifest import load_pages_manifest


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "tests/fixtures/pagination/manifest.json"
RELATIONAL = ROOT / "tests/fixtures/pagination_relational/manifest.json"
GROUPS = [
    {"categoria": "B", "cantidad": 2, "stock_total": 5.0, "valor_total": 200.0},
    {"categoria": "A", "cantidad": 3, "stock_total": 5.0, "valor_total": 50.0},
]


def example_plan(name):
    compiled = compile_file(ROOT / "examples" / name)
    assert compiled.success, compiled.diagnostics
    return compiled.plan


@pytest.mark.parametrize("max_pages,counts,stop,prices", [
    (1, [2], "max_pages_reached", [20.0]),
    (3, [2, 2, 2], "max_pages_reached", [15.0, 20.0, 25.0]),
    (10, [2, 2, 2, 1], "no_next_link", [15.0, 20.0, 25.0]),
])
def test_catalog_applies_window_after_all_pages(tmp_path, max_pages, counts, stop, prices):
    plan = example_plan("pagination_local.wf")
    plan = replace(plan, pagination=replace(plan.pagination, max_pages=max_pages))
    result = execute_plan(plan, tmp_path, page_provider=load_pages_manifest(CATALOG))
    assert result.total_pages_processed == result.pages_by_source["FETCH"] == len(counts)
    assert result.total_http_requests == result.total_downloaded_bytes == 0
    assert result.source_counts == {"FETCH": sum(counts)}
    assert result.source_navigation["FETCH"].initial_url == plan.source_url
    assert result.navigation_stop_reasons == {"FETCH": stop}
    for index, (page, count) in enumerate(zip(result.page_statistics["FETCH"], counts), 1):
        assert page.page_number == index
        assert page.requested_url == page.final_url == f"https://example.com/catalogo/page-{index}.html"
        assert page.records_extracted == count
        assert page.byte_count == (CATALOG.parent / f"page-{index}.html").stat().st_size
    with result.output_path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ["codigo", "nombre", "precio"]
        assert [float(row["precio"]) for row in reader] == prices


def test_aggregate_groups_across_pages(tmp_path):
    result = execute_plan(example_plan("pagination_statistics_local.wf"), tmp_path,
                          page_provider=load_pages_manifest(CATALOG))
    assert result.grouped_count == result.having_count == 2
    assert result.records == [
        {"categoria": "A", "cantidad": 3, "suma": 45.0, "promedio": 15.0},
        {"categoria": "B", "cantidad": 3, "suma": 95.0, "promedio": 95.0 / 3},
    ]


@pytest.mark.parametrize("format", ["JSON", "CSV"])
def test_direct_and_fir_relational_navigation_match(tmp_path, format):
    plan = example_plan("pagination_relational.wf")
    if format == "CSV":
        plan = replace(plan, export_path="resumen.csv", export_format="CSV", distinct=True, offset=1)
    fir = export_plan(plan, "consulta.fir.json", tmp_path)
    restored = load_plan(fir)
    assert plan_version(restored) == 4
    assert restored == plan
    result = execute_plan(plan, tmp_path / "directo", page_provider=load_pages_manifest(RELATIONAL))
    loaded = execute_plan(restored, tmp_path / "fir", page_provider=load_pages_manifest(RELATIONAL))
    expected = GROUPS if format == "JSON" else GROUPS[1:]
    assert loaded.records == result.records == expected
    assert loaded == replace(result, output_path=loaded.output_path)
    assert loaded.output_path.read_bytes() == result.output_path.read_bytes()
    assert result.source_counts == {"productos": 4, "inventario": 5}
    assert result.pages_by_source == {"productos": 2, "inventario": 2}
    assert result.navigation_stop_reasons == {"productos": "no_next_link", "inventario": "max_pages_reached"}
    assert [page.records_extracted for page in result.page_statistics["inventario"]] == [2, 3]
    assert result.base_count == 4 and result.joined_count == 5
    assert result.join_counts[0].matched_left_count == 3 and result.join_counts[0].unmatched_left_count == 1
    assert result.filtered_count == 5 and result.grouped_count == result.having_count == 2
    assert all(type(row["cantidad"]) is int and type(row["stock_total"]) is float for row in loaded.records)
    with loaded.output_path.open(encoding="utf-8", newline="") as stream:
        if format == "JSON":
            assert json.load(stream) == expected
        else:
            assert list(csv.reader(stream)) == [["categoria", "cantidad", "stock_total", "valor_total"],
                                               ["A", "3", "5.0", "50.0"]]


def test_mixed_sources_and_left_join_cross_pages(tmp_path):
    plan = example_plan("pagination_relational.wf")
    plan = replace(plan, sources=(plan.sources[0], replace(plan.sources[1], pagination=None)),
                   group_by=(), aggregates=(), having_expression=None, projection=None, order_by=())
    result = execute_plan(plan, tmp_path, page_provider=load_pages_manifest(RELATIONAL))
    assert result.pages_by_source == {"productos": 2, "inventario": 1}
    assert result.navigation_stop_reasons["inventario"] == "single_page"
    assert [(row["productos.codigo"], row["inventario.stock"]) for row in result.records] == [
        ("P01", 2.0), ("P02", None), ("P03", None), ("P04", 5.0),
    ]


@pytest.mark.parametrize("budget,source_name", [
    (lambda: NavigationBudget(max_pages=3), "inventario"),
    (lambda: NavigationBudget(max_rows=8), "inventario"),
])
def test_global_budget_spans_sources_and_preserves_previous_export(tmp_path, budget, source_name):
    plan = example_plan("pagination_relational.wf")
    destination = tmp_path / plan.export_path
    destination.parent.mkdir()
    destination.write_bytes(b"resultados anteriores")
    with pytest.raises(FetchucciniRuntimeError, match="R10") as caught:
        execute_plan(plan, tmp_path, page_provider=load_pages_manifest(RELATIONAL), navigation_budget=budget())
    assert caught.value.source == source_name and caught.value.page == 2
    assert destination.read_bytes() == b"resultados anteriores"


def test_simple_mock_remains_compatible_but_has_no_effective_url_for_pagination(tmp_path):
    plan = example_plan("pagination_local.wf")
    client = Mock()
    client.fetch.return_value = (CATALOG.parent / "page-1.html").read_text(encoding="utf-8")
    with pytest.raises(FetchucciniRuntimeError, match="R09"):
        execute_plan(plan, tmp_path, http_client=client)
    client.fetch.assert_not_called()
    result = execute_plan(replace(plan, pagination=None), tmp_path, http_client=client)
    client.fetch.assert_called_once_with(plan.source_url)
    assert result.total_pages_processed == 1 and result.found_count == 2


def test_distinct_is_global_and_extract_without_each_counts_each_document(tmp_path):
    plan = compile_source('''FETCH "https://example.com/catalogo/page-1.html"
    PAGINATE NEXT ".next a" MAX 3
    EXTRACT { categoria: text FROM ".categoria" AS STRING }
    SELECT DISTINCT categoria ORDER BY categoria ASC
    EXPORT AS JSON TO "distintos.json";''').plan
    result = execute_plan(plan, tmp_path, page_provider=load_pages_manifest(CATALOG))
    assert result.found_count == 3
    assert result.duplicates_removed == 1
    assert result.records == [{"categoria": "A"}, {"categoria": "B"}]


@pytest.mark.parametrize("aggregate", [False, True])
def test_no_records_after_collecting_multiple_pages(tmp_path, aggregate):
    clauses = "AGGREGATE { cantidad: COUNT(*), suma: SUM(precio) } SELECT cantidad, suma" if aggregate else ""
    plan = compile_source(f'''FETCH "https://example.com/catalogo/page-1.html"
    PAGINATE NEXT ".next a" MAX 3
    EACH ".ausente" EXTRACT {{ precio: text FROM ".precio" AS NUMBER }}
    {clauses}
    EXPORT AS JSON TO "vacio.json";''').plan
    result = execute_plan(plan, tmp_path, page_provider=load_pages_manifest(CATALOG))
    assert result.total_pages_processed == 3 and result.found_count == 0
    assert result.records == ([{"cantidad": 0, "suma": None}] if aggregate else [])
