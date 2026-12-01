"""FIR v3: fuentes, JOIN, agrupación, agregaciones y compatibilidad estricta."""

from copy import deepcopy
from dataclasses import replace
import json

import pytest

from src.ir.errors import IRValidationError
from src.ir.models import (
    AggregateCall, AggregateFieldPlan, Comparison, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, GroupKeyPlan, Identifier, JoinPlan, NotExpression,
    NumberLiteral, OrderItem, ProjectionItem, QualifiedIdentifier, SourcePlan, StringLiteral,
)
from src.ir.serialization import export_plan, load_plan, plan_from_dict, plan_to_dict, plan_version
from src.ir.validator import MAX_IR_BYTES, validate_document, validate_plan


def traditional():
    return ExecutionPlan("https://example.com/", "article", (
        FieldPlan("categoria", "text", ".cat", None, "STRING", 3, 4),
        FieldPlan("precio", "text", ".precio", None, "NUMBER", 4, 4),
    ), None, "JSON", "datos.json")


def grouped():
    return replace(traditional(),
        group_by=(GroupKeyPlan(Identifier("categoria"), "categoria", 8, 9),),
        aggregates=(
            AggregateFieldPlan("cantidad", AggregateCall("COUNT", None, True, 9, 14), "NUMBER", 9, 4),
            AggregateFieldPlan("total", AggregateCall("SUM", Identifier("precio"), False, 10, 11), "NUMBER", 10, 4),
            AggregateFieldPlan("promedio", AggregateCall("AVG", Identifier("precio"), False, 11, 14), "NUMBER", 11, 4),
            AggregateFieldPlan("menor", AggregateCall("MIN", Identifier("precio"), False), "NUMBER"),
            AggregateFieldPlan("mayor", AggregateCall("MAX", Identifier("precio"), False), "NUMBER"),
            AggregateFieldPlan("presentes", AggregateCall("COUNT", Identifier("precio"), False), "NUMBER"),
        ),
        having_expression=Comparison(Identifier("total"), ">", NumberLiteral(0), 15, 7),
    )


def named():
    productos = SourcePlan("productos", "https://example.com/productos", "article", (
        FieldPlan("codigo", "text", ".codigo", None, "STRING", 4, 4),
        FieldPlan("categoria", "text", ".cat", None, "STRING", 5, 4),
        FieldPlan("precio", "text", ".precio", None, "NUMBER", 6, 4),
    ), 1, 0)
    stock = SourcePlan("stock", "https://example.com/stock", ".item", (
        FieldPlan("codigo", "text", ".codigo", None, "STRING", 12, 4),
        FieldPlan("unidades", "text", ".unidades", None, "NUMBER", 13, 4),
    ), 9, 0)
    return ExecutionPlan(None, None, (),
        Comparison(QualifiedIdentifier("productos", "precio"), ">", NumberLiteral(0), 20, 5),
        "JSON", "relacional/datos.json",
        sources=(productos, stock), base_source="productos",
        joins=(JoinPlan("INNER", "stock", QualifiedIdentifier("productos", "codigo"),
                        QualifiedIdentifier("stock", "codigo"), 17, 0),),
        derived_fields=(DerivedFieldPlan("subtotal", FunctionCall("MUL", (
            QualifiedIdentifier("productos", "precio"), QualifiedIdentifier("stock", "unidades"),
        ), 18, 12), "NUMBER", 18, 4),),
        group_by=(GroupKeyPlan(QualifiedIdentifier("productos", "categoria"), "categoria", 21, 9),),
        aggregates=(
            AggregateFieldPlan("ventas", AggregateCall("SUM", Identifier("subtotal"), False, 22, 13), "NUMBER", 22, 4),
            AggregateFieldPlan("filas", AggregateCall("COUNT", None, True, 23, 12), "NUMBER", 23, 4),
        ),
        having_expression=Comparison(Identifier("ventas"), ">", NumberLiteral(0), 25, 7),
        projection=(ProjectionItem("categoria", "categoria", 26, 7), ProjectionItem("ventas", "monto", 26, 18)),
        order_by=(OrderItem("monto", "DESC", 27, 9),), limit=5,
    )


def changed(document, path, value):
    result = deepcopy(document)
    target = result
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value
    return result


@pytest.mark.parametrize("factory", [grouped, named])
def test_v3_round_trip_preserves_all_nodes_types_positions_and_bytes(factory, tmp_path):
    original = factory()
    document = plan_to_dict(original)
    assert document["ir_version"] == 3 and len(document["plan"]) == 19
    assert "ir_version" not in document["plan"]
    restored = plan_from_dict(document)
    assert restored == original and restored.ir_version == 3
    assert plan_to_dict(restored) == document
    assert type(restored.group_by) is tuple and type(restored.aggregates) is tuple
    if restored.sources:
        assert type(restored.sources) is tuple and type(restored.sources[0].fields) is tuple
        assert restored.sources[0].line == 1
        assert restored.joins[0].operator == "==" and restored.joins[0].line == 17
        assert isinstance(restored.derived_fields[0].expression.arguments[0], QualifiedIdentifier)
        assert restored.group_by[0].source_reference == QualifiedIdentifier("productos", "categoria")
    first = export_plan(original, "planes/v3.fir.json", tmp_path)
    second = export_plan(restored, "planes/copia.fir.json", tmp_path)
    assert first.read_bytes() == second.read_bytes()
    assert load_plan(first) == original


@pytest.mark.parametrize("metadata", [None, 1, 2])
def test_v1_v2_schemas_and_versions_are_preserved_exactly(metadata):
    plan = replace(traditional(), ir_version=metadata)
    document = plan_to_dict(plan)
    expected = 1 if metadata is None else metadata
    assert document["ir_version"] == expected
    assert len(document["plan"]) == (7 if expected == 1 else 13)
    assert not {"sources", "base_source", "joins", "group_by", "aggregates", "having_expression"} & set(document["plan"])
    assert plan_to_dict(plan_from_dict(document)) == document


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize("alias", ["SOURCE", "JOIN", "GROUP", "SUM", "HAVING"])
def test_new_reserved_names_do_not_invalidate_historical_versions(version, alias):
    plan = replace(traditional(), fields=(FieldPlan(alias, "text", "h1"),), ir_version=version)
    document = plan_to_dict(plan)
    assert plan_to_dict(plan_from_dict(document)) == document
    with pytest.raises(IRValidationError, match="IR04"):
        plan_to_dict(replace(plan, ir_version=3))


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize("factory", [named, grouped])
def test_old_version_metadata_never_discards_new_operations(version, factory):
    with pytest.raises(IRValidationError) as caught:
        plan_to_dict(replace(factory(), ir_version=version))
    assert caught.value.code == "IR03" and caught.value.path == "plan.ir_version"


def test_qualified_references_are_detected_even_nested_in_old_function_nodes():
    plan = replace(traditional(), derived_fields=(
        DerivedFieldPlan("copia", FunctionCall("TO_STRING", (QualifiedIdentifier("fuente", "precio"),)), "STRING"),
    ))
    assert plan_version(plan) == 3
    with pytest.raises(IRValidationError, match="S12"):
        plan_to_dict(plan)
    with pytest.raises(IRValidationError, match="IR03"):
        plan_to_dict(replace(plan, ir_version=2))


@pytest.mark.parametrize("path,value", [
    (("plan", "joins", 0, "left_key"), {"node": "Identifier", "name": "productos.codigo"}),
    (("plan", "group_by", 0, "source_reference"), {"node": "Identifier", "name": "productos.categoria"}),
    (("plan", "filter_expression", "left"), {"node": "Identifier", "name": "productos.precio"}),
    (("plan", "joins", 0, "left_key", "source"), "productos.extra"),
    (("plan", "joins", 0, "left_key", "name"), "otro.codigo"),
    (("plan", "joins", 0, "left_key", "source"), "SOURCE"),
    (("plan", "joins", 0, "left_key", "name"), "SUM"),
])
def test_v3_reference_nodes_require_simple_parts_and_explicit_qualification(path, value):
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(changed(plan_to_dict(named()), path, value))
    assert caught.value.code == "IR04"
    assert caught.value.path.startswith("plan")


def test_explicit_v3_without_new_features_preserves_its_schema_and_version():
    document = plan_to_dict(replace(traditional(), ir_version=3))
    assert document["ir_version"] == 3 and len(document["plan"]) == 19
    assert plan_to_dict(plan_from_dict(document)) == document


@pytest.mark.parametrize("property", ["sources", "base_source", "joins", "group_by", "aggregates", "having_expression"])
def test_all_v3_plan_properties_are_required_and_forbidden_in_older_schemas(property):
    document = plan_to_dict(named())
    missing = deepcopy(document)
    del missing["plan"][property]
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(missing)
    for version in (1, 2):
        old = plan_to_dict(replace(traditional(), ir_version=version))
        old["plan"][property] = document["plan"][property]
        with pytest.raises(IRValidationError, match="IR03"):
            plan_from_dict(old)


@pytest.mark.parametrize("version", [0, 5, 99, True, 3.0, "3", None])
def test_unsupported_or_wrongly_typed_versions_remain_ir02(version):
    document = plan_to_dict(named())
    document["ir_version"] = version
    with pytest.raises(IRValidationError, match="IR02"):
        plan_from_dict(document)


@pytest.mark.parametrize("path,value", [
    (("plan", "sources", 0, "node"), "RemoteCode"),
    (("plan", "sources", 0, "html_file"), "secreto.html"),
    (("plan", "sources", 0, "line"), True),
    (("plan", "sources", 0, "fields", 0, "column"), -1),
    (("plan", "joins", 0, "left_key"), {"node": "NumberLiteral", "value": 1}),
    (("plan", "joins", 0, "right_key"), {"node": "StringLiteral", "value": "codigo"}),
    (("plan", "joins", 0, "right_key", "source"), False),
    (("plan", "group_by", 0, "source_reference"), {"node": "NumberLiteral", "value": 1}),
    (("plan", "group_by", 0, "column"), 0.0),
    (("plan", "aggregates", 0, "call", "count_all"), 1),
    (("plan", "aggregates", 0, "call", "argument"), {"node": "NumberLiteral", "value": 1}),
    (("plan", "aggregates", 0, "call", "argument"), {"node": "FunctionCall", "name": "TO_NUMBER", "arguments": [], "line": 0, "column": 0}),
    (("plan", "aggregates", 0, "call", "unknown"), True),
    (("plan", "having_expression", "right", "value"), float("inf")),
])
def test_new_node_structure_and_positions_are_strict(path, value):
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(changed(plan_to_dict(named()), path, value))
    assert caught.value.code == "IR03"


@pytest.mark.parametrize("path,key", [
    (("plan", "sources", 0), "fields"),
    (("plan", "sources", 0), "each_selector"),
    (("plan", "joins", 0), "operator"),
    (("plan", "joins", 0, "left_key"), "source"),
    (("plan", "group_by", 0), "output_name"),
    (("plan", "aggregates", 0), "inferred_type"),
    (("plan", "aggregates", 0, "call"), "count_all"),
])
def test_new_node_default_properties_are_still_mandatory(path, key):
    document = plan_to_dict(named())
    target = document
    for part in path:
        target = target[part]
    del target[key]
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("path,value,rule", [
    (("plan", "sources", 1, "name"), "productos", "S11"),
    (("plan", "base_source"), "ausente", "S12"),
    (("plan", "source_url"), "https://example.com/contradiccion", "S12"),
    (("plan", "each_selector"), "article", "S12"),
    (("plan", "sources", 0, "source_url"), "ftp://example.com/", "S03"),
    (("plan", "sources", 0, "each_selector"), "div[", "S04"),
    (("plan", "sources", 0, "fields", 0, "selector"), "div[", "S04"),
    (("plan", "joins", 0, "operator"), "!=", "S14"),
    (("plan", "joins", 0, "join_type"), "CROSS", "S14"),
    (("plan", "joins", 0, "source_name"), "no_declarada", "S12"),
    (("plan", "joins", 0, "left_key"), {"node": "Identifier", "name": "codigo"}, "S14"),
    (("plan", "joins", 0, "right_key", "source"), "productos", "S14"),
    (("plan", "joins", 0, "right_key", "name"), "unidades", "S14"),
    (("plan", "joins", 0, "left_key", "source"), "futura", "S12"),
    (("plan", "joins", 0, "left_key", "name"), "no_existe", "S02"),
    (("plan", "group_by", 0, "source_reference"), {"node": "Identifier", "name": "codigo"}, "S13"),
    (("plan", "group_by", 0, "source_reference", "name"), "no_existe", "S15"),
    (("plan", "aggregates", 0, "inferred_type"), "STRING", "S16"),
    (("plan", "aggregates", 0, "call", "function_name"), "MEDIAN", "S16"),
    (("plan", "aggregates", 0, "call", "argument"), {"node": "QualifiedIdentifier", "source": "productos", "name": "categoria"}, "S16"),
    (("plan", "aggregates", 1, "call", "function_name"), "SUM", "S16"),
    (("plan", "aggregates", 1, "call", "argument"), {"node": "Identifier", "name": "subtotal"}, "S16"),
    (("plan", "having_expression", "left", "name"), "subtotal", "S17"),
    (("plan", "projection", 0, "source_name"), "productos.precio", "S17"),
    (("plan", "order_by", 0, "field_name"), "ventas", "S10"),
])
def test_semantic_manipulation_preserves_the_language_rule(path, value, rule):
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(changed(plan_to_dict(named()), path, value))
    assert caught.value.code == "IR04" and rule in caught.value.message
    assert caught.value.path.startswith("plan")


def test_aliases_are_local_to_their_source_and_duplicates_are_s01():
    plan = named()
    # codigo en productos y stock es correcto.
    assert plan_from_dict(plan_to_dict(plan)) == plan
    bad_source = replace(plan.sources[0], fields=plan.sources[0].fields + (plan.sources[0].fields[0],))
    with pytest.raises(IRValidationError) as caught:
        plan_to_dict(replace(plan, sources=(bad_source, plan.sources[1])))
    assert caught.value.code == "IR04" and "S01" in caught.value.message
    assert caught.value.path == "plan.sources[0].fields[3].alias"


def test_source_extractor_rules_are_checked_independently():
    plan = named()
    for extractor, argument, rule in (("regex", "[", "S05"), ("attr", " ", "S06")):
        field = replace(plan.sources[1].fields[0], extractor_type=extractor, extractor_argument=argument)
        source = replace(plan.sources[1], fields=(field, *plan.sources[1].fields[1:]))
        with pytest.raises(IRValidationError) as caught:
            plan_to_dict(replace(plan, sources=(plan.sources[0], source)))
        assert caught.value.code == "IR04" and rule in caught.value.message
        assert caught.value.path == "plan.sources[1].fields[0].extractor_argument"


def test_unused_sources_repeated_joins_and_source_limit_are_s12():
    plan = named()
    for invalid in (
        replace(plan, joins=()),
        replace(plan, joins=plan.joins + plan.joins),
        replace(plan, sources=tuple(replace(plan.sources[0], name=f"fuente{i}") for i in range(17)), base_source="fuente0"),
        replace(plan, sources=()),
    ):
        with pytest.raises(IRValidationError) as caught:
            plan_to_dict(invalid)
        assert caught.value.code == "IR04" and "S12" in caught.value.message


def test_group_repetition_and_having_without_grouping_are_rejected():
    plan = grouped()
    with pytest.raises(IRValidationError, match="S15"):
        plan_to_dict(replace(plan, group_by=plan.group_by + plan.group_by))
    with pytest.raises(IRValidationError, match="S17"):
        plan_to_dict(replace(traditional(), having_expression=Comparison(Identifier("precio"), ">", NumberLiteral(0))))


def test_aggregate_cannot_reference_a_previous_aggregate_or_falsify_count():
    plan = grouped()
    first, second, *rest = plan.aggregates
    for invalid in (
        replace(plan, aggregates=(first, replace(second, call=replace(second.call, argument=Identifier("cantidad"))), *rest)),
        replace(plan, aggregates=(replace(first, inferred_type="AUTO"), *plan.aggregates[1:])),
        replace(plan, aggregates=(replace(first, call=replace(first.call, count_all=False)), *plan.aggregates[1:])),
    ):
        with pytest.raises(IRValidationError) as caught:
            plan_to_dict(invalid)
        assert caught.value.code == "IR04" and "S16" in caught.value.message


def test_left_join_and_global_aggregation_select_version_three():
    plan = named()
    left = replace(plan, joins=(replace(plan.joins[0], join_type="LEFT"),))
    assert plan_from_dict(plan_to_dict(left)) == left
    global_plan = replace(traditional(), aggregates=(
        AggregateFieldPlan("cantidad", AggregateCall("COUNT", None, True), "NUMBER"),
    ))
    assert plan_to_dict(global_plan)["ir_version"] == 3
    assert plan_from_dict(plan_to_dict(global_plan)) == global_plan


def test_duplicate_keys_in_a_v3_root_get_the_precise_structural_path(tmp_path):
    text = json.dumps(plan_to_dict(named())).replace('"base_source": "productos"',
                                                    '"base_source": "productos", "base_source": "stock"')
    path = tmp_path / "duplicado.fir.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(IRValidationError) as caught:
        load_plan(path)
    assert caught.value.code == "IR03" and caught.value.path == "plan.base_source"


def test_new_typed_nodes_count_toward_the_shared_node_budget(monkeypatch):
    import src.ir.validator as validator
    plan = replace(traditional(), fields=(traditional().fields[0],), aggregates=(
        AggregateFieldPlan("cantidad", AggregateCall("COUNT", None, True), "NUMBER"),
    ))
    monkeypatch.setattr(validator, "MAX_PLAN_NODES", 4)
    assert validate_plan(plan) is None  # ExecutionPlan, FieldPlan, AggregateFieldPlan, AggregateCall.
    monkeypatch.setattr(validator, "MAX_PLAN_NODES", 3)
    with pytest.raises(IRValidationError, match="IR05"):
        validate_plan(plan)


def test_having_keeps_the_same_128_node_depth_limit():
    def nested(count):
        expression = Comparison(Identifier("cantidad"), ">", NumberLiteral(0))
        for _ in range(count):
            expression = NotExpression(expression)
        return replace(traditional(), aggregates=(
            AggregateFieldPlan("cantidad", AggregateCall("COUNT", None, True), "NUMBER"),
        ), having_expression=expression)
    plan = nested(125)
    assert plan_from_dict(plan_to_dict(plan)) == plan
    with pytest.raises(IRValidationError, match="IR05"):
        plan_to_dict(nested(126))


def test_source_content_is_subject_to_the_five_mib_file_limit(tmp_path):
    plan = named()
    source = replace(plan.sources[0], source_url="https://example.com/" + "x" * MAX_IR_BYTES)
    with pytest.raises(IRValidationError, match="IR05"):
        export_plan(replace(plan, sources=(source, plan.sources[1])), "nuevo/grande.fir.json", tmp_path)
    assert list(tmp_path.iterdir()) == []
