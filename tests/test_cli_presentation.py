"""Experiencia de terminal sin modificar datos, diagnósticos ni contratos históricos."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import csv
from html import escape
from io import StringIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import Mock

import pytest
from rich.cells import cell_len
from rich.console import Console

from src.cli import main
from src.compiler import compile_file
from src.presentation import TerminalPresenter
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.execution_engine import execute_plan


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


def query_files(tmp_path, *, export_format="JSON", titles=None, prices=None):
    source = tmp_path / "consulta_presentacion.wf"
    source.write_text(
        'FETCH "https://example.com/catalogo"\nEACH "article"\nEXTRACT {\n'
        ' titulo: attr("data-title") FROM "h1" AS STRING,\n'
        ' precio: attr("data-price") FROM "h1" AS NUMBER,\n'
        ' opcional: attr("missing") FROM "h1" AS STRING,\n'
        ' vacio: attr("data-empty") FROM "h1" AS STRING\n}\n'
        'SELECT titulo AS nombre, precio AS costo, opcional AS ausente, vacio\n'
        f'EXPORT AS {export_format} TO "vista/datos.{export_format.lower()}";', encoding="utf-8",
    )
    titles = ["[red]Título literal[/red]", "Segundo"] if titles is None else titles
    prices = [35.00266666666666, 0] if prices is None else prices
    html = tmp_path / "entrada.html"
    html.write_text("".join(
        f'<article><h1 data-title="{escape(title, quote=True)}" '
        f'data-price="{price}" data-empty=""></h1></article>'
        for title, price in zip(titles, prices)
    ), encoding="utf-8")
    return source, html


def invoke(arguments, *, output_dir, terminal=True, width=150, color_system=None,
           stream=None, http_client=None):
    output = stream if stream is not None else StringIO()
    errors = StringIO()
    # Rich 15 usa 80x25 en TERM=dumb si solo se proporciona width. Controlar
    # ambas dimensiones permite probar realmente la terminal estrecha.
    console = Console(file=output, force_terminal=terminal, width=width, height=25,
                      color_system=color_system, legacy_windows=False)
    with redirect_stdout(output), redirect_stderr(errors):
        status = main(arguments, output_dir=output_dir, http_client=http_client, console=console)
    return status, output.getvalue(), errors.getvalue()


@pytest.mark.parametrize("export_format", ["JSON", "CSV"])
def test_visual_execution_previews_final_columns_rows_and_scalars_without_changing_export(tmp_path, export_format):
    source, html = query_files(tmp_path, export_format=export_format)
    client = Mock()
    status, screen, errors = invoke(["execute", str(source), "--html", str(html)],
                                     output_dir=tmp_path / "visual", http_client=client)
    assert status == 0 and not errors
    assert "FETCHUCCINI 1.0" in screen and "Compilación" in screen and "Resumen de ejecución" in screen
    assert "Análisis léxico" in screen and "Análisis sintáctico" in screen and "Análisis semántico" in screen
    assert "EJECUCIÓN COMPLETADA" in screen
    summary = screen.split("Resumen de ejecución", 1)[1].split("Vista previa de resultados", 1)[0]
    assert all(operation not in summary for operation in ("DISTINCT", "OFFSET", "LIMIT", "HAVING", "JOIN"))
    preview = screen.split("Vista previa de resultados", 1)[1]
    assert preview.index("nombre") < preview.index("costo") < preview.index("ausente") < preview.index("vacio")
    assert preview.index("[red]Título literal[/red]") < preview.index("Segundo")
    assert "null" in preview and '""' in preview and "35.0027" in preview
    assert re.search(r"\b0\b", preview)
    assert "\x1b" not in screen
    visual = tmp_path / "visual" / "vista" / f"datos.{export_format.lower()}"
    status, plain, _ = invoke(["execute", str(source), "--html", str(html), "--plain"],
                              output_dir=tmp_path / "plain", http_client=client)
    assert status == 0 and "Registros encontrados:" in plain and "Vista previa" not in plain
    assert visual.read_bytes() == (tmp_path / "plain" / "vista" / visual.name).read_bytes()
    if export_format == "JSON":
        records = json.loads(visual.read_text(encoding="utf-8"))
        assert records[0]["costo"] == 35.00266666666666 and records[1]["costo"] == 0.0
        assert records[0]["ausente"] is None and records[0]["vacio"] == ""
        assert all(list(record) == ["nombre", "costo", "ausente", "vacio"] for record in records)
    else:
        with visual.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        assert rows[0] == ["nombre", "costo", "ausente", "vacio"]
        assert rows[1][1:] == ["35.00266666666666", "", ""]
    client.fetch.assert_not_called()
    client.fetch_document.assert_not_called()


@pytest.mark.parametrize("option,visible", [(None, 10), (3, 3), (0, 0), (100, 12)])
def test_preview_limit_only_controls_visible_rows(tmp_path, option, visible):
    source, html = query_files(tmp_path, titles=[f"ITEM_{index:02}" for index in range(12)], prices=list(range(12)))
    arguments = ["execute", str(source), "--html", str(html)]
    if option is not None:
        arguments += ["--preview", str(option)]
    status, screen, _ = invoke(arguments, output_dir=tmp_path / "out")
    assert status == 0 and screen.count("ITEM_") == visible
    assert ("Vista previa de resultados" in screen) == bool(visible)
    records = json.loads((tmp_path / "out/vista/datos.json").read_text(encoding="utf-8"))
    assert len(records) == 12 and [record["nombre"] for record in records] == [f"ITEM_{index:02}" for index in range(12)]
    if 0 < visible < 12:
        assert f"Mostrando {visible} de 12" in screen


@pytest.mark.parametrize("export_format,expected", [("JSON", b"[]\n"), ("CSV", b"nombre,costo,ausente,vacio\r\n")])
def test_empty_result_is_successful_and_keeps_the_existing_file_schema(tmp_path, export_format, expected):
    source, html = query_files(tmp_path, export_format=export_format, titles=[], prices=[])
    status, screen, _ = invoke(["execute", str(source), "--html", str(html)], output_dir=tmp_path / "out")
    assert status == 0 and "No se encontraron registros" in screen and "EJECUCIÓN COMPLETADA" in screen
    assert (tmp_path / "out/vista" / f"datos.{export_format.lower()}").read_bytes() == expected


def test_narrow_terminal_bounds_long_unicode_text_without_truncating_the_file(tmp_path):
    original = "LARGO_" + "áéíóú " * 60
    source, html = query_files(tmp_path, titles=[original], prices=[12.5])
    status, screen, _ = invoke(["execute", str(source), "--html", str(html)],
                               output_dir=tmp_path / "out", width=58)
    assert status == 0 and max(map(cell_len, screen.splitlines())) <= 58
    assert "archivo" in screen.lower()
    assert json.loads((tmp_path / "out/vista/datos.json").read_text(encoding="utf-8"))[0]["nombre"] == original


def test_present_operations_still_report_zero_discards(tmp_path):
    source, html = query_files(tmp_path)
    source.write_text(source.read_text(encoding="utf-8").replace("SELECT titulo", "SELECT DISTINCT titulo").replace(
        # OFFSET 0 es indistinguible de ausencia en el modelo histórico;
        # DISTINCT y LIMIT sí están presentes y producen cero descartes.
        "EXPORT AS JSON", "ORDER BY costo ASC\nLIMIT 10 OFFSET 1\nEXPORT AS JSON"), encoding="utf-8")
    status, screen, _ = invoke(["execute", str(source), "--html", str(html)], output_dir=tmp_path / "out")
    summary = screen.split("Resumen de ejecución", 1)[1].split("Vista previa de resultados", 1)[0]
    assert status == 0 and "DISTINCT" in summary and "OFFSET" in summary and "LIMIT" in summary
    normalized = re.sub(r"[\u2500-\u257f|]", " ", summary)
    assert re.search(r"Duplicados eliminados\s+0\b", normalized)
    assert re.search(r"Descartados por LIMIT\s+0\b", normalized)


@pytest.mark.parametrize("plain,terminal", [(True, True), (False, False)])
def test_plain_and_noninteractive_output_keep_historical_contract_without_visual_preview(tmp_path, plain, terminal):
    source, html = query_files(tmp_path)
    arguments = ["execute", str(source), "--html", str(html)] + (["--plain"] if plain else [])
    status, screen, _ = invoke(arguments, output_dir=tmp_path / "out", terminal=terminal)
    assert status == 0 and "Registros encontrados:" in screen and "Archivo:" in screen
    assert "FETCHUCCINI 1.0" not in screen and "Vista previa" not in screen and "\x1b" not in screen
    assert not re.search(r"[\u2500-\u257f]", screen)


def test_visual_no_color_and_ascii_capabilities_are_respected(tmp_path, monkeypatch):
    source, html = query_files(tmp_path, titles=["ASCII"], prices=[1])
    monkeypatch.setenv("NO_COLOR", "1")
    status, screen, _ = invoke(["execute", str(source), "--html", str(html)],
                               output_dir=tmp_path / "no-color", color_system="standard")
    assert status == 0 and "ASCII" in screen
    # NO_COLOR prohíbe secuencias de color; estilos no cromáticos también pueden omitirse.
    assert not re.search(r"\x1b\[(?:[0-9;]*;)?(?:3[0-9]|4[0-9]|9[0-9]|10[0-7]|38|48)(?:;[0-9]+)*m", screen)

    class LegacyStream(StringIO):
        @property
        def encoding(self):
            return "cp1252"

        def write(self, text):
            text.encode(self.encoding, errors="strict")
            return super().write(text)

    status, screen, _ = invoke(["execute", str(source), "--html", str(html)],
                               output_dir=tmp_path / "ascii", stream=LegacyStream())
    assert status == 0 and not re.search(r"[\u2500-\u257f]", screen) and "ASCII" in screen


@pytest.mark.parametrize("case,code", [("lexical", "L01"), ("syntax", "P01"), ("semantic", "S20"),
                                      ("ir", "IR01"), ("runtime", "R02"), ("io", "IO01")])
def test_diagnostic_panels_preserve_codes_and_never_announce_success(tmp_path, case, code):
    client = Mock()
    if case == "ir":
        source = tmp_path / "invalid.fir.json"
        source.write_text("{", encoding="utf-8")
        arguments = ["run", str(source)]
    elif case == "runtime":
        source, html = query_files(tmp_path, titles=["Dato"], prices=["no-numérico"])
        arguments = ["execute", str(source), "--html", str(html)]
    elif case == "io":
        arguments = ["validate", str(tmp_path / "missing.wf")]
    else:
        filename = {"lexical": "07_error_lexico.wf", "syntax": "04_error_sintactico.wf",
                    "semantic": "S20_paginacion_invalida.wf"}[case]
        arguments = ["validate", str(ROOT / "tests/invalid" / filename)]
    status, screen, _ = invoke(arguments, output_dir=tmp_path / "out", http_client=client)
    assert status == 1 and code in screen
    assert "EJECUCIÓN COMPLETADA" not in screen and "COMPILACIÓN COMPLETADA" not in screen
    assert not (tmp_path / "out").exists()
    client.fetch.assert_not_called()


def test_semantic_diagnostic_source_snippet_uses_the_real_position(tmp_path):
    source = tmp_path / "error.wf"
    source.write_text('FETCH "https://example.com"\nPAGINATE NEXT ".next" MAX 0\n'
                      'EXTRACT { titulo: text FROM "h1" }\nEXPORT AS JSON TO "datos.json";', encoding="utf-8")
    result = compile_file(source)
    error, = result.diagnostics
    assert error.code == "S20" and error.line == 2
    output = StringIO()
    TerminalPresenter(Console(file=output, force_terminal=True, color_system=None, width=120, height=25)).diagnostic(error, source_path=source)
    screen = output.getvalue()
    assert "S20" in screen and 'PAGINATE NEXT ".next" MAX 0' in screen and "^" in screen
    assert re.search(rf"[Cc]olumna\s*:?[ \t]*{error.column}\b", screen)


def test_tokens_symbols_and_pretty_fir_are_real_and_do_not_write_a_fir(tmp_path):
    source, _ = query_files(tmp_path)
    status, screen, _ = invoke(["validate", str(source), "--verbose"], output_dir=tmp_path / "out")
    assert status == 0 and "Tokens reconocidos" in screen and "Lexema" in screen
    assert screen.index("KW_FETCH") < screen.index("KW_EACH") < screen.index("KW_EXTRACT")
    assert "Tabla de símbolos" in screen and "STRING" in screen and "NUMBER" in screen
    assert "Plan intermedio" in screen and '"ir_version"' in screen
    assert "nombre" in screen and "costo" in screen
    assert not (tmp_path / "out").exists()


def test_pagination_join_and_groups_use_existing_statistics_and_translate_navigation_reasons(tmp_path):
    source = ROOT / "examples/pagination_relational.wf"
    manifest = FIXTURES / "pagination_relational/manifest.json"
    status, screen, _ = invoke(["execute", str(source), "--pages-manifest", str(manifest)], output_dir=tmp_path / "out")
    assert status == 0 and "Fuentes y navegación" in screen and "Operaciones relacionales" in screen
    assert "productos" in screen and "inventario" in screen and "LEFT" in screen
    assert "Grupos" in screen and "HAVING" in screen
    assert "no_next_link" not in screen and "max_pages_reached" not in screen
    assert "Sin enlace" in screen and "Máximo" in screen and "local" in screen.lower()
    assert re.search(r"Peticiones HTTP\s+0\b", re.sub(r"[\u2500-\u257f|]", " ", screen))
    records = json.loads((tmp_path / "out/paginacion/resumen.json").read_text(encoding="utf-8"))
    assert records == [{"categoria": "B", "cantidad": 2, "stock_total": 5.0, "valor_total": 200.0},
                       {"categoria": "A", "cantidad": 3, "stock_total": 5.0, "valor_total": 50.0}]


def test_plain_text_data_cannot_inject_rich_markup_or_terminal_controls(tmp_path):
    malicious = "[red]LITERAL[/red]" + "\x1b[2J\x1b]8;;https://evil.example\x07LINK\x1b]8;;\x07"
    source, html = query_files(tmp_path, titles=[malicious], prices=[0])
    status, screen, _ = invoke(["execute", str(source), "--html", str(html)], output_dir=tmp_path / "out", width=180)
    assert status == 0 and "[red]LITERAL[/red]" in screen and "\x1b" not in screen and "\x07" not in screen
    record, = json.loads((tmp_path / "out/vista/datos.json").read_text(encoding="utf-8"))
    assert record["nombre"] == malicious


def test_verbose_urls_and_external_diagnostic_messages_are_sanitized_only_for_display(tmp_path):
    source, _ = query_files(tmp_path)
    original = source.read_text(encoding="utf-8").replace("https://example.com/catalogo", "https://example.com/catalogo?token=SECRET#private")
    source.write_text(original, encoding="utf-8")
    status, screen, _ = invoke(["validate", str(source), "--verbose"], output_dir=tmp_path / "out")
    assert status == 0 and "SECRET" not in screen and "#private" not in screen
    assert compile_file(source).plan.source_url.endswith("?token=SECRET#private")
    output = StringIO()
    presenter = TerminalPresenter(Console(file=output, force_terminal=True, color_system=None, width=120, height=25))
    presenter.diagnostic(FetchucciniRuntimeError(
        "[red]externo[/red] \x1b[2J https://user:PASS@example.com/path?token=SECRET", "R01",
        source="FETCH", page=2, url="https://user:PASS@example.com/path?token=SECRET",
    ))
    screen = output.getvalue()
    assert "[red]externo[/red]" in screen and "\x1b" not in screen
    assert "PASS" not in screen and "SECRET" not in screen


def test_presenter_does_not_read_exported_files_or_mutate_execution_records(tmp_path, monkeypatch):
    source, html = query_files(tmp_path)
    plan = compile_file(source).plan
    result = execute_plan(plan, tmp_path / "out", html=html.read_text(encoding="utf-8"))
    before = deepcopy(result.records)
    output = StringIO()
    def forbidden(*args, **kwargs):
        raise AssertionError("La vista previa intentó volver a abrir un archivo exportado.")
    monkeypatch.setattr(Path, "open", forbidden)
    TerminalPresenter(Console(file=output, force_terminal=True, color_system=None, width=120, height=25)).execution(plan, result)
    assert result.records == before and "Vista previa de resultados" in output.getvalue()


def test_execute_uses_a_single_compilation_and_invalid_source_has_no_execution_effects(tmp_path, monkeypatch):
    import src.compiler as compiler
    import src.workflow as workflow
    source, html = query_files(tmp_path)
    compile_spy = Mock(wraps=compiler.compile_file)
    monkeypatch.setattr(compiler, "compile_file", compile_spy)
    status, _, _ = invoke(["execute", str(source), "--html", str(html)], output_dir=tmp_path / "out")
    assert status == 0 and compile_spy.call_count == 1
    runtime = Mock(side_effect=AssertionError("Se ejecutó una consulta inválida."))
    monkeypatch.setattr(workflow, "execute_plan", runtime)
    status, _, _ = invoke(["execute", str(ROOT / "tests/invalid/S20_paginacion_invalida.wf")],
                          output_dir=tmp_path / "invalid")
    assert status == 1 and not (tmp_path / "invalid").exists()
    runtime.assert_not_called()


@pytest.mark.parametrize("value", ["-1", "101", "1.5", "texto"])
def test_invalid_preview_values_keep_argparse_exit_status_2(tmp_path, value):
    with pytest.raises(SystemExit) as error:
        invoke(["execute", "missing.wf", "--preview", value], output_dir=tmp_path / "out")
    assert error.value.code == 2 and not (tmp_path / "out").exists()


def test_visual_compile_and_run_remain_independent_in_a_fresh_process(tmp_path):
    source, html = query_files(tmp_path)
    out = tmp_path / "compiled-output"
    status, screen, _ = invoke(["compile", str(source), "-o", "query.fir.json"], output_dir=out)
    assert status == 0 and "COMPILACIÓN COMPLETADA" in screen and "Vista previa" not in screen
    fir = out / "query.fir.json"
    assert json.loads(fir.read_text(encoding="utf-8"))["ir_version"] == 2  # SELECT de la consulta temporal.
    before = fir.read_bytes()
    source.rename(source.with_suffix(".retirado"))
    guard = r'''
import importlib.abc
import socket
import sys
forbidden = ("antlr4", "src.compiler", "src.generated", "src.semantic", "src.ir.plan_builder")
class BlockCompiler(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if any(fullname == name or fullname.startswith(name + ".") for name in forbidden):
            raise AssertionError("Importación prohibida: " + fullname)
def no_network(*args, **kwargs):
    raise AssertionError("La presentación intentó usar la red.")
sys.meta_path.insert(0, BlockCompiler())
socket.getaddrinfo = no_network
socket.socket.connect = no_network
from rich.console import Console
from src.cli import main
raise SystemExit(main(["run", sys.argv[1], "--html", sys.argv[2], "--preview", "1"],
                      output_dir=sys.argv[3], console=Console(file=sys.stdout, force_terminal=True,
                                                             color_system=None, width=120, height=25)))
'''
    process = subprocess.run([sys.executable, "-X", "utf8", "-c", guard, str(fir), str(html), str(out)],
                              cwd=ROOT, capture_output=True, encoding="utf-8", timeout=45,
                              env={**os.environ, "NO_COLOR": "1"})
    assert process.returncode == 0, process.stdout + process.stderr
    assert "Vista previa de resultados" in process.stdout and "EJECUCIÓN COMPLETADA" in process.stdout
    assert "01 — Compilación" not in process.stdout and fir.read_bytes() == before
    assert len(json.loads((out / "vista/datos.json").read_text(encoding="utf-8"))) == 2
