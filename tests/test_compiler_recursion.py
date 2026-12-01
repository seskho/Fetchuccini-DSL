"""Las consultas con anidamiento excesivo producen diagnósticos controlados."""

import sys

import pytest

from src import compiler


def query(depth):
    return (
        'FETCH "https://example.com" EXTRACT { a: text FROM "h1" } WHERE '
        + "(" * depth + 'a == "a"' + ")" * depth
        + ' EXPORT AS JSON TO "datos.json";'
    )


def assert_recursion_diagnostic(result):
    assert not result.success and result.phase == "syntax" and result.plan is None
    assert [error.code for error in result.diagnostics] == ["P02"]
    error = result.diagnostics[0]
    assert error.phase == "syntax" and error.line >= 1 and error.column >= 0
    assert "capacidad de anidamiento" in error.message


def test_deep_parentheses_return_diagnostic_instead_of_raising_recursion_error():
    assert_recursion_diagnostic(compiler.compile_source(query(sys.getrecursionlimit() + 20)))


def test_supported_parentheses_are_still_accepted():
    assert compiler.compile_source(query(20)).success


@pytest.mark.parametrize("visitor", ["semantic", "plan_builder"])
def test_visitor_recursion_is_also_a_controlled_compilation_failure(monkeypatch, visitor):
    def exhausted(*args, **kwargs):
        raise RecursionError("límite del recorrido de prueba")
    if visitor == "semantic":
        monkeypatch.setattr(compiler.FetchucciniSemanticChecker, "check", exhausted)
    else:
        from src.ir.plan_builder import PlanBuilder
        monkeypatch.setattr(PlanBuilder, "visit", exhausted)
    assert_recursion_diagnostic(compiler.compile_source(query(0)))
