"""Funciones escalares: resultados, tipos, ausencia, errores y evaluación diferida."""

import pytest

from src.builtins import BUILTIN_FUNCTIONS
from src.ir.models import DerivedFieldPlan, FieldPlan, FunctionCall, Identifier, NumberLiteral, StringLiteral
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.expression_engine import apply_derived_fields, evaluate_expression
from src.runtime.functions import FUNCTION_IMPLEMENTATIONS, invoke_function


def call(name, *arguments, line=0, column=0):
    return FunctionCall(name, tuple(arguments), line, column)


CASES = [
    ("UPPER", ["año"], "AÑO"), ("LOWER", ["ÑANDÚ"], "ñandú"),
    ("TRIM", [" \t texto \n"], "texto"), ("LENGTH", ["á😀"], 2.0),
    ("REPLACE", ["a.b.a", ".", "_"], "a_b_a"),
    ("CONCAT", ["á", "", "β"], "áβ"),
    ("TO_NUMBER", [" -1.25 "], -1.25), ("TO_STRING", [1.5], "1.5"),
    ("ADD", [1.5, 2.5], 4.0), ("SUB", [5, 8], -3.0),
    ("MUL", [2.5, 4], 10.0), ("DIV", [1, 4], 0.25),
    ("ROUND", [2.5], 2.0), ("ROUND", [2.675, 2], 2.67),
    ("COALESCE", [None, 0], 0.0),
]


def test_runtime_function_registry_matches_the_single_signature_catalog():
    assert set(FUNCTION_IMPLEMENTATIONS) == set(BUILTIN_FUNCTIONS)


@pytest.mark.parametrize("name,arguments,expected", CASES)
def test_each_function_returns_the_documented_value_and_scalar_type(name, arguments, expected):
    result = invoke_function(name, arguments)
    assert result == expected
    assert type(result) is type(expected)


@pytest.mark.parametrize("name", list(BUILTIN_FUNCTIONS))
def test_every_function_rejects_missing_arguments(name):
    spec = BUILTIN_FUNCTIONS[name]
    with pytest.raises(FetchucciniRuntimeError, match="argumento"):
        invoke_function(name, [None] * (spec.min_args - 1))


@pytest.mark.parametrize("name", [name for name, spec in BUILTIN_FUNCTIONS.items() if spec.max_args is not None])
def test_fixed_arity_functions_reject_excess_arguments(name):
    with pytest.raises(FetchucciniRuntimeError, match="argumento"):
        invoke_function(name, [None] * (BUILTIN_FUNCTIONS[name].max_args + 1))


@pytest.mark.parametrize("name,arguments,expected", [case for case in CASES if case[0] != "COALESCE"])
def test_ordinary_functions_propagate_none(name, arguments, expected):
    assert invoke_function(name, [None, *arguments[1:]]) is None


@pytest.mark.parametrize("name,arguments,expected", [
    ("UPPER", [""], ""), ("LOWER", [""], ""), ("TRIM", [""], ""),
    ("LENGTH", [""], 0.0), ("CONCAT", ["", ""], ""),
    ("REPLACE", ["", "a", "b"], ""), ("TO_STRING", [""], ""),
    ("COALESCE", ["", "respaldo"], ""), ("COALESCE", [None, None], None),
    ("COALESCE", [0.0, 10.0], 0.0),
])
def test_empty_zero_and_none_are_distinct_values(name, arguments, expected):
    assert invoke_function(name, arguments) == expected


@pytest.mark.parametrize("name", ["UPPER", "LOWER", "TRIM", "LENGTH", "REPLACE", "CONCAT"])
def test_text_functions_do_not_implicitly_convert_numeric_auto_values(name):
    count = BUILTIN_FUNCTIONS[name].min_args
    with pytest.raises(FetchucciniRuntimeError, match="textuales"):
        invoke_function(name, [10.0] * count)


@pytest.mark.parametrize("name,arguments", [("ADD", ["12", 2]), ("SUB", ["12", 2]),
                                          ("MUL", ["12", 2]), ("DIV", ["12", 2]),
                                          ("ROUND", ["12", 2])])
def test_arithmetic_accepts_convertible_auto_but_not_explicit_string(name, arguments):
    assert isinstance(invoke_function(name, arguments), float)
    with pytest.raises(FetchucciniRuntimeError, match="conversión explícita"):
        invoke_function(name, arguments, ["STRING", "NUMBER"])


def test_null_propagation_does_not_hide_known_type_incompatibility():
    with pytest.raises(FetchucciniRuntimeError, match="conversión explícita"):
        invoke_function("ADD", [None, "texto"], ["NUMBER", "STRING"])


@pytest.mark.parametrize("value", ["", "texto", "NaN", "Infinity", "1e9999"])
def test_to_number_rejects_invalid_external_text(value):
    with pytest.raises(FetchucciniRuntimeError, match="TO_NUMBER") as captured:
        invoke_function("TO_NUMBER", [value], field="precio", record_index=2)
    assert captured.value.field == "precio" and captured.value.record_index == 2


@pytest.mark.parametrize("name,arguments", [("ADD", [1e308, 1e308]), ("SUB", [-1e308, 1e308]),
                                          ("MUL", [1e308, 1e308]), ("DIV", [1e308, 1e-308])])
def test_numeric_overflow_is_a_controlled_runtime_error(name, arguments):
    with pytest.raises(FetchucciniRuntimeError, match="finito"):
        invoke_function(name, arguments)


@pytest.mark.parametrize("precision", [-1, 16, 1.5, "incompatible"])
def test_invalid_dynamic_round_precision(precision):
    with pytest.raises(FetchucciniRuntimeError, match="ROUND"):
        evaluate_expression(call("ROUND", NumberLiteral(12.345), Identifier("precision")),
                            {"precision": precision})


@pytest.mark.parametrize("precision", ["2", "2.0", 2.0, 2])
def test_valid_dynamic_round_precision(precision):
    assert evaluate_expression(call("ROUND", NumberLiteral(12.345), Identifier("precision")),
                               {"precision": precision}) == round(12.345, 2)


def test_nested_functions_and_explicit_number_to_string_conversion():
    expression = call("CONCAT", StringLiteral("Precio: "),
                      call("TO_STRING", call("ROUND", call("MUL", Identifier("price"), NumberLiteral(0.9)),
                                             NumberLiteral(2))))
    assert evaluate_expression(expression, {"price": 10.0}) == "Precio: 9.0"


@pytest.mark.parametrize("first", [0.0, "", "disponible"])
def test_coalesce_stops_at_first_non_null_without_evaluating_later_arguments(first):
    dangerous = call("DIV", NumberLiteral(1), Identifier("zero"))
    expression = call("COALESCE", Identifier("first"), dangerous)
    assert evaluate_expression(expression, {"first": first, "zero": 0.0}) == first


def test_coalesce_evaluates_next_argument_when_first_is_none():
    expression = call("COALESCE", Identifier("first"), call("DIV", NumberLiteral(1), Identifier("zero")))
    with pytest.raises(FetchucciniRuntimeError, match="cero"):
        evaluate_expression(expression, {"first": None, "zero": 0.0})


def test_ordinary_functions_evaluate_later_arguments_even_after_none_with_location():
    expression = call("ADD", Identifier("missing"),
                      call("DIV", NumberLiteral(1), Identifier("zero"), line=7, column=16))
    with pytest.raises(FetchucciniRuntimeError, match="DIV") as captured:
        evaluate_expression(expression, {"missing": None, "zero": 0.0}, record_index=3,
                            target_field="calculado")
    error = captured.value
    assert (error.field, error.record_index, error.line, error.column) == ("calculado", 3, 7, 16)


def test_derive_evaluates_declarations_in_order_without_mutating_other_records():
    fields = (FieldPlan("original", "text", "h1", declared_type="STRING"),)
    derived = (
        DerivedFieldPlan("mayuscula", call("UPPER", Identifier("original")), "STRING"),
        DerivedFieldPlan("resultado", call("CONCAT", Identifier("mayuscula"), StringLiteral("!")), "STRING"),
    )
    originals = [{"original": "uno"}, {"original": "dos"}]
    result = apply_derived_fields(originals, derived, fields)
    assert [record["resultado"] for record in result] == ["UNO!", "DOS!"]
    assert originals == [{"original": "uno"}, {"original": "dos"}]
    assert result[0] is not result[1] and result[0] is not originals[0]


def test_derive_forward_reference_and_overwrite_are_runtime_errors_for_manual_plans():
    with pytest.raises(FetchucciniRuntimeError, match="disponible"):
        apply_derived_fields([{"a": "x"}], (DerivedFieldPlan("b", Identifier("future"), "AUTO"),))
    with pytest.raises(FetchucciniRuntimeError, match="sobrescribir"):
        apply_derived_fields([{"a": "x"}], (DerivedFieldPlan("a", StringLiteral("y"), "STRING"),))


def test_unknown_function_cannot_select_arbitrary_python_operations():
    with pytest.raises(FetchucciniRuntimeError, match="no está admitida"):
        evaluate_expression(call("__import__", StringLiteral("os")), {})
