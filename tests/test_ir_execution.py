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


def test_run_fir_without_source_or_antlr_in_an_independent_process(tmp_path):
    source = tmp_path / "Consulta temporal á.wf"
    source.write_bytes((ROOT / "examples/catalogo_local.wf").read_bytes())
    out = tmp_path / "artefactos"
    assert main(["compile", str(source), "-o", "consulta.fir.json"], output_dir=out) == 0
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
status = main(["run", sys.argv[1], "--html", sys.argv[2]], output_dir=sys.argv[3])
assert not any(name in sys.modules for name in forbidden)
raise SystemExit(status)
"""
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", guard, str(out / "consulta.fir.json"), str(HTML), str(out)],
        cwd=ROOT, check=False, capture_output=True, encoding="utf-8", timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "encontrados: 3" in result.stdout and "exportados: 2" in result.stdout

    records = json.loads((out / "catalogo/productos.json").read_text(encoding="utf-8"))
    assert [(record["titulo"], record["precio"]) for record in records] == [
        ('Álgebra, "edición" nueva', 12.5), ("Cuentos", 20.0),
    ]

