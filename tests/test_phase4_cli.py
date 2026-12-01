"""Prevalidación de entradas de navegación y protección de archivos de la CLI."""

import json
import os
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.cli import main


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
FIXTURES = ROOT / "tests/fixtures"
PAGED = EXAMPLES / "pagination_local.wf"
CATALOG_URL = "https://example.com/catalogo/page-1.html"


def write_manifest(path, pages):
    path.write_text(json.dumps({"manifest_version": 1, "pages": pages}, ensure_ascii=False), encoding="utf-8")
    return path


@pytest.mark.parametrize("command", ["validate", "compile"])
@pytest.mark.parametrize("option", ["--allow-origin", "--pages-manifest"])
def test_network_options_are_only_for_runs(command, option, tmp_path):
    with pytest.raises(SystemExit) as error:
        main([command, str(PAGED), option, "irrelevante"], output_dir=tmp_path)
    assert error.value.code == 2
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("other", ["--allow-origin", "--html", "--source-html"])
def test_local_manifest_is_exclusive(other, tmp_path):
    with pytest.raises(SystemExit) as error:
        main(["execute", str(PAGED), "--pages-manifest", "manifest.json", other, "https://example.com"],
             output_dir=tmp_path)
    assert error.value.code == 2
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("example,option,value", [
    ("pagination_local.wf", "--html", "definitely-absent.html"),
    ("pagination_relational.wf", "--source-html", "productos=definitely-absent.html"),
])
def test_single_document_input_cannot_satisfy_paginate(example, option, value, tmp_path, capsys):
    assert main(["execute", str(EXAMPLES / example), option, value, "--emit-ir", "plan.fir.json"],
                output_dir=tmp_path) == 1
    assert "[R09]" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


def test_invalid_authorization_precedes_emit_and_requests(tmp_path, capsys):
    assert main(["execute", str(PAGED), "--allow-origin", "https://example.com/path", "--emit-ir", "plan.fir.json"],
                output_dir=tmp_path) == 1
    assert "origen" in capsys.readouterr().out.lower()
    assert not list(tmp_path.iterdir())


def test_quotes_origin_is_blocked_before_network(tmp_path, capsys):
    assert main(["execute", str(EXAMPLES / "quotes_pagination.wf")], output_dir=tmp_path) == 1
    message = capsys.readouterr().out
    assert "[R01]" in message and "quotes.toscrape.com" in message
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("manifest_content", ["{", '{"manifest_version": 1, "pages": {}}'])
def test_invalid_manifest_precedes_emit_and_requests(tmp_path, capsys, manifest_content):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(manifest_content, encoding="utf-8")
    out = tmp_path / "resultados"
    assert main(["execute", str(PAGED), "--pages-manifest", str(manifest), "--emit-ir", "plan.fir.json"],
                output_dir=out) == 1
    assert "[R11]" in capsys.readouterr().out
    assert not out.exists()


def test_next_page_missing_is_an_error_without_fallback_or_clobber(tmp_path, capsys):
    (tmp_path / "página inicial.html").write_bytes((FIXTURES / "pagination/page-1.html").read_bytes())
    manifest = write_manifest(tmp_path / "manifest.json", {CATALOG_URL: "página inicial.html"})
    out = tmp_path / "resultados"
    csv_file = out / "paginacion/catalogo.csv"
    csv_file.parent.mkdir(parents=True)
    csv_file.write_bytes(b"previo\n")
    client = Mock()
    assert main(["execute", str(PAGED), "--pages-manifest", str(manifest), "--emit-ir", "plan.fir.json"],
                output_dir=out, http_client=client) == 1
    assert "[R11]" in (message := capsys.readouterr().out)
    assert "página 2" in message and "/catalogo/page-2.html" in message
    assert csv_file.read_bytes() == b"previo\n"
    assert (out / "plan.fir.json").is_file()
    client.fetch.assert_not_called()
    client.fetch_document.assert_not_called()


@pytest.mark.parametrize("collision", ["export", "fir", "manifest", "hardlink"])
def test_all_manifest_inputs_are_protected_before_writes(tmp_path, capsys, collision):
    (tmp_path / "inicio.html").write_text("<html></html>", encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    export = tmp_path / "paginacion/catalogo.csv"
    export.parent.mkdir()
    emit = "plan.fir.json"
    pages = {CATALOG_URL: "inicio.html"}
    if collision in {"export", "hardlink"}:
        export.write_text("conservar", encoding="utf-8")
        entry = "paginacion/catalogo.csv"
        if collision == "hardlink":
            entry = "enlace.html"
            os.link(export, tmp_path / entry)
        pages["https://example.com/no-utilizado"] = entry
    elif collision == "fir":
        (tmp_path / emit).write_text("conservar", encoding="utf-8")
        pages["https://example.com/no-utilizado"] = emit
    else:
        emit = "manifest.fir.json"
        manifest = tmp_path / emit
    write_manifest(manifest, pages)
    before = {file: file.read_bytes() for file in tmp_path.rglob("*") if file.is_file()}
    assert main(["execute", str(PAGED), "--pages-manifest", str(manifest), "--emit-ir", emit], output_dir=tmp_path) == 1
    assert "[R11]" in capsys.readouterr().out
    assert {file: file.read_bytes() for file in tmp_path.rglob("*") if file.is_file()} == before


def test_compile_or_execute_does_not_overwrite_source_hardlink(tmp_path, capsys):
    source = tmp_path / "consulta.wf"
    original = PAGED.read_bytes()
    source.write_bytes(original)
    out = tmp_path / "out"
    out.mkdir()
    os.link(source, out / "consulta.fir.json")
    assert main(["compile", str(source), "-o", "consulta.fir.json"], output_dir=out) == 1
    out_csv = out / "paginacion/catalogo.csv"
    out_csv.parent.mkdir()
    os.link(source, out_csv)
    assert main(["execute", str(source), "--pages-manifest", str(FIXTURES / "pagination/manifest.json")],
                output_dir=out) == 1
    assert "ruta protegida" in (message := capsys.readouterr().out) or "mismo archivo" in message
    assert source.read_bytes() == out_csv.read_bytes() == original
