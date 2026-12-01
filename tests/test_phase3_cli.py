"""Prevalidación completa de entradas HTML y protección contra escrituras."""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.cli import main

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
QUERY = ROOT / "examples/relational_advanced.wf"
TRADITIONAL = ROOT / "examples/aggregate_global.wf"
PRODUCTS = str(FIXTURES / "productos_join.html")
INVENTORY = str(FIXTURES / "inventario_join.html")
DESTINATION = "resumen/inventario.json"


def options(*entries):
    return [argument for entry in entries for argument in ("--source-html", entry)]


@pytest.mark.parametrize("entries", [
    (f"productos={PRODUCTS}",),
    (f"productos={PRODUCTS}", f"productos={PRODUCTS}", f"inventario={INVENTORY}"),
    (f"productos={PRODUCTS}", f"otra={INVENTORY}"),
    ("productos=", f"inventario={INVENTORY}"),
    ("productos", f"inventario={INVENTORY}"),
    (f"productos={PRODUCTS}", "inventario=no-existe.html"),
])
def test_invalid_associations_block_http_and_export_of_both_outputs(entries, tmp_path, capsys):
    client = Mock()
    assert main(["execute", str(QUERY), "--emit-ir", "consulta.fir.json", *options(*entries)],
                output_dir=tmp_path, http_client=client) == 1
    assert "[R07]" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())
    client.fetch.assert_not_called()


def test_named_sources_can_read_unicode_and_spaces_in_fir_run(tmp_path, capsys):
    client = Mock()
    local = tmp_path / "Catálogo ñ = Perú.html"
    local.write_bytes(Path(PRODUCTS).read_bytes())
    assert main(["compile", str(QUERY)], output_dir=tmp_path, http_client=client) == 0
    fir = tmp_path / "compiled/relational_advanced.fir.json"
    assert json.loads(fir.read_text(encoding="utf-8"))["ir_version"] == 3
    assert main(["run", str(fir), *options(f"productos={local}", f"inventario={INVENTORY}")],
                output_dir=tmp_path, http_client=client) == 0
    output = capsys.readouterr().out
    assert "FIR v3:" in output and "Grupos: 2" in output and "LEFT JOIN inventario:" in output
    client.fetch.assert_not_called()


@pytest.mark.parametrize("source,flag", [(QUERY, ["--html", PRODUCTS]),
                                        (TRADITIONAL, options(f"productos={PRODUCTS}"))])
def test_flags_are_restricted_to_their_source_mode(source, flag, tmp_path, capsys):
    client = Mock()
    assert main(["execute", str(source), *flag], output_dir=tmp_path, http_client=client) == 1
    assert "[R07]" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())
    client.fetch.assert_not_called()


@pytest.mark.parametrize("command", ["compile", "validate", "execute"])
def test_incompatible_flags_are_usage_errors(command):
    arguments = [command, str(QUERY), *options(f"productos={PRODUCTS}")]
    if command == "execute":
        arguments.extend(["--html", PRODUCTS])
    with pytest.raises(SystemExit) as caught:
        main(arguments)
    assert caught.value.code == 2


@pytest.mark.parametrize("target", [DESTINATION, "entrada.fir.json"])
def test_rejects_replacing_an_input_even_if_it_has_a_json_extension(target, tmp_path, capsys):
    client = Mock()
    local = tmp_path / target
    local.parent.mkdir(parents=True, exist_ok=True)
    original = Path(PRODUCTS).read_bytes()
    local.write_bytes(original)
    assert main(["execute", str(QUERY), "--emit-ir", "entrada.fir.json",
                 *options(f"productos={local}", f"inventario={INVENTORY}")],
                output_dir=tmp_path, http_client=client) == 1
    assert "[R07]" in capsys.readouterr().out
    assert local.read_bytes() == original
    assert len([file for file in tmp_path.rglob("*") if file.is_file()]) == 1
    client.fetch.assert_not_called()


def test_run_protects_a_hardlink_target_of_html_input(tmp_path, capsys):
    client = Mock()
    assert main(["compile", str(QUERY)], output_dir=tmp_path, http_client=client) == 0
    fir = tmp_path / "compiled/relational_advanced.fir.json"
    local = tmp_path / "entrada.html"
    original = Path(PRODUCTS).read_bytes()
    local.write_bytes(original)
    destination = tmp_path / DESTINATION
    destination.parent.mkdir()
    destination.hardlink_to(local)
    assert main(["run", str(fir), *options(f"productos={local}", f"inventario={INVENTORY}")],
                output_dir=tmp_path, http_client=client) == 1
    assert "[R07]" in capsys.readouterr().out
    assert local.read_bytes() == destination.read_bytes() == original
    client.fetch.assert_not_called()


def test_forbidden_join_in_manipulated_fir_stops_before_read_or_http(tmp_path, capsys):
    client = Mock()
    assert main(["compile", str(QUERY)], output_dir=tmp_path, http_client=client) == 0
    fir = tmp_path / "compiled/relational_advanced.fir.json"
    document = json.loads(fir.read_text(encoding="utf-8"))
    document["plan"]["joins"][0]["operator"] = ">"
    fir.write_text(json.dumps(document), encoding="utf-8")
    assert main(["run", str(fir), *options("productos=inexistente.html", f"inventario={INVENTORY}")],
                output_dir=tmp_path, http_client=client) == 1
    output = capsys.readouterr().out
    assert "IR04" in output and "S14" in output and "[R07]" not in output
    client.fetch.assert_not_called()
    assert not (tmp_path / DESTINATION).exists()

