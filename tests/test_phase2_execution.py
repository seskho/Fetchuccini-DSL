"""Consultas completas con expectativas calculadas a partir del catálogo de prueba."""

import csv
import json
import re
from pathlib import Path
from unittest.mock import Mock

import pytest
from bs4 import BeautifulSoup

from src.cli import main
from src.compiler import compile_file
from src.ir.serialization import export_plan, load_plan, plan_to_dict
from src.runtime.execution_engine import execute_plan
from src.runtime.http_client import RequestsHttpClient

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "tests/fixtures/catalogo_avanzado.html"
ADVANCED = ROOT / "examples/advanced_local.wf"
EXPECTED = [
    {"nombre": "HISTORIA MODERNA", "seccion": "Historia", "costo": 27.0},
    {"nombre": "PYTHON BÁSICO", "seccion": "Tecnología", "costo": 18.0},
    {"nombre": "ÁLGEBRA", "seccion": "Educación", "costo": 13.5},
]


def _counts(result):
    return (
        result.found_count, result.filtered_count, result.discarded_count,
        result.projected_count, result.distinct_count, result.duplicates_removed,
        result.offset_skipped, result.limit_removed, result.exported_count,
    )


@pytest.mark.parametrize("export_format", ["JSON", "CSV"])
def test_advanced_source_and_fir_agree_on_records_headers_counts_and_bytes(export_format, tmp_path):
    source = tmp_path / "catálogo con espacios.wf"
    text = ADVANCED.read_text(encoding="utf-8").replace(
        'JSON TO "avanzados/catalogo.json"', f'{export_format} TO "avanzados/catalogo.{export_format.lower()}"',
    )
    source.write_text(text, encoding="utf-8")
    compiled = compile_file(source)
    assert compiled.success, compiled.diagnostics
    fir_path = export_plan(compiled.plan, "avanzada.fir.json", tmp_path)
    loaded = load_plan(fir_path)
    assert loaded == compiled.plan and plan_to_dict(loaded)["ir_version"] == 2

    original = execute_plan(compiled.plan, tmp_path / "directo", html=HTML.read_text(encoding="utf-8"))
    restored = execute_plan(loaded, tmp_path / "fir", html=HTML.read_text(encoding="utf-8"))
    assert original.records == restored.records == EXPECTED
    assert _counts(original) == _counts(restored) == (8, 7, 1, 7, 6, 1, 1, 2, 3)
    assert original.output_path.read_bytes() == restored.output_path.read_bytes()
    if export_format == "CSV":
        with original.output_path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            assert reader.fieldnames == ["nombre", "seccion", "costo"]
            assert [float(row["costo"]) for row in reader] == [27.0, 18.0, 13.5]
    else:
        records = json.loads(restored.output_path.read_text(encoding="utf-8"))
        assert records == EXPECTED
        assert all(type(record["costo"]) is float for record in records)


@pytest.mark.parametrize("example,destination,expected", [
    ("filters_advanced.wf", "filtrados.json", [
        {"titulo": "Python básico", "enlace": "python-basico.html"},
        {"titulo": "Cuentos", "enlace": None},
        {"titulo": "Python básico", "enlace": "python-otra-edicion.html"},
        {"titulo": "Historia moderna", "enlace": "historia.html"},
    ]),
    ("distinct_local.wf", "secciones.csv", [
        ["seccion"], ["Tecnología"], ["Educación"], ["Literatura"], ["Historia"],
    ]),
    ("empty_local.wf", "vacio.csv", [["nombre", "costo"]]),
])
def test_examples_have_expected_data(example, destination, expected, tmp_path):
    assert main(["execute", str(ROOT / "examples" / example), "--html", str(HTML)], output_dir=tmp_path) == 0
    with (tmp_path / "avanzados" / destination).open(encoding="utf-8", newline="") as stream:
        actual = json.load(stream) if destination.endswith(".json") else list(csv.reader(stream))
    assert actual == expected


def test_advanced_empty_json_keeps_a_valid_array(tmp_path):
    source = tmp_path / "vacio.wf"
    text = (ROOT / "examples/empty_local.wf").read_text(encoding="utf-8")
    source.write_text(text.replace('CSV TO "avanzados/vacio.csv"', 'JSON TO "vacio.json"'), encoding="utf-8")
    assert main(["execute", str(source), "--html", str(HTML)], output_dir=tmp_path) == 0
    assert json.loads((tmp_path / "vacio.json").read_text(encoding="utf-8")) == []


def test_compile_and_invalid_function_fir_do_not_make_requests_or_overwrite(tmp_path, capsys):
    client = Mock()
    assert main(["compile", str(ADVANCED)], output_dir=tmp_path, http_client=client) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["compiled"]
    assert "FIR v2:" in capsys.readouterr().out
    path = tmp_path / "compiled/advanced_local.fir.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    document["plan"]["derived_fields"][0]["expression"]["name"] = "DESCONOCIDA"
    path.write_text(json.dumps(document), encoding="utf-8")
    output = tmp_path / document["plan"]["export_path"]
    output.parent.mkdir()
    output.write_bytes(b'[{"anterior":true}]')
    assert main(["run", str(path), "--html", str(tmp_path / "inexistente")],
                output_dir=tmp_path, http_client=client) == 1
    response = capsys.readouterr().out
    assert "IR04" in response and "S19" in response and "R_IO" not in response
    assert output.read_bytes() == b'[{"anterior":true}]'
    client.fetch.assert_not_called()


@pytest.mark.parametrize("file", [
    "S09_limite_invalido.wf", "S10_ordenamiento_invalido.wf",
    "S18_alias_calculado_duplicado.wf", "S19_funcion_invalida.wf",
])
def test_new_diagnostic_fixtures_block_compilation_and_execution(file, tmp_path, capsys):
    source = ROOT / "tests/invalid" / file
    code = file.split("_", 1)[0]
    client = Mock()
    assert main(["compile", str(source)], output_dir=tmp_path, http_client=client) == 1
    assert main(["execute", str(source)], output_dir=tmp_path, http_client=client) == 1
    assert capsys.readouterr().out.count(f"[{code}]") == 2
    assert not list(tmp_path.iterdir())
    client.fetch.assert_not_called()


@pytest.mark.integration
def test_advanced_books_real_content_matches_query(tmp_path):
    compiled = compile_file(ROOT / "examples/books_advanced.wf")
    assert compiled.success, compiled.diagnostics
    fir = export_plan(compiled.plan, "books.fir.json", tmp_path)
    plan = load_plan(fir)

    # Misma página observada, expectativas calculadas desde los elementos originales.
    html = RequestsHttpClient().fetch(plan.source_url)
    products = BeautifulSoup(html, "html.parser").select("article.product_pod")
    expected = []
    for product in products:
        title = product.select_one("h3 a").get("title")
        price = float(re.search(r"[0-9.]+", product.select_one("p.price_color").get_text()).group())
        if title is not None and "History" not in title and 10 <= price <= 40:
            expected.append({"titulo": title.strip().upper(), "precio": round(price, 2),
                             "oferta": round(price * .90, 2)})
    expected.sort(key=lambda row: row["oferta"])

    result = execute_plan(plan, tmp_path, html=html)
    assert products and result.found_count == len(products)
    assert result.filtered_count == len(expected)
    assert result.records == expected[:10]
    with result.output_path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ["titulo", "precio", "oferta"]
        actual = list(reader)
    assert len(actual) == result.exported_count
    assert [{"titulo": row["titulo"], "precio": float(row["precio"]), "oferta": float(row["oferta"])}
            for row in actual] == expected[:10]
    print(f"Books avanzado: encontrados {result.found_count}, conservados {result.filtered_count}, "
          f"descartados {result.discarded_count}, recortados {result.limit_removed}, "
          f"exportados {result.exported_count}")

