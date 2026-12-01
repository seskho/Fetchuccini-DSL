"""Equivalencia de los caminos de ejecución y aislamiento del compilador."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.cli import main
from src.compiler import compile_file
from src.ir.serialization import export_plan, load_plan
from src.runtime.execution_engine import execute_plan

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "tests/fixtures/catalogo.html"


@pytest.mark.parametrize("example,format", [("catalogo_local.wf", "JSON"), ("books_demo.wf", "CSV")])
def test_direct_and_loaded_fir_produce_identical_results(example, format, catalog_html, tmp_path):
    source = ROOT / "examples" / example
    plan = compile_file(source).plan
    fir = export_plan(plan, "consulta.fir.json", tmp_path)
    restored = load_plan(fir)
    assert restored == plan

    direct = execute_plan(plan, output_dir=tmp_path / "directo", html=catalog_html)
    loaded = execute_plan(restored, output_dir=tmp_path / "desde fir", html=catalog_html)
    assert (direct.found_count, direct.filtered_count, direct.discarded_count, direct.exported_count) == (3, 2, 1, 2)
    assert (loaded.found_count, loaded.filtered_count, loaded.discarded_count, loaded.exported_count) == (3, 2, 1, 2)
    assert loaded.records == direct.records
    assert loaded.output_path.read_bytes() == direct.output_path.read_bytes()
    if format == "CSV":
        with loaded.output_path.open(encoding="utf-8", newline="") as stream:
            rows = csv.DictReader(stream)
            assert rows.fieldnames == [field.alias for field in plan.fields]
            assert len(list(rows)) == 2
    else:
        assert json.loads(loaded.output_path.read_text(encoding="utf-8")) == direct.records


@pytest.mark.parametrize("example,fixture,version,destination,expected,counts", [
    ("catalogo_local.wf", "catalogo.html", 1, "catalogo/productos.json", [
        {"titulo": 'Álgebra, "edición" nueva', "enlace": "uno.html", "precio": 12.5, "disponibilidad": "En stock"},
        {"titulo": "Cuentos", "enlace": None, "precio": 20.0, "disponibilidad": "En stock"},
    ], ["encontrados: 3", "exportados: 2"]),
    ("advanced_local.wf", "catalogo_avanzado.html", 2, "avanzados/catalogo.json", [
        {"nombre": "HISTORIA MODERNA", "seccion": "Historia", "costo": 27.0},
        {"nombre": "PYTHON BÁSICO", "seccion": "Tecnología", "costo": 18.0},
        {"nombre": "ÁLGEBRA", "seccion": "Educación", "costo": 13.5},
    ], ["encontrados: 8", "WHERE: 7", "duplicados eliminados: 1", "OFFSET: 1", "LIMIT: 2", "exportados: 3"]),
    ("relational_advanced.wf", {"productos": "productos_join.html", "inventario": "inventario_join.html"},
     3, "resumen/inventario.json", [
        {"categoria": "B", "registros": 2, "unidades": 5.0, "valor_total": 200.0},
        {"categoria": "A", "registros": 3, "unidades": 5.0, "valor_total": 50.0},
    ], ["encontrados: 5", "Grupos: 2", "LEFT JOIN inventario", "exportados: 2"]),
    ("pagination_relational.wf", "pagination_relational/manifest.json", 4, "paginacion/resumen.json", [
        {"categoria": "B", "cantidad": 2, "stock_total": 5.0, "valor_total": 200.0},
        {"categoria": "A", "cantidad": 3, "stock_total": 5.0, "valor_total": 50.0},
    ], ["encontrados: 5", "Grupos: 2", "LEFT JOIN inventario", "Páginas procesadas en productos: 2",
        "Páginas procesadas en inventario: 2", "Total de páginas: 4", "Peticiones HTTP: 0", "exportados: 2"]),
], ids=["fir-v1", "fir-v2", "fir-v3", "fir-v4"])
def test_run_fir_without_source_or_antlr_in_an_independent_process(
    example, fixture, version, destination, expected, counts, tmp_path,
):
    source = tmp_path / "Consulta temporal á.wf"
    source.write_bytes((ROOT / "examples" / example).read_bytes())
    out = tmp_path / "artefactos"
    assert main(["compile", str(source), "-o", "consulta.fir.json"], output_dir=out) == 0
    fir = out / "consulta.fir.json"
    assert json.loads(fir.read_text(encoding="utf-8"))["ir_version"] == version
    moved_source = tmp_path / "retirado"
    source.rename(moved_source)
    assert not source.exists()

    # El proceso aislado falla si se intenta importar cualquiera de estos módulos
    # o abrir una conexión. Tampoco recibe la ruta de la consulta original.
    guard = r"""
import importlib.abc
import socket
import sys

forbidden = ("antlr4", "src.compiler", "src.generated", "src.semantic", "src.ir.plan_builder")

class BlockCompiler(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if any(fullname == name or fullname.startswith(name + ".") for name in forbidden):
            raise AssertionError(f"Importación prohibida: {fullname}")

def block_network(*args, **kwargs):
    raise AssertionError("El proceso con HTML local intentó usar la red.")

sys.meta_path.insert(0, BlockCompiler())
socket.getaddrinfo = block_network
socket.socket.connect = block_network

from src.cli import main
status = main(["run", sys.argv[1], *sys.argv[3:]], output_dir=sys.argv[2])
assert not any(name in sys.modules for name in forbidden)
raise SystemExit(status)
"""
    fixtures = ROOT / "tests/fixtures"
    if version == 4:
        input_flags = ["--pages-manifest", str(fixtures / fixture)]
    elif isinstance(fixture, dict):
        input_flags = [arg for name, path in fixture.items()
                       for arg in ("--source-html", f"{name}={fixtures / path}")]
    else:
        input_flags = ["--html", str(fixtures / fixture)]
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", guard, str(fir), str(out), *input_flags],
        cwd=ROOT, check=False, capture_output=True, encoding="utf-8", timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert all(phrase in result.stdout for phrase in counts)
    assert json.loads((out / destination).read_text(encoding="utf-8")) == expected

