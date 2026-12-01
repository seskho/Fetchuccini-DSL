"""Round-trip FIR, compatibilidad histórica y lectura JSON con recursos acotados."""

from dataclasses import replace
import json
from pathlib import Path

import pytest

from src.compiler import compile_file, compile_source
from src.ir.errors import IRValidationError
from src.ir.models import AndExpression, Comparison, Identifier, NumberLiteral, StringLiteral
from src.ir.serialization import export_plan, load_plan, plan_from_dict, plan_to_dict
from src.ir.validator import MAX_IR_BYTES, MAX_PLAN_NODES


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("filename", [
    "tests/valid/01_consulta_basica.wf", "tests/valid/02_extraccion_multiple.wf",
    "tests/valid/03_filtro_complejo.wf", "tests/valid/04_filtro_or.wf",
    "tests/valid/05_precedencia_logica.wf", "examples/books_demo.wf",
    "examples/books_json.wf", "examples/catalogo_local.wf",
])
def test_round_trip_of_historical_and_current_queries(filename):
    original = compile_file(ROOT / filename).plan
    document = plan_to_dict(original)
    restored = plan_from_dict(document)
    assert restored == original
    assert plan_to_dict(restored) == document
    assert type(restored.fields) is tuple
    assert type(document["plan"]["fields"]) is list


def test_round_trip_preserves_groups_negative_literals_regex_and_locations():
    source = r'''FETCH "https://example.com"
EACH "article"
EXTRACT {
    categoria: text FROM ".cat" AS STRING,
    precio: regex("-?[0-9]+\\.[0-9]+") FROM ".price" AS NUMBER,
    enlace: attr("href") FROM "a"
}
WHERE (categoria == "Café, té y ñ" OR precio < -25.5) AND precio != 0
EXPORT AS CSV TO "catalogo/datos.csv";'''
    result = compile_source(source)
    assert result.success, result.diagnostics
    document = plan_to_dict(result.plan)
    restored = plan_from_dict(document)
    assert restored == result.plan
    assert plan_to_dict(restored) == document
    assert restored.fields[1].extractor_argument == r"-?[0-9]+\.[0-9]+"
    assert restored.fields[0].line == 4 and restored.fields[0].column == 4
    assert type(restored.filter_expression.operands) is tuple
    assert isinstance(restored.filter_expression, AndExpression)


def test_json_integer_literal_keeps_its_exact_value(make_plan):
    original = make_plan(where="WHERE titulo > 1")
    document = plan_to_dict(original)
    integer = 2 ** 80 + 17
    document["plan"]["filter_expression"]["right"]["value"] = integer
    restored = plan_from_dict(document)
    assert type(restored.filter_expression.right.value) is int
    assert restored.filter_expression.right.value == integer
    assert plan_to_dict(restored) == document


def test_export_is_deterministic_utf8_and_loads_legacy_json_extension(make_plan, tmp_path):
    plan = make_plan(where='WHERE titulo == "Café y ñ 🍝"')
    first = export_plan(plan, "plans/demo.fir.json", tmp_path)
    second = export_plan(plan, "plans/historical.json", tmp_path)
    assert first.read_bytes() == second.read_bytes()
    assert first.read_bytes().endswith(b"\n")
    assert "Café y ñ 🍝" in first.read_text(encoding="utf-8")
    assert json.loads(first.read_text(encoding="utf-8")) == plan_to_dict(plan)
    assert load_plan(first) == load_plan(second) == plan
    assert not list(tmp_path.rglob("*.tmp"))


def test_legacy_version_one_document_with_default_positions(make_plan, tmp_path):
    plan = make_plan(each="")
    document = {
        "ir_version": 1,
        "plan": {
            "node": "ExecutionPlan", "source_url": "https://books.toscrape.com/",
            "each_selector": None,
            "fields": [{
                "node": "FieldPlan", "alias": "titulo", "extractor_type": "text",
                "selector": "h3 a", "extractor_argument": None, "declared_type": "AUTO",
                "line": 0, "column": 0,
            }],
            "filter_expression": None, "export_format": "JSON", "export_path": "datos.json",
        },
    }
    legacy = tmp_path / "hito2.json"
    legacy.write_text(json.dumps(document), encoding="utf-8")
    restored = load_plan(legacy)
    assert restored == replace(plan, fields=(replace(plan.fields[0], line=0, column=0),))
    assert plan_to_dict(restored) == document


@pytest.mark.parametrize("prefix", [b"", b"\xef\xbb\xbf"])
def test_reader_accepts_utf8_with_optional_bom(make_plan, tmp_path, prefix):
    path = tmp_path / "utf8.fir.json"
    plan = make_plan()
    path.write_bytes(prefix + json.dumps(plan_to_dict(plan), ensure_ascii=False).encode("utf-8"))
    assert load_plan(path) == plan


@pytest.mark.parametrize("content", [b"", b"{", b"[] {}", b'{"a":1,}', b"\xff\xfe\xff"])
def test_malformed_json_or_invalid_utf8_is_ir01(content, tmp_path):
    path = tmp_path / "invalid.fir.json"
    path.write_bytes(content)
    with pytest.raises(IRValidationError) as caught:
        load_plan(path)
    assert caught.value.code == "IR01" and caught.value.phase == "ir"


def test_missing_file_directory_and_permission_error_are_ir01(tmp_path, monkeypatch):
    for path in (tmp_path / "missing.fir.json", tmp_path):
        with pytest.raises(IRValidationError, match="IR01"):
            load_plan(path)
    monkeypatch.setattr(Path, "open", lambda *args, **kwargs: (_ for _ in ()).throw(PermissionError("Permiso simulado")))
    with pytest.raises(IRValidationError, match="IR01"):
        load_plan(tmp_path / "denied.fir.json")


@pytest.mark.parametrize("payload,path", [
    ('{"ir_version":1,"ir_version":1,"plan":{}}', "ir_version"),
    ('{"ir_version":1,"plan":{"node":"ExecutionPlan","node":"ExecutionPlan"}}', "plan.node"),
    ('{"ir_version":1,"plan":{"fields":[{"alias":"a","alias":"b"}]}}', "plan.fields[0].alias"),
])
def test_duplicate_json_keys_are_rejected_at_their_structural_path(payload, path, tmp_path):
    source = tmp_path / "duplicate.fir.json"
    source.write_text(payload, encoding="utf-8")
    with pytest.raises(IRValidationError) as caught:
        load_plan(source)
    assert caught.value.code == "IR03" and caught.value.path == path


@pytest.mark.parametrize("literal", ["NaN", "Infinity", "-Infinity", "1e9999"])
def test_nonstandard_or_overflowing_numbers_are_not_loaded(literal, make_plan, tmp_path):
    plan = make_plan(where="WHERE titulo > 1")
    payload = json.dumps(plan_to_dict(plan)).replace('"value": 1.0', '"value": ' + literal)
    source = tmp_path / "nonfinite.fir.json"
    source.write_text(payload, encoding="utf-8")
    with pytest.raises(IRValidationError) as caught:
        load_plan(source)
    assert caught.value.code == "IR03"
    assert caught.value.path == "plan.filter_expression.right.value"


@pytest.mark.parametrize("payload", [
    '{"ir_version":1,"plan":{},"\\ud800":1}',
    '{"ir_version":1,"plan":{"\\udfff":1}}',
    '{"ir_version":1,"plan":{"\\ud800":1,"\\ud800":2}}',
])
def test_unpaired_surrogates_in_keys_produce_printable_diagnostics(payload, tmp_path):
    source = tmp_path / "unicode-key.fir.json"
    source.write_text(payload, encoding="ascii")
    with pytest.raises(IRValidationError) as caught:
        load_plan(source)
    assert caught.value.code == "IR03"
    str(caught.value).encode("utf-8")


def test_unpaired_surrogate_literal_is_controlled(make_plan, tmp_path):
    document = plan_to_dict(make_plan(where='WHERE titulo == "texto"'))
    document["plan"]["filter_expression"]["right"]["value"] = "\ud800"
    source = tmp_path / "unicode-value.fir.json"
    source.write_text(json.dumps(document), encoding="ascii")
    with pytest.raises(IRValidationError) as caught:
        load_plan(source)
    assert caught.value.code == "IR03"
    assert caught.value.path == "plan.filter_expression.right.value"
    str(caught.value).encode("utf-8")


def test_file_size_limit_counts_actual_utf8_bytes_including_whitespace(make_plan, tmp_path):
    plan = make_plan()
    payload = json.dumps(plan_to_dict(plan)).encode("utf-8")
    source = tmp_path / "maximum.fir.json"
    source.write_bytes(payload + b" " * (MAX_IR_BYTES - len(payload)))
    assert load_plan(source) == plan
    with source.open("ab") as stream:
        stream.write(b" ")
    with pytest.raises(IRValidationError, match="IR05"):
        load_plan(source)


def test_export_size_is_checked_before_creating_directories(make_plan, tmp_path):
    plan = make_plan()
    expression = Comparison(Identifier("titulo"), "==", StringLiteral("ñ" * (MAX_IR_BYTES // 2)))
    with pytest.raises(IRValidationError, match="IR05"):
        export_plan(replace(plan, filter_expression=expression), "new/large.fir.json", tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_overlong_json_array_is_rejected_before_expanding_paths(tmp_path):
    source = tmp_path / "overlong.fir.json"
    source.write_text('{"ir_version":1,"plan":{"fields":[' + ','.join("0" for _ in range(MAX_PLAN_NODES + 1)) + ']}}', encoding="utf-8")
    with pytest.raises(IRValidationError, match="IR05"):
        load_plan(source)


def test_json_reader_recursion_limit_is_controlled(tmp_path):
    source = tmp_path / "too-deep.fir.json"
    source.write_text("[" * 1000 + "0" + "]" * 1000, encoding="utf-8")
    with pytest.raises(IRValidationError, match="IR05"):
        load_plan(source)


def test_json_recursion_failure_is_translated_to_ir05(tmp_path, monkeypatch):
    source = tmp_path / "reader.fir.json"
    source.write_text("{}", encoding="utf-8")
    def reader_limit(*args, **kwargs):
        raise RecursionError("Límite simulado del lector JSON")
    monkeypatch.setattr(json, "loads", reader_limit)
    with pytest.raises(IRValidationError, match="IR05"):
        load_plan(source)
