"""Fuentes, hash join, agrupación y agregaciones con datos locales controlados."""

from dataclasses import replace
from html import escape
import csv
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.ir.models import (
    AggregateCall, AggregateFieldPlan, Comparison, DerivedFieldPlan, ExecutionPlan,
    ContainsExpression, FieldPlan, FunctionCall, GroupKeyPlan, Identifier, InExpression,
    IsNullExpression, JoinPlan, NotExpression, NumberLiteral, OrderItem, ProjectionItem,
    QualifiedIdentifier, SourcePlan, StringLiteral,
)
from src.runtime.aggregation_engine import aggregate_value, group_records
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.execution_engine import execute_plan
from src.runtime.expression_engine import evaluate_expression
from src.runtime.filter_engine import evaluate_filter
from src.runtime.join_engine import hash_join
from src.scope_resolution import MAX_INTERMEDIATE_ROWS


def ref(source, field):
    return QualifiedIdentifier(source, field)


def aggregate(alias, function, argument=None, *, count_all=False, inferred_type="NUMBER"):
    return AggregateFieldPlan(alias, AggregateCall(function, argument, count_all), inferred_type)


def document(rows):
    return "".join(
        "<article>" + "".join(f'<span class="{key}">{escape(str(value))}</span>'
                                for key, value in row.items() if value is not None) + "</article>"
        for row in rows
    )


PRODUCTS = [
    {"codigo": "P01", "nombre": "Libro", "categoria": "A", "precio": 10},
    {"codigo": "P02", "nombre": "Revista", "categoria": "A", "precio": 20},
    {"codigo": "P03", "nombre": "Agenda", "categoria": "B", "precio": 30},
    {"codigo": "P04", "nombre": "Cuaderno", "categoria": "B", "precio": 40},
]
INVENTORY = [
    {"codigo": "P01", "stock": 2, "proveedor": "PR01"},
    {"codigo": "P01", "stock": 3, "proveedor": "PR02"},
    {"codigo": "P02", "stock": 0, "proveedor": "PR01"},
    {"codigo": "P04", "stock": 5, "proveedor": "PR03"},
    {"codigo": "P99", "stock": 7, "proveedor": "PR99"},
]


def named_plan(join_type="LEFT", reversed_keys=False, **changes):
    products = SourcePlan("productos", "https://example.com/productos", "article", (
        FieldPlan("codigo", "text", ".codigo", declared_type="STRING"),
        FieldPlan("nombre", "text", ".nombre", declared_type="STRING"),
        FieldPlan("categoria", "text", ".categoria", declared_type="STRING"),
        FieldPlan("precio", "text", ".precio", declared_type="NUMBER"),
    ))
    inventory = SourcePlan("inventario", "https://example.com/inventario", "article", (
        FieldPlan("codigo", "text", ".codigo", declared_type="STRING"),
        FieldPlan("stock", "text", ".stock", declared_type="NUMBER"),
        FieldPlan("proveedor", "text", ".proveedor", declared_type="STRING"),
    ))
    keys = (ref("productos", "codigo"), ref("inventario", "codigo"))
    if reversed_keys:
        keys = tuple(reversed(keys))
    plan = ExecutionPlan(None, None, (), None, "JSON", "datos.json", sources=(products, inventory),
                         base_source="productos", joins=(JoinPlan(join_type, "inventario", *keys),))
    return replace(plan, **changes)


def local_documents():
    return {"productos": document(PRODUCTS), "inventario": document(INVENTORY)}


@pytest.mark.parametrize("join_type,expected,matched,unmatched", [("INNER", 4, 3, 1), ("LEFT", 5, 3, 1)])
@pytest.mark.parametrize("reversed_keys", [False, True])
def test_join_order_counts_and_both_condition_orientations(tmp_path, join_type, expected, matched, unmatched, reversed_keys):
    client = Mock()
    result = execute_plan(named_plan(join_type, reversed_keys), tmp_path, http_client=client, source_html=local_documents())
    assert len(result.records) == expected
    assert [record["productos.codigo"] for record in result.records][:3] == ["P01", "P01", "P02"]
    assert [record["inventario.stock"] for record in result.records][:3] == [2.0, 3.0, 0.0]
    assert list(result.records[0]) == ["productos.codigo", "productos.nombre", "productos.categoria", "productos.precio",
                                       "inventario.codigo", "inventario.stock", "inventario.proveedor"]
    assert result.source_counts == {"productos": 4, "inventario": 5}
    assert result.total_extracted_count == 9 and result.base_count == 4
    assert result.joined_count == result.found_count == expected
    assert result.filtered_count == expected and result.where_discarded_count == result.discarded_count == 0
    stats, = result.join_counts
    assert (stats.source_name, stats.join_type, stats.left_count, stats.right_count,
            stats.matched_left_count, stats.unmatched_left_count, stats.result_count) == (
                "inventario", join_type, 4, 5, matched, unmatched, expected)
    client.fetch.assert_not_called()


def test_left_join_pads_all_right_columns_with_none_even_when_right_is_empty(tmp_path):
    docs = local_documents()
    docs["inventario"] = ""
    result = execute_plan(named_plan(), tmp_path, source_html=docs)
    assert result.exported_count == 4
    assert all(record["inventario.codigo"] is None and record["inventario.stock"] is None
               and record["inventario.proveedor"] is None for record in result.records)


@pytest.mark.parametrize("export_format", ["JSON", "CSV"])
def test_inner_join_without_matches_exports_empty_output_with_explicit_schema(tmp_path, export_format):
    docs = local_documents()
    docs["inventario"] = document([{"codigo": "NO", "stock": 1}])
    plan = named_plan("INNER", export_format=export_format, export_path="datos." + export_format.lower(),
                      projection=(ProjectionItem("productos.nombre", "nombre"), ProjectionItem("inventario.stock", "stock")))
    result = execute_plan(plan, tmp_path, source_html=docs)
    assert result.records == [] and result.joined_count == 0
    expected = "[]" if export_format == "JSON" else "nombre,stock"
    assert result.output_path.read_text(encoding="utf-8").strip() == expected


def test_hash_join_preserves_all_duplicate_combinations_and_does_not_match_none():
    join = JoinPlan("LEFT", "b", ref("a", "k"), ref("b", "k"))
    left = [{"a.k": "x", "a.n": 1}, {"a.k": "x", "a.n": 2}, {"a.k": None, "a.n": 3}]
    right = [{"b.k": "x", "b.n": 4}, {"b.k": "x", "b.n": 5}, {"b.k": None, "b.n": 6}]
    result, stats = hash_join(left, right, join, ("b.k", "b.n"))
    assert [(row["a.n"], row["b.n"]) for row in result] == [(1, 4), (1, 5), (2, 4), (2, 5), (3, None)]
    assert stats.matched_left_count == 2 and stats.unmatched_left_count == 1 and stats.result_count == 5


def test_hash_join_equality_is_typed_without_auto_numeric_string_coercion():
    join = JoinPlan("INNER", "b", ref("a", "k"), ref("b", "k"))
    left = [{"a.k": "10"}, {"a.k": 10}, {"a.k": ""}, {"a.k": None}]
    right = [{"b.k": 10.0}, {"b.k": "10"}, {"b.k": ""}, {"b.k": None}]
    result, _ = hash_join(left, right, join, ("b.k",))
    assert result == [{"a.k": "10", "b.k": "10"}, {"a.k": 10, "b.k": 10.0}, {"a.k": "", "b.k": ""}]


def test_hash_join_checks_budget_before_expanding_a_duplicate_bucket():
    join = JoinPlan("INNER", "b", ref("a", "k"), ref("b", "k"))
    left = [{"a.k": "x"}] * 2
    right = [{"b.k": "x"}] * 3
    result, _ = hash_join(left, right, join, ("b.k",), max_rows=6)
    assert len(result) == 6 and MAX_INTERMEDIATE_ROWS == 100000
    with pytest.raises(FetchucciniRuntimeError, match="límite de 5") as captured:
        hash_join(left, right, join, ("b.k",), max_rows=5)
    assert captured.value.code == "R07"


def test_join_budget_failure_preserves_previous_output(tmp_path, monkeypatch):
    from src.runtime import execution_engine
    real_join = execution_engine.hash_join
    monkeypatch.setattr(execution_engine, "hash_join", lambda *args: real_join(*args, max_rows=5))
    docs = local_documents()
    docs["productos"] = document([PRODUCTS[0], PRODUCTS[0]])
    docs["inventario"] = document([INVENTORY[0]] * 3)
    prior = tmp_path / "datos.json"
    prior.write_text("anterior", encoding="utf-8")
    with pytest.raises(FetchucciniRuntimeError, match="límite"):
        execute_plan(named_plan(), tmp_path, source_html=docs)
    assert prior.read_text(encoding="utf-8") == "anterior"


@pytest.mark.parametrize("source_html", [{}, {"productos": ""}, {"productos": "", "inventario": "", "extra": ""},
                                        {"productos": Path("a.html"), "inventario": ""}, []])
def test_bad_local_source_configuration_precedes_http_or_output(tmp_path, source_html):
    client = Mock()
    with pytest.raises(FetchucciniRuntimeError) as captured:
        execute_plan(named_plan(), tmp_path, http_client=client, source_html=source_html)
    assert captured.value.code == "R07" and not list(tmp_path.iterdir())
    client.fetch.assert_not_called()


def test_named_sources_cannot_mix_single_html_and_source_html(tmp_path):
    client = Mock()
    with pytest.raises(FetchucciniRuntimeError, match="único HTML"):
        execute_plan(named_plan(), tmp_path, client, html="<p>local</p>", source_html=local_documents())
    client.fetch.assert_not_called()


@pytest.mark.parametrize("changes", [{"source_url": "https://example.com"}, {"each_selector": "article"},
                                      {"fields": (FieldPlan("v", "text", "h1"),)}])
def test_named_sources_reject_contradictory_legacy_source_properties_before_http(tmp_path, changes):
    client = Mock()
    with pytest.raises(FetchucciniRuntimeError, match="simultánea"):
        execute_plan(named_plan(**changes), tmp_path, http_client=client)
    client.fetch.assert_not_called()
    assert not list(tmp_path.iterdir())


def test_traditional_manual_plan_requires_a_url_before_http(tmp_path):
    client = Mock()
    plan = ExecutionPlan(None, None, (FieldPlan("v", "text", "h1"),), None, "JSON", "datos.json")
    with pytest.raises(FetchucciniRuntimeError, match="URL de origen"):
        execute_plan(plan, tmp_path, http_client=client)
    client.fetch.assert_not_called()


def test_named_source_budget_is_checked_before_extracting_its_fields(tmp_path, monkeypatch):
    from src.runtime import source_engine
    monkeypatch.setattr(source_engine, "MAX_INTERMEDIATE_ROWS", 2)
    documents = local_documents()
    documents["productos"] = document([{**row, "precio": "bad"} for row in PRODUCTS])
    with pytest.raises(FetchucciniRuntimeError, match="registros intermedios") as captured:
        execute_plan(named_plan(), tmp_path, source_html=documents)
    assert captured.value.code == "R07" and captured.value.source == "productos"
    assert not list(tmp_path.iterdir())


def test_sources_fetch_independently_even_when_their_urls_are_equal(tmp_path):
    plan = named_plan()
    plan = replace(plan, sources=(plan.sources[0], replace(plan.sources[1], source_url=plan.sources[0].source_url)))
    client = Mock()
    client.fetch.side_effect = [document(PRODUCTS), document(INVENTORY)]
    result = execute_plan(plan, tmp_path, http_client=client)
    assert result.exported_count == 5
    assert client.fetch.call_count == 2
    assert client.fetch.call_args_list[0] == client.fetch.call_args_list[1]


def test_chained_left_join_can_use_keys_from_a_previously_joined_source(tmp_path):
    plan = named_plan()
    provider = SourcePlan("proveedores", "https://example.com/proveedores", "article", (
        FieldPlan("codigo", "text", ".codigo", declared_type="STRING"),
        FieldPlan("nombre", "text", ".nombre", declared_type="STRING"),
    ))
    plan = replace(plan, sources=(*plan.sources, provider),
                   joins=(*plan.joins, JoinPlan("LEFT", "proveedores", ref("inventario", "proveedor"), ref("proveedores", "codigo"))))
    docs = {**local_documents(), "proveedores": document([{"codigo": "PR01", "nombre": "Uno"}])}
    result = execute_plan(plan, tmp_path, source_html=docs)
    assert [row["proveedores.nombre"] for row in result.records] == ["Uno", None, "Uno", None, None]
    assert len(result.join_counts) == 2 and result.join_counts[1].left_count == 5


def test_unqualified_unique_reference_resolves_but_duplicate_name_is_ambiguous():
    record = {"a.codigo": "x", "b.codigo": "x", "a.nombre": "Libro"}
    assert evaluate_expression(Identifier("nombre"), record) == "Libro"
    assert evaluate_expression(ref("b", "codigo"), record) == "x"
    with pytest.raises(FetchucciniRuntimeError, match="ambiguo"):
        evaluate_expression(Identifier("codigo"), record)
    with pytest.raises(FetchucciniRuntimeError, match="ambiguo"):
        evaluate_filter(Comparison(Identifier("codigo"), "==", Identifier("codigo")), record)


@pytest.mark.parametrize("format", ["JSON", "CSV"])
def test_join_derive_group_aggregate_having_projection_sort_full_pipeline(tmp_path, format):
    plan = named_plan(
        derived_fields=(
            DerivedFieldPlan("stock_final", FunctionCall("COALESCE", (ref("inventario", "stock"), NumberLiteral(0))), "NUMBER"),
            DerivedFieldPlan("valor", FunctionCall("MUL", (ref("productos", "precio"), Identifier("stock_final"))), "NUMBER"),
        ),
        filter_expression=Comparison(ref("productos", "precio"), ">=", NumberLiteral(10)),
        group_by=(GroupKeyPlan(ref("productos", "categoria"), "categoria"),),
        aggregates=(aggregate("registros", "COUNT", count_all=True), aggregate("unidades", "SUM", Identifier("stock_final")),
                    aggregate("valor_total", "SUM", Identifier("valor"))),
        having_expression=Comparison(Identifier("registros"), ">=", NumberLiteral(2)),
        projection=tuple(ProjectionItem(name, name) for name in ["categoria", "registros", "unidades", "valor_total"]),
        order_by=(OrderItem("valor_total", "DESC"),), export_format=format, export_path="resumen." + format.lower(),
    )
    result = execute_plan(plan, tmp_path, source_html=local_documents())
    assert result.records == [
        {"categoria": "B", "registros": 2, "unidades": 5.0, "valor_total": 200.0},
        {"categoria": "A", "registros": 3, "unidades": 5.0, "valor_total": 50.0},
    ]
    assert type(result.records[0]["registros"]) is int
    assert (result.joined_count, result.filtered_count, result.where_discarded_count,
            result.grouped_count, result.having_count, result.having_discarded_count, result.projected_count) == (5, 5, 0, 2, 2, 0, 2)
    if format == "JSON":
        assert json.loads(result.output_path.read_text(encoding="utf-8")) == result.records
    else:
        with result.output_path.open(encoding="utf-8", newline="") as stream:
            assert list(csv.reader(stream)) == [["categoria", "registros", "unidades", "valor_total"],
                                              ["B", "2", "5.0", "200.0"], ["A", "3", "5.0", "50.0"]]


def test_where_and_having_have_separate_counts_and_scopes(tmp_path):
    plan = named_plan(
        filter_expression=Comparison(ref("productos", "precio"), ">", NumberLiteral(10)),
        group_by=(GroupKeyPlan(ref("productos", "categoria"), "categoria"),),
        aggregates=(aggregate("n", "COUNT", count_all=True),),
        having_expression=Comparison(Identifier("n"), ">", NumberLiteral(1)),
    )
    result = execute_plan(plan, tmp_path, source_html=local_documents())
    assert result.records == [{"categoria": "B", "n": 2}]
    assert (result.found_count, result.filtered_count, result.discarded_count) == (5, 3, 2)
    assert result.where_discarded_count == 2 and result.grouped_count == 2
    assert result.having_count == 1 and result.having_discarded_count == 1


@pytest.mark.parametrize("predicate,expected", [
    (InExpression(Identifier("categoria"), (StringLiteral("A"),)), ["A"]),
    (NotExpression(InExpression(Identifier("categoria"), (StringLiteral("A"),))), ["B"]),
    (ContainsExpression(Identifier("categoria"), StringLiteral("A")), ["A"]),
    (IsNullExpression(Identifier("promedio")), ["A", "B"]),
    (IsNullExpression(Identifier("promedio"), True), []),
])
def test_having_reuses_advanced_predicates_on_the_grouped_scope(tmp_path, predicate, expected):
    documents = local_documents()
    documents["inventario"] = ""
    plan = named_plan(group_by=(GroupKeyPlan(ref("productos", "categoria"), "categoria"),),
                      aggregates=(aggregate("promedio", "AVG", ref("inventario", "stock")),),
                      having_expression=predicate)
    result = execute_plan(plan, tmp_path, source_html=documents)
    assert [row["categoria"] for row in result.records] == expected
    assert result.having_count == len(expected)


def test_group_keys_are_typed_stable_and_can_include_none():
    plan = named_plan(group_by=(GroupKeyPlan(Identifier("v"), "clave"),),
                      aggregates=(aggregate("n", "COUNT", count_all=True),))
    records = [{"v": value} for value in [10, "10", None, 10.0, "A", None, "a"]]
    result = group_records(plan, records, {"v": "AUTO"})
    assert result == [{"clave": 10, "n": 2}, {"clave": "10", "n": 1}, {"clave": None, "n": 2},
                      {"clave": "A", "n": 1}, {"clave": "a", "n": 1}]


def test_group_by_without_aggregates_returns_only_group_keys_in_first_seen_order(tmp_path):
    plan = named_plan(group_by=(GroupKeyPlan(ref("productos", "categoria"), "grupo"),))
    assert execute_plan(plan, tmp_path, source_html=local_documents()).records == [{"grupo": "A"}, {"grupo": "B"}]


def test_multiple_group_keys_compare_the_complete_tuple():
    plan = named_plan(group_by=(GroupKeyPlan(Identifier("a"), "a"), GroupKeyPlan(Identifier("b"), "b")))
    rows = [{"a": "ab", "b": "c"}, {"a": "a", "b": "bc"}, {"a": "ab", "b": "c"}]
    assert group_records(plan, rows, {"a": "STRING", "b": "STRING"}) == rows[:2]


@pytest.mark.parametrize("function,values,data_type,expected", [
    ("COUNT", [None, 0, ""], "AUTO", 2),
    ("SUM", [None, -2.5, 0, 3.5], "NUMBER", 1.0),
    ("AVG", [None, 10, 20], "NUMBER", 15.0),
    ("SUM", [" 10 ", "-2.5", None], "AUTO", 7.5),
    ("AVG", ["10", "20", None], "AUTO", 15.0),
    ("MIN", [None, -2, 3], "NUMBER", -2), ("MAX", [-2, 3, None], "NUMBER", 3),
    ("MIN", ["á", "A", "a", None], "STRING", "A"),
    ("MAX", ["á", "A", "a", None], "STRING", "á"),
    ("MIN", ["2", "10"], "AUTO", "10"), ("MAX", ["2", "10"], "AUTO", "2"),
    ("AVG", [1e308, 1e308], "NUMBER", 1e308),
    ("AVG", [5e-324, 5e-324], "NUMBER", 5e-324),
])
def test_aggregate_functions_types_and_missing_values(function, values, data_type, expected):
    call = AggregateCall(function, Identifier("v"), False)
    result = aggregate_value(call, [{"v": value} for value in values], {"v": data_type})
    assert result == expected
    if function == "COUNT":
        assert type(result) is int


@pytest.mark.parametrize("values", [[], [None, None]])
@pytest.mark.parametrize("function", ["COUNT", "SUM", "AVG", "MIN", "MAX"])
def test_empty_and_all_absent_aggregate_values(function, values):
    result = aggregate_value(AggregateCall(function, Identifier("v"), False), [{"v": value} for value in values], {"v": "AUTO"})
    assert result == (0 if function == "COUNT" else None)


@pytest.mark.parametrize("function,values,data_type", [
    ("SUM", ["bad"], "AUTO"), ("AVG", ["bad"], "AUTO"),
    ("SUM", [1e308, 1e308], "NUMBER"),
    ("SUM", ["1"], "STRING"), ("AVG", ["1"], "STRING"),
    ("MIN", ["10", 10], "AUTO"), ("MAX", [10, "10"], "AUTO"),
    ("SUM", [float("inf")], "AUTO"), ("MIN", [float("nan")], "AUTO"),
])
def test_aggregate_errors_are_controlled_with_function_group_and_source_position(function, values, data_type):
    call = AggregateCall(function, Identifier("v"), False, line=10, column=8)
    with pytest.raises(FetchucciniRuntimeError) as captured:
        aggregate_value(call, [{"v": value} for value in values], {"v": data_type}, alias="resultado", group_index=2)
    error = captured.value
    assert (error.code, error.function, error.group_index, error.line, error.column) == ("R08", function, 2, 10, 8)


def test_global_empty_aggregation_returns_one_row_but_empty_group_by_returns_none(tmp_path):
    empty = local_documents()
    empty["productos"] = ""
    aggregates = (aggregate("n", "COUNT", count_all=True), aggregate("presentes", "COUNT", ref("productos", "precio")),
                  aggregate("suma", "SUM", ref("productos", "precio")), aggregate("promedio", "AVG", ref("productos", "precio")),
                  aggregate("minimo", "MIN", ref("productos", "precio")), aggregate("maximo", "MAX", ref("productos", "precio")))
    plan = named_plan(aggregates=aggregates)
    result = execute_plan(plan, tmp_path, source_html=empty)
    assert result.records == [{"n": 0, "presentes": 0, "suma": None, "promedio": None, "minimo": None, "maximo": None}]
    assert result.filtered_count == 0 and result.grouped_count == result.having_count == 1
    grouped = replace(plan, group_by=(GroupKeyPlan(ref("productos", "categoria"), "categoria"),))
    assert execute_plan(grouped, tmp_path, source_html=empty).records == []


def test_traditional_fetch_uses_the_same_global_aggregation_pipeline(tmp_path):
    plan = ExecutionPlan("https://books.toscrape.com/", "article",
                         (FieldPlan("v", "text", ".v", declared_type="NUMBER"),), None, "JSON", "global.json",
                         aggregates=(aggregate("todos", "COUNT", count_all=True), aggregate("presentes", "COUNT", Identifier("v")),
                                     aggregate("suma", "SUM", Identifier("v")), aggregate("promedio", "AVG", Identifier("v")),
                                     aggregate("minimo", "MIN", Identifier("v")), aggregate("maximo", "MAX", Identifier("v"))))
    result = execute_plan(plan, tmp_path, html=document([{"v": 1}, {"v": 3}, {"v": None}]))
    assert result.records == [{"todos": 3, "presentes": 2, "suma": 4.0, "promedio": 2.0, "minimo": 1.0, "maximo": 3.0}]
    assert result.source_counts == {"FETCH": 3} and result.join_counts == ()
    assert result.base_count == result.joined_count == result.found_count == 3


def test_aggregate_failure_does_not_overwrite_an_existing_valid_result(tmp_path):
    prior = tmp_path / "datos.json"
    prior.write_text("válido anterior", encoding="utf-8")
    plan = named_plan(aggregates=(aggregate("suma", "SUM", ref("productos", "precio")),))
    docs = local_documents()
    docs["productos"] = document([{**PRODUCTS[0], "precio": "1e308"}, {**PRODUCTS[1], "precio": "1e308"}])
    with pytest.raises(FetchucciniRuntimeError) as captured:
        execute_plan(plan, tmp_path, source_html=docs)
    assert captured.value.code == "R08" and prior.read_text(encoding="utf-8") == "válido anterior"
