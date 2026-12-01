"""Contrato público de los subcomandos y efectos sobre el directorio de salida."""

import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.cli import main
from src.compiler import compile_file
from src.driver import run_compiler
from src.ir.serialization import plan_to_dict

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "examples/catalogo_local.wf"
HTML = ROOT / "tests/fixtures/catalogo.html"
INVALID = ROOT / "tests/invalid/S05_regex_invalida.wf"


def describe_files(directory):
    return sorted(path.relative_to(directory).as_posix() for path in directory.rglob("*") if path.is_file())


@pytest.mark.parametrize("tokens_option", [[], ["--tokens"], ["--verbose"]])
def test_validate_has_no_side_effects(tokens_option, tmp_path, capsys):
    client = Mock()
    assert main(["validate", str(CATALOG), *tokens_option], output_dir=tmp_path, http_client=client) == 0
    output = capsys.readouterr().out
    assert "Consulta válida" in output
    assert ("KW_EACH" in output) == bool(tokens_option)
    assert ("Plan:" in output) == ("--verbose" in tokens_option)
    client.fetch.assert_not_called()
    assert not list(tmp_path.iterdir())


def test_validate_rejects_semantic_error(tmp_path, capsys):
    assert main(["validate", str(INVALID)], output_dir=tmp_path) == 1
    assert "[S05]" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("option", ["-o", "--output"])
def test_compile_custom_destination_and_source_with_spaces_and_unicode(option, tmp_path):
    source = tmp_path / "Catálogo de prueba.wf"
    source.write_bytes(CATALOG.read_bytes())
    out = tmp_path / "salidas"
    destination = "planes del catálogo/Consulta número 1.fir.json"
    client = Mock()
    assert main(["compile", str(source), option, destination], output_dir=out, http_client=client) == 0
    assert describe_files(out) == [destination]
    compiled = json.loads((out / destination).read_text(encoding="utf-8"))
    assert compiled == plan_to_dict(compile_file(CATALOG).plan)
    client.fetch.assert_not_called()


def test_compile_default_writes_only_the_fir(tmp_path, capsys):
    client = Mock()
    assert main(["compile", str(CATALOG)], output_dir=tmp_path, http_client=client) == 0
    assert describe_files(tmp_path) == ["compiled/catalogo_local.fir.json"]
    assert "FIR v1:" in capsys.readouterr().out
    client.fetch.assert_not_called()


def test_compile_failure_never_creates_or_overwrites_fir(tmp_path, capsys):
    client = Mock()
    assert main(["compile", str(INVALID)], output_dir=tmp_path, http_client=client) == 1
    assert not list(tmp_path.iterdir())

    old = tmp_path / "anterior.fir.json"
    baseline = plan_to_dict(compile_file(CATALOG).plan)
    old.write_text(json.dumps(baseline), encoding="utf-8")
    before = old.read_bytes()
    assert main(["compile", str(INVALID), "-o", old.name], output_dir=tmp_path, http_client=client) == 1
    assert old.read_bytes() == before
    assert describe_files(tmp_path) == [old.name]
    assert "[S05]" in capsys.readouterr().out
    client.fetch.assert_not_called()


@pytest.mark.parametrize("destination", ["x.json", "../x.fir.json", "/x.fir.json", "CON.fir.json", ""])
def test_compile_rejects_incompatible_output_path(destination, tmp_path, capsys):
    assert main(["compile", str(CATALOG), "-o", destination], output_dir=tmp_path) == 1
    assert "[IO02]" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


def test_run_fir_with_local_html_and_verbose(tmp_path, capsys):
    assert main(["compile", str(CATALOG)], output_dir=tmp_path) == 0
    fir = tmp_path / "compiled/catalogo_local.fir.json"
    original = fir.read_bytes()
    client = Mock()
    assert main(["run", str(fir), "--html", str(HTML), "--verbose"], output_dir=tmp_path,
                http_client=client) == 0
    output = capsys.readouterr().out
    assert "FIR validado" in output
    assert "encontrados: 3" in output and "descartados: 1" in output and "exportados: 2" in output
    assert len(json.loads((tmp_path / "catalogo/productos.json").read_text(encoding="utf-8"))) == 2
    assert fir.read_bytes() == original
    client.fetch.assert_not_called()


def test_run_accepts_legacy_ir_input_and_uses_injected_http(tmp_path, catalog_html):
    fir = tmp_path / "anterior.json"
    fir.write_text(json.dumps(plan_to_dict(compile_file(CATALOG).plan)), encoding="utf-8")
    client = Mock()
    client.fetch.return_value = catalog_html
    assert main(["run", str(fir)], output_dir=tmp_path / "resultados", http_client=client) == 0
    client.fetch.assert_called_once_with("https://books.toscrape.com/")
    assert (tmp_path / "resultados/catalogo/productos.json").is_file()


@pytest.mark.parametrize("file_content,code", [(None, "IR01"), ("{", "IR01"),
                                              ('{"ir_version":99,"plan":{}}', "IR02")])
def test_run_failure_precedes_html_read_http_and_output(file_content, code, tmp_path, capsys):
    fir = tmp_path / "inválido.fir.json"
    if file_content is not None:
        fir.write_text(file_content, encoding="utf-8")
    client = Mock()
    out = tmp_path / "resultados"
    assert main(["run", str(fir), "--html", str(tmp_path / "no-existe.html")], output_dir=out,
                http_client=client) == 1
    output = capsys.readouterr().out
    assert f"[{code}]" in output and "[R_IO]" not in output
    assert not out.exists()
    client.fetch.assert_not_called()


def test_execute_direct_with_optional_fir(tmp_path):
    client = Mock()
    fir_name = "planes/resultado.fir.json"
    assert main(["execute", str(CATALOG), "--html", str(HTML), "--emit-ir", fir_name],
                output_dir=tmp_path, http_client=client) == 0
    assert describe_files(tmp_path) == ["catalogo/productos.json", fir_name]
    client.fetch.assert_not_called()


@pytest.mark.parametrize("destination", ["plan.fir.json", "plan.fir.json/datos.json", "plan.FIR.JSON"])
def test_execute_rejects_fir_destination_collision(tmp_path, capsys, destination):
    if destination == "plan.FIR.JSON" and sys.platform != "win32":
        pytest.skip("La distinción de mayúsculas depende de Windows.")
    source = tmp_path / "consulta.wf"
    source.write_text(CATALOG.read_text(encoding="utf-8").replace("catalogo/productos.json", destination),
                      encoding="utf-8")
    out = tmp_path / "resultados"
    client = Mock()
    assert main(["execute", str(source), "--emit-ir", "plan.fir.json"], output_dir=out,
                http_client=client) == 1
    assert "destinos independientes" in capsys.readouterr().out
    assert not out.exists()
    client.fetch.assert_not_called()


@pytest.mark.parametrize("alias_path", [False, True])
def test_run_cannot_replace_the_fir_or_an_existing_hardlink(tmp_path, capsys, alias_path):
    fir = tmp_path / "plan.fir.json"
    data = plan_to_dict(compile_file(CATALOG).plan)
    other = tmp_path / "alias.json"
    data["plan"]["export_path"] = other.name if alias_path else fir.name
    fir.write_text(json.dumps(data), encoding="utf-8")
    if alias_path:
        other.hardlink_to(fir)
    before = fir.read_bytes()
    client = Mock()
    assert main(["run", str(fir)], output_dir=tmp_path, http_client=client) == 1
    assert "[IR04]" in capsys.readouterr().out
    assert fir.read_bytes() == before
    if alias_path:
        assert other.read_bytes() == before
    client.fetch.assert_not_called()


def test_legacy_execute_emit_ir_collision_preserves_existing_file(tmp_path, capsys):
    source = tmp_path / "consulta.wf"
    source.write_text(CATALOG.read_text(encoding="utf-8").replace("catalogo/productos.json", "plan.json"),
                      encoding="utf-8")
    previous = tmp_path / "plan.json"
    previous.write_text("contenido anterior", encoding="utf-8")
    client = Mock()
    assert run_compiler(str(source), execute=True, emit_ir=previous.name, output_dir=tmp_path,
                        http_client=client) == (False, "io")
    assert "[IO02]" in capsys.readouterr().out
    assert previous.read_text(encoding="utf-8") == "contenido anterior"
    client.fetch.assert_not_called()


@pytest.mark.parametrize("args", [[], ["run", "x.json", "--tokens"], ["validate", "x.wf", "--html", "a.html"],
                                  ["compile", "x.wf", "--execute"], ["execute", "x.wf", "--output", "z"]])
def test_invalid_cli_arguments_exit_2(args):
    with pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == 2


@pytest.mark.parametrize("command", [[], ["validate"], ["compile"], ["run"], ["execute"]])
def test_cli_help(command, capsys):
    with pytest.raises(SystemExit) as error:
        main([*command, "--help"])
    assert error.value.code == 0
    assert "Ejemplo" in capsys.readouterr().out


def test_module_entrypoint_reports_error_status():
    result = subprocess.run(
        [sys.executable, "-m", "src.cli", "compile", str(INVALID)], cwd=ROOT,
        check=False, capture_output=True, encoding="utf-8", timeout=20,
    )
    assert result.returncode == 1
    assert "[S05]" in result.stdout and not result.stderr

