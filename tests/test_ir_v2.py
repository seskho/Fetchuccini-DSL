"""FIR v2: esquema exacto, compatibilidad v1, semántica y límites de recursos."""

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path

import pytest

from src.ir.errors import IRValidationError
from src.ir.models import (
    AndExpression, Comparison, ContainsExpression, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, Identifier, InExpression, IsNullExpression,
    NotExpression, NumberLiteral, OrderItem, OrExpression, ProjectionItem, StringLiteral,
)
from src.ir.serialization import export_plan, load_plan, plan_from_dict, plan_to_dict, plan_version
from src.ir.validator import MAX_IR_BYTES, validate_document, validate_plan


def legacy_plan():
    return ExecutionPlan(
        "https://example.com/", "article",
        (FieldPlan("titulo", "text", "h1", None, "STRING", 3, 4),
         FieldPlan("precio", "text", ".price", None, "NUMBER", 4, 4)),
        None, "JSON", "datos.json",
    )


def extended_plan():
    return replace(
        legacy_plan(),
        derived_fields=(
            DerivedFieldPlan("limpio", FunctionCall("UPPER", (
                FunctionCall("TRIM", (Identifier("titulo"),), 7, 18),
            ), 7, 12), "STRING", 7, 4),
            DerivedFieldPlan("total", FunctionCall("ADD", (
                Identifier("precio"), NumberLiteral(-5.5),
            ), 8, 11), "NUMBER", 8, 4),
        ),
        filter_expression=AndExpression((
            NotExpression(IsNullExpression(Identifier("limpio"), False, 10, 10)),
            OrExpression((
                InExpression(Identifier("total"), (NumberLiteral(10), NumberLiteral(20)), 10, 40),
                ContainsExpression(Identifier("limpio"), StringLiteral("Álgebra, ñ"), 11, 9),
            )),
        )),
        projection=(ProjectionItem("limpio", "nombre", 12, 7), ProjectionItem("total", "valor", 12, 25)),
        distinct=True, order_by=(OrderItem("valor", "DESC", 13, 9), OrderItem("nombre", "ASC", 13, 22)),
        limit=10, offset=2,
    )


def changed(document, path, value):
    result = deepcopy(document)
    target = result
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value
    return result


def test_all_eight_new_nodes_round_trip_and_preserve_positions_order_and_types(tmp_path):
    plan = extended_plan()
    document = plan_to_dict(plan)
    assert document["ir_version"] == 2
    assert len(document["plan"]) == 13  # Supera el antiguo límite arbitrario de nueve.
    assert "ir_version" not in document["plan"]
    restored = plan_from_dict(document)
    assert restored == plan
    assert restored.ir_version == 2
    assert plan_to_dict(restored) == document
    assert restored.derived_fields[0].expression.arguments[0].line == 7
    assert restored.derived_fields[1].expression.arguments[1].value == -5.5
    assert restored.projection[0].output_name == "nombre"
    assert tuple(item.field_name for item in restored.order_by) == ("valor", "nombre")
    assert all(type(value) is tuple for value in (
        restored.derived_fields, restored.derived_fields[0].expression.arguments,
        restored.projection, restored.order_by, restored.filter_expression.operands,
    ))
    first = export_plan(plan, "compiled/plan.fir.json", tmp_path)
    second = export_plan(restored, "compiled/otra.fir.json", tmp_path)
    assert first.read_bytes() == second.read_bytes()
    assert "Álgebra, ñ" in first.read_text(encoding="utf-8")
    assert load_plan(first) == plan


def test_legacy_plans_keep_the_exact_v1_schema_and_loaded_metadata(tmp_path):
    original = legacy_plan()
    document = plan_to_dict(original)
    assert document["ir_version"] == 1
    assert set(document["plan"]) == {
        "node", "source_url", "each_selector", "fields", "filter_expression", "export_format", "export_path",
    }
    restored = plan_from_dict(document)
    assert restored == original and restored.ir_version == 1
    assert plan_to_dict(restored) == document
    assert load_plan(export_plan(restored, "historico.json", tmp_path)).ir_version == 1


def test_explicit_v2_without_new_operations_remains_v2_after_loading():
    plan = replace(legacy_plan(), ir_version=2)
    document = plan_to_dict(plan)
    assert document["ir_version"] == 2
    assert plan_to_dict(plan_from_dict(document)) == document
    assert document["plan"]["derived_fields"] == []
    assert document["plan"]["projection"] is None


@pytest.mark.parametrize("extension", [
    {"derived_fields": (DerivedFieldPlan("copia", Identifier("titulo"), "STRING"),)},
    {"projection": (ProjectionItem("titulo", "titulo"),)},
    {"order_by": (OrderItem("titulo"),)},
    {"limit": 0},
    {"filter_expression": NotExpression(Comparison(Identifier("precio"), ">", NumberLiteral(10)))},
    {"filter_expression": InExpression(Identifier("precio"), (NumberLiteral(10),))},
    {"filter_expression": ContainsExpression(Identifier("titulo"), StringLiteral("a"))},
    {"filter_expression": IsNullExpression(Identifier("titulo"))},
])
def test_each_extension_selects_version_two_without_manual_metadata(extension):
    plan = replace(legacy_plan(), **extension)
    assert plan_version(plan) == 2
    assert plan_to_dict(plan)["ir_version"] == 2


def test_v1_metadata_cannot_silently_drop_new_operations():
    loaded = plan_from_dict(plan_to_dict(legacy_plan()))
    with pytest.raises(IRValidationError) as caught:
        plan_to_dict(replace(loaded, limit=2))
    assert caught.value.code == "IR03"
    assert caught.value.path == "plan.ir_version"


@pytest.mark.parametrize("alias", ["SELECT", "DERIVE", "LIMIT", "OFFSET", "UPPER", "NOT", "NULL", "ORDER", "ROUND"])
def test_v1_uses_historical_reserved_identifiers_while_v2_uses_current_ones(alias):
    plan = replace(legacy_plan(), fields=(FieldPlan(alias, "text", "h1"),), each_selector=None)
    document = plan_to_dict(plan)
    assert document["ir_version"] == 1
    assert plan_to_dict(plan_from_dict(document)) == document
    with pytest.raises(IRValidationError) as caught:
        plan_to_dict(replace(plan, ir_version=2))
    assert caught.value.code == "IR04"
    assert caught.value.path == "plan.fields[0].alias"


@pytest.mark.parametrize("version", [0, 3, 99, True, 2.0, "2", None, []])
def test_unsupported_versions_are_controlled_ir02(version):
    document = plan_to_dict(extended_plan())
    document["ir_version"] = version
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR02"


@pytest.mark.parametrize("name", ["derived_fields", "projection", "distinct", "order_by", "limit", "offset"])
def test_v2_properties_are_forbidden_in_a_document_declared_v1(name):
    legacy = plan_to_dict(legacy_plan())
    legacy["plan"][name] = plan_to_dict(extended_plan())["plan"][name]
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(legacy)


def test_version_two_header_does_not_make_a_version_one_shape_valid():
    document = plan_to_dict(legacy_plan())
    document["ir_version"] = 2
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("property", ["derived_fields", "projection", "distinct", "order_by", "limit", "offset"])
def test_all_new_plan_properties_are_mandatory(property):
    document = plan_to_dict(extended_plan())
    del document["plan"][property]
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("path,value", [
    (("plan", "html_file"), "secreto.html"),
    (("plan", "derived_fields", 0, "expression", "node"), "__import__"),
    (("plan", "derived_fields", 0, "expression", "module"), "os"),
    (("plan", "projection", 0, "unknown"), 1),
    (("plan", "order_by", 0, "unknown"), 1),
    (("plan", "distinct"), 1),
    (("plan", "limit"), True),
    (("plan", "offset"), False),
    (("plan", "limit"), 2.0),
    (("plan", "projection"), []),
    (("plan", "derived_fields", 0, "line"), -1),
    (("plan", "order_by", 0, "column"), True),
    (("plan", "filter_expression", "operands", 0, "operand", "negated"), 0),
    (("plan", "filter_expression", "operands", 1, "operands", 0, "values"), []),
    (("plan", "derived_fields", 1, "expression", "arguments", 1, "value"), float("inf")),
])
def test_v2_unknown_properties_types_and_values_are_ir03(path, value):
    document = changed(plan_to_dict(extended_plan()), path, value)
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR03"


@pytest.mark.parametrize("node,path", [
    ({"node": "Identifier", "name": "precio"}, ("plan", "derived_fields", 0)),
    ({"node": "ProjectionItem", "source_name": "titulo", "output_name": "x", "line": 0, "column": 0},
     ("plan", "derived_fields", 0, "expression")),
    ({"node": "Identifier", "name": "precio"},
     ("plan", "filter_expression", "operands", 1, "operands", 0, "values", 0)),
    ({"node": "FunctionCall", "name": "TRIM", "arguments": [{"node": "Identifier", "name": "titulo"}], "line": 0, "column": 0},
     ("plan", "filter_expression", "operands", 1, "operands", 1, "left")),
])
def test_nodes_are_accepted_only_in_their_declared_positions(node, path):
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(changed(plan_to_dict(extended_plan()), path, node))


@pytest.mark.parametrize("path,value,rule", [
    (("plan", "derived_fields", 0, "expression", "name"), "DOWNLOAD", "S19"),
    (("plan", "derived_fields", 0, "expression", "arguments"), [], "S19"),
    (("plan", "derived_fields", 0, "expression", "arguments", 0, "arguments", 0, "name"), "futuro", "S02"),
    (("plan", "derived_fields", 0, "inferred_type"), "NUMBER", "S19"),
    (("plan", "derived_fields", 0, "inferred_type"), "AUTO", "S19"),
    (("plan", "derived_fields", 0, "inferred_type"), "ANYTHING", "S19"),
    (("plan", "derived_fields", 0, "alias"), "titulo", "S18"),
    (("plan", "derived_fields", 1, "alias"), "limpio", "S18"),
    (("plan", "projection", 0, "source_name"), "futuro", "S02"),
    (("plan", "projection", 1, "output_name"), "nombre", "S18"),
    (("plan", "order_by", 0, "field_name"), "precio", "S10"),
    (("plan", "order_by", 0, "direction"), "DOWN", "S10"),
    (("plan", "limit"), -1, "S09"),
    (("plan", "limit"), 2147483648, "S09"),
    (("plan", "offset"), -1, "S09"),
    (("plan", "offset"), 2147483648, "S09"),
    (("plan", "filter_expression", "operands", 1, "operands", 1, "left", "name"), "precio", "S08"),
    (("plan", "export_path"), "../escape.json", None),
    (("plan", "export_path"), "C:/escape.json", None),
])
def test_semantic_tampering_reports_ir04_and_the_original_rule(path, value, rule):
    document = changed(plan_to_dict(extended_plan()), path, value)
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR04"
    assert caught.value.path.startswith("plan")
    if rule:
        assert rule in caught.value.message


def test_derive_cannot_reference_later_derived_fields():
    document = plan_to_dict(extended_plan())
    document["plan"]["derived_fields"][0]["expression"] = {"node": "Identifier", "name": "total"}
    with pytest.raises(IRValidationError, match="S02"):
        plan_from_dict(document)


def test_order_cannot_repeat_criteria_and_offset_requires_limit():
    plan = extended_plan()
    with pytest.raises(IRValidationError, match="S10"):
        plan_to_dict(replace(plan, order_by=(OrderItem("valor"), OrderItem("valor", "DESC"))))
    with pytest.raises(IRValidationError, match="S09"):
        plan_to_dict(replace(plan, limit=None))


def test_duplicate_keys_in_new_nodes_are_rejected_before_semantics(tmp_path):
    payload = json.dumps(plan_to_dict(extended_plan())).replace('"distinct": true', '"distinct": true, "distinct": false')
    source = tmp_path / "duplicate.fir.json"
    source.write_text(payload, encoding="utf-8")
    with pytest.raises(IRValidationError) as caught:
        load_plan(source)
    assert caught.value.code == "IR03" and caught.value.path == "plan.distinct"


@pytest.mark.parametrize("kind", ["not", "function"])
def test_new_recursive_nodes_obey_the_exact_depth_boundary(kind):
    def nested(count):
        if kind == "not":
            expression = Comparison(Identifier("precio"), ">", NumberLiteral(1))
            for _ in range(count):
                expression = NotExpression(expression)
            return replace(legacy_plan(), filter_expression=expression)
        expression = Identifier("titulo")
        for _ in range(count):
            expression = FunctionCall("TRIM", (expression,))
        return replace(legacy_plan(), derived_fields=(DerivedFieldPlan("limpio", expression, "STRING"),))
    boundary = nested(125)
    assert plan_from_dict(plan_to_dict(boundary)) == boundary
    with pytest.raises(IRValidationError) as caught:
        plan_to_dict(nested(126))
    assert caught.value.code == "IR05"


def test_new_nodes_are_included_in_the_total_node_budget(monkeypatch):
    import src.ir.validator as validator
    plan = replace(legacy_plan(), limit=1, filter_expression=NotExpression(
        IsNullExpression(Identifier("titulo"))))
    # Plan+2FieldPlan+Not+IsNull+Identifier = 6, no listas JSON envolventes.
    monkeypatch.setattr(validator, "MAX_PLAN_NODES", 6)
    assert validate_plan(plan) is None
    monkeypatch.setattr(validator, "MAX_PLAN_NODES", 5)
    with pytest.raises(IRValidationError, match="IR05"):
        validate_plan(plan)


def test_v2_size_limit_is_checked_before_creating_output_directories(tmp_path):
    plan = replace(legacy_plan(), derived_fields=(
        DerivedFieldPlan("enorme", StringLiteral("ñ" * (MAX_IR_BYTES // 2)), "STRING"),
    ))
    with pytest.raises(IRValidationError, match="IR05"):
        export_plan(plan, "nuevo/enorme.fir.json", tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_cyclic_new_nodes_are_controlled_in_dataclass_and_dictionary_inputs():
    expression = NotExpression(Comparison(Identifier("precio"), ">", NumberLiteral(1)))
    object.__setattr__(expression, "operand", expression)
    with pytest.raises(IRValidationError, match="IR05"):
        validate_plan(replace(legacy_plan(), filter_expression=expression))
    document = plan_to_dict(extended_plan())
    cycle = {"node": "NotExpression"}
    cycle["operand"] = cycle
    document["plan"]["filter_expression"] = cycle
    with pytest.raises(IRValidationError, match="IR05"):
        validate_document(document)
