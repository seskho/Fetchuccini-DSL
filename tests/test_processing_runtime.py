"""Etapas del runtime v2: filtros, esquema final, DISTINCT, orden y ventana."""

import csv
from dataclasses import replace
import json
from pathlib import Path

import pytest

from src.ir.models import (
    AndExpression, Comparison, ContainsExpression, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, Identifier, InExpression, IsNullExpression, NotExpression,
    NumberLiteral, OrderItem, OrExpression, ProjectionItem, StringLiteral,
)
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.execution_engine import ExecutionResult, execute_plan
from src.runtime.filter_engine import evaluate_filter
from src.runtime.projection_engine import distinct_records, output_columns
from src.runtime.sort_engine import apply_window, sort_records


HTML = """<main>
<article><h1>Alpha</h1><b>Books</b><i>20</i></article>
<article><h1>Beta</h1><b>Books</b><i>10</i></article>
<article><h1>Gamma</h1><b>Travel</b><i>30</i></article>
<article><h1>Delta</h1><b>Books</b><i>20</i></article>
<article><h1>Épsilon</h1><b>Travel</b><i>40</i></article>
<article><h1>Missing</h1><b>Books</b></article>
</main>"""


def base_plan(**changes):
    plan = ExecutionPlan(
        "https://books.toscrape.com/", "article",
        (FieldPlan("title", "text", "h1", declared_type="STRING"),
         FieldPlan("category", "text", "b", declared_type="STRING"),
         FieldPlan("price", "text", "i", declared_type="NUMBER")),
        None, "JSON", "datos.json",
    )
    return replace(plan, **changes)


def advanced_plan(**changes):
    plan = base_plan(
        derived_fields=(
            DerivedFieldPlan("lower_category", FunctionCall("LOWER", (Identifier("category"),)), "STRING"),
            DerivedFieldPlan("offer", FunctionCall("MUL", (Identifier("price"), NumberLiteral(0.5))), "NUMBER"),
        ),
        filter_expression=Comparison(Identifier("offer"), ">=", NumberLiteral(5)),
        projection=(ProjectionItem("lower_category", "categoria"), ProjectionItem("offer", "oferta")),
        distinct=True, order_by=(OrderItem("oferta", "DESC"),), limit=2, offset=1,
    )
    return replace(plan, **changes)


@pytest.mark.parametrize("export_format", ["JSON", "CSV"])
def test_full_pipeline_order_and_stage_statistics(tmp_path, export_format):
    plan = advanced_plan(export_format=export_format, export_path="datos." + export_format.lower())
    result = execute_plan(plan, tmp_path, html=HTML)
    assert result.records == [{"categoria": "travel", "oferta": 15.0}, {"categoria": "books", "oferta": 10.0}]
    assert (result.found_count, result.filtered_count, result.discarded_count,
            result.projected_count, result.distinct_count, result.duplicates_removed,
            result.offset_skipped, result.limit_removed, result.exported_count) == (6, 5, 1, 5, 4, 1, 1, 1, 2)
    assert result.found_count == result.discarded_count + result.filtered_count
    assert result.projected_count == result.duplicates_removed + result.distinct_count
    assert result.distinct_count == result.offset_skipped + result.limit_removed + result.exported_count
    if export_format == "JSON":
        assert json.loads(result.output_path.read_text(encoding="utf-8")) == result.records
    else:
        with result.output_path.open(encoding="utf-8", newline="") as stream:
            assert list(csv.reader(stream)) == [["categoria", "oferta"], ["travel", "15.0"], ["books", "10.0"]]


@pytest.mark.parametrize("export_format,expected", [("CSV", "categoria,oferta"), ("JSON", "[]")])
@pytest.mark.parametrize("empty_reason", ["limit", "offset", "no_matches"])
def test_empty_results_preserve_projected_headers(tmp_path, export_format, expected, empty_reason):
    changes = {"limit": 0} if empty_reason == "limit" else (
        {"offset": 100} if empty_reason == "offset" else {"each_selector": ".absent"}
    )
    plan = advanced_plan(export_format=export_format, export_path="vacio." + export_format.lower(), **changes)
    result = execute_plan(plan, tmp_path, html=HTML)
    assert result.records == [] and result.exported_count == 0
    assert result.output_path.read_text(encoding="utf-8").strip() == expected


def test_implicit_projection_includes_extracted_and_derived_columns_in_order(tmp_path):
    plan = advanced_plan(projection=None, distinct=False, order_by=(), limit=None, offset=0)
    result = execute_plan(plan, tmp_path, html=HTML)
    assert output_columns(plan) == ("title", "category", "price", "lower_category", "offer")
    assert list(result.records[0]) == list(output_columns(plan))
    assert result.duplicates_removed == result.offset_skipped == result.limit_removed == 0


def test_select_can_repeat_original_and_shadow_an_excluded_name(tmp_path):
    plan = base_plan(projection=(ProjectionItem("price", "title"), ProjectionItem("title", "label"),
                                 ProjectionItem("price", "again")), limit=1)
    assert execute_plan(plan, tmp_path, html=HTML).records == [{"title": 20.0, "label": "Alpha", "again": 20.0}]


def test_filter_can_use_fields_that_select_excludes(tmp_path):
    plan = base_plan(filter_expression=Comparison(Identifier("price"), "<", NumberLiteral(15)),
                     projection=(ProjectionItem("title", "nombre"),))
    assert execute_plan(plan, tmp_path, html=HTML).records == [{"nombre": "Beta"}]


def test_distinct_is_typed_stable_and_treats_equivalent_numbers_as_equal():
    records = [{"v": 10}, {"v": 10.0}, {"v": "10"}, {"v": None}, {"v": None}, {"v": "10.0"}]
    result = distinct_records(records, ("v",))
    assert result == [records[0], records[2], records[3], records[5]]
    assert result[0] is records[0]


def test_distinct_compares_entire_selected_tuple_without_string_concatenation():
    records = [{"a": "ab", "b": "c"}, {"a": "a", "b": "bc"}, {"a": "ab", "b": "c"}]
    assert distinct_records(records, ("a", "b")) == records[:2]


@pytest.mark.parametrize("direction,expected", [("ASC", ["one", "two", "null1", "null2"]),
                                               ("DESC", ["two", "one", "null1", "null2"])])
def test_sort_numbers_with_nulls_last_in_both_directions(direction, expected):
    records = [{"id": "null1", "v": None}, {"id": "two", "v": 2.0},
               {"id": "null2", "v": None}, {"id": "one", "v": 1.0}]
    result = sort_records(records, (OrderItem("v", direction),), {"v": "NUMBER"})
    assert [record["id"] for record in result] == expected


def test_sort_multiple_criteria_is_stable_and_uses_projected_names(tmp_path):
    plan = base_plan(projection=(ProjectionItem("category", "grupo"), ProjectionItem("price", "costo"),
                                 ProjectionItem("title", "nombre")),
                     order_by=(OrderItem("grupo"), OrderItem("costo", "DESC")))
    result = execute_plan(plan, tmp_path, html=HTML)
    assert [record["nombre"] for record in result.records] == ["Alpha", "Delta", "Beta", "Missing", "Épsilon", "Gamma"]


@pytest.mark.parametrize("data_type", ["STRING", "AUTO"])
def test_text_sort_is_deterministic_unicode_and_case_sensitive(data_type):
    records = [{"v": value} for value in ["b", "A", "á", "a"]]
    assert [record["v"] for record in sort_records(records, (OrderItem("v"),), {"v": data_type})] == ["A", "a", "b", "á"]


def test_auto_numeric_text_retains_textual_sort_order():
    records = [{"v": value} for value in ["2", "10", "1"]]
    assert [record["v"] for record in sort_records(records, (OrderItem("v"),), {"v": "AUTO"})] == ["1", "10", "2"]


def test_mixed_effective_auto_types_raise_before_replacing_previous_output(tmp_path):
    prior = tmp_path / "datos.json"
    prior.write_text("resultado anterior", encoding="utf-8")
    plan = base_plan(
        fields=(FieldPlan("price", "text", "i"),),
        derived_fields=(DerivedFieldPlan("v", FunctionCall("COALESCE", (Identifier("price"), NumberLiteral(0))), "AUTO"),),
        projection=(ProjectionItem("v", "v"),), order_by=(OrderItem("v", line=10, column=8),),
    )
    with pytest.raises(FetchucciniRuntimeError, match="tipos incompatibles") as captured:
        execute_plan(plan, tmp_path, html=HTML)
    assert captured.value.field == "v" and captured.value.line == 10
    assert prior.read_text(encoding="utf-8") == "resultado anterior"


@pytest.mark.parametrize("offset,limit,count,skipped,removed", [
    (0, None, 4, 0, 0), (0, 0, 0, 0, 4), (0, 1, 1, 0, 3), (0, 20, 4, 0, 0),
    (1, 2, 2, 1, 1), (10, 2, 0, 4, 0), (2147483647, 2147483647, 0, 4, 0),
])
def test_window_counts_real_skips_and_applies_offset_before_limit(offset, limit, count, skipped, removed):
    records = [{"v": number} for number in range(4)]
    selected, actual_skipped, actual_removed = apply_window(records, offset, limit)
    assert len(selected) == count and (actual_skipped, actual_removed) == (skipped, removed)
    assert selected == records[skipped:skipped + count]


@pytest.mark.parametrize("offset,limit", [(-1, 1), (0, -1), (1, None), (0, True), (False, 1),
                                         (0, 1.5), (0, 2147483648)])
def test_invalid_manual_plan_window_has_controlled_runtime_error(offset, limit):
    with pytest.raises(FetchucciniRuntimeError):
        apply_window([], offset, limit)


def test_historical_execution_result_constructor_keeps_consistent_default_stats():
    result = ExecutionResult(3, 2, 2, Path("datos.json"), [])
    assert result.projected_count == result.distinct_count == 2
    assert result.discarded_count == 1
    assert result.duplicates_removed == result.offset_skipped == result.limit_removed == 0


@pytest.mark.parametrize("operand,negated,expected", [(None, False, True), (None, True, False),
                                                    ("", False, False), (0.0, False, False),
                                                    ("", True, True), (0.0, True, True)])
def test_is_null_checks_absence_without_confusing_empty_or_zero(operand, negated, expected):
    assert evaluate_filter(IsNullExpression(Identifier("v"), negated), {"v": operand}) is expected


@pytest.mark.parametrize("left,right,expected", [("Python", "Python", True), ("Python", "python", False),
                                               ("Perú", "ú", True), (None, "x", False),
                                               ("x", None, False), ("", "", True)])
def test_contains_is_literal_case_sensitive_and_handles_none(left, right, expected):
    expression = ContainsExpression(Identifier("left"), Identifier("right"))
    assert evaluate_filter(expression, {"left": left, "right": right}) is expected


def test_contains_rejects_numeric_auto_without_implicit_string_conversion():
    with pytest.raises(FetchucciniRuntimeError, match="TO_STRING"):
        evaluate_filter(ContainsExpression(Identifier("v"), StringLiteral("1")), {"v": 10.0})


@pytest.mark.parametrize("left,values,expected", [("Books", (StringLiteral("Books"), StringLiteral("Travel")), True),
                                                ("Other", (StringLiteral("Books"),), False),
                                                ("10", (NumberLiteral(10), NumberLiteral(20)), True),
                                                (None, (NumberLiteral(10),), False)])
def test_in_reuses_equality_with_auto_and_none(left, values, expected):
    assert evaluate_filter(InExpression(Identifier("v"), values), {"v": left}) is expected


def test_in_stops_after_first_match(monkeypatch):
    from src.runtime import filter_engine
    values = (NumberLiteral(10), NumberLiteral(20))
    original = filter_engine._operand
    def guarded(expression, record, types):
        assert expression is not values[1], "IN evaluó un candidato posterior a la coincidencia."
        return original(expression, record, types)
    monkeypatch.setattr(filter_engine, "_operand", guarded)
    assert evaluate_filter(InExpression(Identifier("v"), values), {"v": "10"})


def test_not_uses_two_valued_logic_and_allows_consecutive_negation():
    comparison = Comparison(Identifier("v"), ">", NumberLiteral(10))
    assert evaluate_filter(NotExpression(comparison), {"v": None})
    assert not evaluate_filter(NotExpression(NotExpression(comparison)), {"v": None})
    exclude_absence = AndExpression((IsNullExpression(Identifier("v"), True), NotExpression(comparison)))
    assert not evaluate_filter(exclude_absence, {"v": None})


def test_new_predicates_combine_with_and_or_short_circuit():
    dangerous = Comparison(Identifier("bad"), ">", NumberLiteral(10))
    left = ContainsExpression(Identifier("title"), StringLiteral("Py"))
    expression = OrExpression((left, AndExpression((NotExpression(left), dangerous))))
    assert evaluate_filter(expression, {"title": "Python", "bad": "not numeric"})
