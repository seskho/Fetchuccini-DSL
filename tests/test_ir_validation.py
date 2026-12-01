"""FIR manipulado: esquema exacto, semántica compartida y presupuestos del plan."""

from copy import deepcopy
from dataclasses import replace
import math

import pytest

from src.ir.errors import IRValidationError
from src.ir.models import AndExpression, Comparison, ExecutionPlan, FieldPlan, Identifier, NumberLiteral, StringLiteral
from src.ir.serialization import plan_from_dict, plan_to_dict
from src.ir.validator import MAX_PLAN_NODES, validate_document, validate_plan


@pytest.fixture
def document(make_plan):
    return plan_to_dict(make_plan(where="WHERE titulo > 1"))


def set_property(document, path, value):
    target = document
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value


@pytest.mark.parametrize("root", [None, [], "FIR", 1, True])
def test_document_root_requires_an_object(root):
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(root)


@pytest.mark.parametrize("version", [0, 4, 99, "1", 1.0, True, None, [], {}])
def test_unsupported_integer_or_wrongly_typed_versions_are_rejected(version, document):
    document["ir_version"] = version
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR02" and caught.value.path == "ir_version"


@pytest.mark.parametrize("path", [
    (), ("plan",), ("plan", "fields", 0), ("plan", "filter_expression"),
    ("plan", "filter_expression", "left"), ("plan", "filter_expression", "right"),
])
def test_unknown_properties_are_rejected_in_every_node(path, document):
    target = document
    for part in path:
        target = target[part]
    target["html_file"] = "secreto.html"
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("path,key", [
    ((), "ir_version"), ((), "plan"),
    (("plan",), "source_url"), (("plan",), "each_selector"),
    (("plan",), "fields"), (("plan",), "filter_expression"),
    (("plan",), "export_format"), (("plan",), "export_path"),
    (("plan", "fields", 0), "node"), (("plan", "fields", 0), "extractor_argument"),
    (("plan", "fields", 0), "declared_type"), (("plan", "fields", 0), "line"),
    (("plan", "fields", 0), "column"), (("plan", "filter_expression"), "left"),
    (("plan", "filter_expression"), "operator"), (("plan", "filter_expression"), "right"),
    (("plan", "filter_expression"), "line"), (("plan", "filter_expression"), "column"),
    (("plan", "filter_expression", "left"), "name"),
    (("plan", "filter_expression", "right"), "value"),
])
def test_all_serialized_properties_are_required_including_default_positions(path, key, document):
    target = document
    for part in path:
        target = target[part]
    del target[key]
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("path,value", [
    (("plan",), []),
    (("plan", "node"), "__import__"),
    (("plan", "node"), []),
    (("plan", "fields", 0, "node"), "Identifier"),
    (("plan", "filter_expression", "node"), "FieldPlan"),
    (("plan", "filter_expression", "left", "node"), "Comparison"),
    (("plan", "source_url"), False),
    (("plan", "each_selector"), 1),
    (("plan", "fields"), {}),
    (("plan", "fields"), ()),
    (("plan", "fields", 0), "campo"),
    (("plan", "fields", 0, "alias"), 10),
    (("plan", "fields", 0, "extractor_argument"), []),
    (("plan", "fields", 0, "declared_type"), None),
    (("plan", "filter_expression"), False),
    (("plan", "filter_expression", "operator"), 1),
    (("plan", "filter_expression", "left", "name"), []),
    (("plan", "filter_expression", "right", "value"), "1"),
    (("plan", "filter_expression", "right", "value"), True),
    (("plan", "filter_expression", "right", "value"), None),
    (("plan", "export_format"), []),
    (("plan", "export_path"), None),
])
def test_wrong_types_and_nodes_never_reach_the_runtime(path, value, document):
    set_property(document, path, value)
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("node_path", [("plan", "fields", 0), ("plan", "filter_expression")])
@pytest.mark.parametrize("position", [True, -1, 1.5, None, "0"])
def test_positions_require_nonnegative_integers(node_path, position, document):
    set_property(document, (*node_path, "line"), position)
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), 10 ** 400])
def test_numbers_must_be_finite(value, document):
    set_property(document, ("plan", "filter_expression", "right", "value"), value)
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("node_name", ["AndExpression", "OrExpression"])
@pytest.mark.parametrize("operands", [[], [None], {}, None, [None, None]])
def test_logical_operands_have_valid_cardinality_and_filter_nodes(node_name, operands, document):
    document["plan"]["filter_expression"] = {"node": node_name, "operands": operands}
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


def test_operand_node_cannot_appear_in_a_logical_filter_list(document):
    document["plan"]["filter_expression"] = {
        "node": "AndExpression", "operands": [
            deepcopy(document["plan"]["filter_expression"]), {"node": "Identifier", "name": "titulo"},
        ],
    }
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR03"
    assert caught.value.path == "plan.filter_expression.operands[1]"


@pytest.mark.parametrize("path,value,rule,expected_path", [
    (("plan", "source_url"), "ftp://example.com", "S03", "plan.source_url"),
    (("plan", "each_selector"), "div[", "S04", "plan.each_selector"),
    (("plan", "fields", 0, "selector"), "div[", "S04", "plan.fields[0].selector"),
    (("plan", "fields", 0, "alias"), "not-valid", None, "plan.fields[0].alias"),
    (("plan", "fields", 0, "alias"), "FETCH", None, "plan.fields[0].alias"),
    (("plan", "fields", 0, "extractor_type"), "xpath", None, "plan.fields[0].extractor_type"),
    (("plan", "fields", 0, "extractor_argument"), "argument", None, "plan.fields[0].extractor_argument"),
    (("plan", "fields", 0, "declared_type"), "INTEGER", None, "plan.fields[0].declared_type"),
    (("plan", "filter_expression", "left", "name"), "ausente", "S02", "plan.filter_expression.left"),
    (("plan", "filter_expression", "operator"), "in", None, "plan.filter_expression.operator"),
    (("plan", "fields", 0, "declared_type"), "STRING", "S08", "plan.filter_expression"),
    (("plan", "export_format"), "XML", None, "plan.export_format"),
    (("plan", "export_path"), "datos.csv", None, "plan.export_path"),
    (("plan", "export_path"), "../datos.json", None, "plan.export_path"),
    (("plan", "export_path"), "C:\\datos.json", None, "plan.export_path"),
])
def test_semantic_tampering_does_not_bypass_the_language(path, value, rule, expected_path, document):
    set_property(document, path, value)
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR04" and caught.value.phase == "ir"
    assert caught.value.path == expected_path
    if rule:
        assert rule in caught.value.message


def test_alias_duplicates_are_s01_and_empty_extract_is_invalid(document):
    document["plan"]["fields"].append(deepcopy(document["plan"]["fields"][0]))
    with pytest.raises(IRValidationError, match="S01") as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR04" and caught.value.path == "plan.fields[1].alias"
    document["plan"]["fields"] = []
    with pytest.raises(IRValidationError, match="IR04") as caught:
        plan_from_dict(document)
    assert caught.value.path == "plan.fields"


@pytest.mark.parametrize("extractor,argument,rule", [
    ("regex", "[", "S05"), ("regex", None, "S05"),
    ("attr", "", "S06"), ("attr", "   ", "S06"), ("attr", None, "S06"),
])
def test_invalid_extractor_arguments_preserve_original_semantic_rule(extractor, argument, rule, document):
    field = document["plan"]["fields"][0]
    field.update(extractor_type=extractor, extractor_argument=argument)
    with pytest.raises(IRValidationError, match=rule) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR04" and caught.value.path == "plan.fields[0].extractor_argument"


@pytest.mark.parametrize("field_type,operator,literal,value,valid", [
    ("AUTO", ">", "NumberLiteral", 10, True),
    ("AUTO", ">", "StringLiteral", "10", True),
    ("AUTO", ">", "StringLiteral", "diez", False),
    ("STRING", ">", "StringLiteral", "10", False),
    ("STRING", "==", "StringLiteral", "10", True),
    ("STRING", "!=", "NumberLiteral", 10, False),
    ("NUMBER", ">", "StringLiteral", "10", True),
    ("NUMBER", "==", "StringLiteral", "10", False),
    ("AUTO", "==", "StringLiteral", "NaN", True),
    ("AUTO", ">", "StringLiteral", "NaN", False),
])
def test_fir_type_policy_matches_the_hito2_frontend(field_type, operator, literal, value, valid, document):
    document["plan"]["fields"][0]["declared_type"] = field_type
    expression = document["plan"]["filter_expression"]
    expression["operator"] = operator
    expression["right"] = {"node": literal, "value": value}
    if valid:
        assert plan_to_dict(plan_from_dict(document)) == document
    else:
        with pytest.raises(IRValidationError, match="S08"):
            plan_from_dict(document)


@pytest.mark.parametrize("key", ["\ud800", "\udfff", 1, None])
def test_dictionary_api_unknown_keys_have_safe_diagnostics(key, document):
    document["plan"][key] = "unknown"
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR03"
    str(caught.value).encode("utf-8")


@pytest.mark.parametrize("invalid", [None, {}, [], "ExecutionPlan", object()])
def test_runtime_validator_accepts_only_the_existing_dataclasses(invalid):
    with pytest.raises(IRValidationError, match="IR03"):
        validate_plan(invalid)


def test_dataclass_properties_are_checked_before_semantic_helpers(make_plan):
    plan = make_plan(where="WHERE titulo > 1")
    for invalid in (
        replace(plan, fields=list(plan.fields)),
        replace(plan, source_url=False),
        replace(plan, fields=(replace(plan.fields[0], column=True),)),
        replace(plan, filter_expression=Comparison(Identifier("titulo"), ">", NumberLiteral(True))),
        replace(plan, filter_expression=AndExpression((plan.filter_expression,))),
    ):
        with pytest.raises(IRValidationError, match="IR03"):
            validate_plan(invalid)


def nested_plan(plan, count):
    base = Comparison(Identifier("titulo"), ">", NumberLiteral(1.0))
    expression = base
    for _ in range(count):
        expression = AndExpression((base, expression))
    return replace(plan, filter_expression=expression)


def test_exact_plan_depth_boundary_round_trips_without_python_recursion_error(make_plan):
    plan = nested_plan(make_plan(), 125)
    # Plan=1; 125 nodos AND; comparación y sus operandos alcanzan profundidad128.
    assert plan_from_dict(plan_to_dict(plan)) == plan
    with pytest.raises(IRValidationError, match="IR05"):
        plan_to_dict(nested_plan(make_plan(), 126))


def test_dictionary_depth_limit_is_applied_before_recursive_reconstruction(document):
    base = document["plan"]["filter_expression"]
    expression = base
    for _ in range(126):
        expression = {"node": "AndExpression", "operands": [base, expression]}
    document["plan"]["filter_expression"] = expression
    with pytest.raises(IRValidationError, match="IR05"):
        plan_from_dict(document)


def test_node_budget_counts_typed_nodes_and_accepts_the_exact_boundary(make_plan, monkeypatch):
    import src.ir.validator as validator
    plan = make_plan(where="WHERE titulo > 1")
    monkeypatch.setattr(validator, "MAX_PLAN_NODES", 5)
    assert validate_plan(plan) is None  # Plan,Field,Comparison,Identifier,Number.
    monkeypatch.setattr(validator, "MAX_PLAN_NODES", 4)
    with pytest.raises(IRValidationError, match="IR05"):
        validate_plan(plan)


def test_actual_hundred_thousand_node_limit_is_enforced_before_semantic_work(make_plan):
    plan = make_plan()
    with pytest.raises(IRValidationError, match="IR05"):
        validate_plan(replace(plan, fields=(plan.fields[0],) * MAX_PLAN_NODES))


def test_dataclass_cycle_is_rejected_with_a_controlled_limit_error(make_plan):
    base = Comparison(Identifier("titulo"), ">", NumberLiteral(1))
    cyclic = AndExpression((base, base))
    object.__setattr__(cyclic, "operands", (base, cyclic))
    with pytest.raises(IRValidationError, match="IR05"):
        validate_plan(replace(make_plan(), filter_expression=cyclic))


def test_dictionary_cycle_is_rejected_before_the_json_encoder(document):
    expression = {"node": "AndExpression", "operands": []}
    expression["operands"] = [document["plan"]["filter_expression"], expression]
    document["plan"]["filter_expression"] = expression
    with pytest.raises(IRValidationError, match="IR05"):
        validate_document(document)
