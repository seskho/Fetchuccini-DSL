"""Ejemplos relacionales completos, equivalencia entre fuente y FIR y prueba HTTP."""

import csv
import json
import math
import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from src.cli import main
from src.compiler import compile_file, compile_source
from src.ir.serialization import export_plan, load_plan, plan_version
from src.runtime.execution_engine import execute_plan
from src.runtime.http_client import RequestsHttpClient

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
EXAMPLES = ROOT / "examples"
EXPECTED = [
    {"categoria": "B", "registros": 2, "unidades": 5.0, "valor_total": 200.0},
    {"categoria": "A", "registros": 3, "unidades": 5.0, "valor_total": 50.0},
]


def source_options(*names):
    return [arg for name in names for arg in ("--source-html", f"{name}={FIXTURES / (name + '_join.html')}")]


@pytest.mark.parametrize("csv_window", [False, True])
def test_relational_source_and_fir_match_on_data_order_and_statistics(tmp_path, csv_window):
    source = (EXAMPLES / "relational_advanced.wf").read_text(encoding="utf-8")
    if csv_window:
        source = source.replace("SELECT categoria", "SELECT DISTINCT categoria")
        source = source.replace('EXPORT AS JSON TO "resumen/inventario.json";',
                                'LIMIT 1 OFFSET 1\nEXPORT AS CSV TO "resumen/inventario.csv";')
    compiled = compile_source(source)
    assert compiled.success, compiled.diagnostics
    assert plan_version(compiled.plan) == 3
    fir = export_plan(compiled.plan, "integral.fir.json", tmp_path)
    restored = load_plan(fir)
    assert restored == compiled.plan and plan_version(restored) == 3
    contents = {name: (FIXTURES / f"{name}_join.html").read_text(encoding="utf-8")
                for name in ("productos", "inventario")}
    direct = execute_plan(compiled.plan, tmp_path / "directo", source_html=contents)
    indirect = execute_plan(restored, tmp_path / "fir", source_html=contents)
    expected = EXPECTED[1:] if csv_window else EXPECTED
    assert direct.records == indirect.records == expected
    assert direct.output_path.read_bytes() == indirect.output_path.read_bytes()
    for result in (direct, indirect):
        assert result.source_counts == {"productos": 4, "inventario": 5}
        assert (result.total_extracted_count, result.base_count, result.joined_count) == (9, 4, 5)
        assert (result.found_count, result.filtered_count, result.where_discarded_count) == (5, 5, 0)
        assert (result.grouped_count, result.having_count, result.having_discarded_count) == (2, 2, 0)
        assert (result.projected_count, result.distinct_count, result.duplicates_removed) == (2, 2, 0)
        assert result.exported_count == len(expected)
        assert result.offset_skipped == int(csv_window)
        assert result.limit_removed == 0
        join, = result.join_counts
        assert (join.source_name, join.join_type) == ("inventario", "LEFT")
        assert (join.left_count, join.right_count, join.matched_left_count,
                join.unmatched_left_count, join.result_count) == (4, 5, 3, 1, 5)
    if csv_window:
        with direct.output_path.open(encoding="utf-8", newline="") as stream:
            assert next(csv.reader(stream)) == ["categoria", "registros", "unidades", "valor_total"]


@pytest.mark.parametrize("example,fixture,result_path,expected", [
    ("group_local.wf", "catalogo_avanzado.html", "relacional/grupos.json", [
        {"seccion": "Tecnología", "disponibilidad": "Disponible"},
        {"seccion": "Educación", "disponibilidad": "Disponible"},
        {"seccion": "Tecnología", "disponibilidad": "Agotado"},
        {"seccion": "Literatura", "disponibilidad": None},
        {"seccion": "Historia", "disponibilidad": "Disponible"},
        {"seccion": "Literatura", "disponibilidad": ""},
        {"seccion": "Educación", "disponibilidad": "Agotado"},
    ]),
    ("aggregate_global.wf", "productos_join.html", "estadisticas/catalogo.json", [
        {"cantidad": 4, "con_precio": 4, "total": 100.0, "promedio": 25.0, "minimo": 10.0, "maximo": 40.0},
    ]),
    ("having_local.wf", "catalogo_avanzado.html", "relacional/having.json", [
        {"categoria": "Educación", "cantidad": 2, "con_precio": 1, "promedio": 15.0},
        {"categoria": "Literatura", "cantidad": 2, "con_precio": 2, "promedio": 12.0},
        {"categoria": "Tecnología", "cantidad": 3, "con_precio": 3, "promedio": 80 / 3},
    ]),
])
def test_single_input_examples(example, fixture, result_path, expected, tmp_path):
    assert main(["execute", str(EXAMPLES / example), "--html", str(FIXTURES / fixture)], output_dir=tmp_path) == 0
    assert json.loads((tmp_path / result_path).read_text(encoding="utf-8")) == expected


@pytest.mark.parametrize("example,path,sources,expected", [
    ("join_local.wf", "relacional/inner.json", ("productos", "inventario"), [
        {"codigo": "P01", "nombre": "Libro", "stock": 2.0},
        {"codigo": "P01", "nombre": "Libro", "stock": 3.0},
        {"codigo": "P02", "nombre": "Revista", "stock": 0.0},
        {"codigo": "P04", "nombre": "Cuaderno", "stock": 5.0},
    ]),
    ("left_join_local.wf", "relacional/left.csv", ("productos", "inventario"), [
        ["codigo", "nombre", "stock"],
        ["P01", "Libro", "2.0"], ["P01", "Libro", "3.0"], ["P02", "Revista", "0.0"],
        ["P03", "Agenda", ""], ["P04", "Cuaderno", "5.0"],
    ]),
    ("multi_join_local.wf", "relacional/multi.json", ("productos", "inventario", "proveedores"), [
        {"producto": "Libro", "stock": 2.0, "proveedor": "Andes", "pais": "Perú"},
        {"producto": "Libro", "stock": 3.0, "proveedor": "Río", "pais": "Chile"},
        {"producto": "Revista", "stock": 0.0, "proveedor": "Andes", "pais": "Perú"},
        {"producto": "Agenda", "stock": None, "proveedor": None, "pais": None},
        {"producto": "Cuaderno", "stock": 5.0, "proveedor": "Sol", "pais": "Perú"},
    ]),
])
def test_join_examples(example, path, sources, expected, tmp_path):
    assert main(["execute", str(EXAMPLES / example), *source_options(*sources)], output_dir=tmp_path) == 0
    with (tmp_path / path).open(encoding="utf-8", newline="") as stream:
        assert (json.load(stream) if path.endswith(".json") else list(csv.reader(stream))) == expected


@pytest.mark.integration
def test_live_books_statistics_matches_page(tmp_path):
    compiled = compile_file(EXAMPLES / "books_statistics.wf")
    assert compiled.success, compiled.diagnostics
    plan = load_plan(export_plan(compiled.plan, "estadisticas.fir.json", tmp_path))
    html = RequestsHttpClient().fetch(plan.source_url)
    products = BeautifulSoup(html, "html.parser").select("article.product_pod")
    prices = []
    for product in products:
        element = product.select_one("p.price_color")
        match = re.search(r"[0-9.]+", element.get_text()) if element is not None else None
        if match:
            prices.append(float(match[0]))
    assert prices
    result = execute_plan(plan, tmp_path, html=html)
    assert result.found_count == len(products) and result.filtered_count == len(prices)
    assert result.grouped_count == result.having_count == result.exported_count == 1
    saved, = json.loads(result.output_path.read_text(encoding="utf-8"))
    assert saved["cantidad"] == len(prices) and type(saved["cantidad"]) is int
    assert saved["minimo"] == min(prices) and saved["maximo"] == max(prices)
    assert math.isclose(saved["total"], math.fsum(prices))
    assert math.isclose(saved["promedio"], math.fsum(prices) / len(prices))
    print(f"Books estadísticas: encontrados {result.found_count}, exportados {result.exported_count}, {saved}")

