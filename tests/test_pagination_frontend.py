"""PAGINATE se valida por fuente y conserva posiciones y vocabularios históricos."""

from pathlib import Path

from antlr4 import CommonTokenStream, InputStream
import pytest

from src.compiler import compile_file, compile_source
from src.domain_validation import DomainValidationError, RESERVED_IDENTIFIERS_V3, RESERVED_IDENTIFIERS_V4, validate_identifier
from src.generated.FetchucciniLexer import FetchucciniLexer
from src.generated.FetchucciniParser import FetchucciniParser
from src.ir.models import PaginationPlan
from src.ir.serialization import plan_version
from src.pagination_validation import parse_max_pages


ROOT = Path(__file__).resolve().parents[1]


def query(pagination='PAGINATE NEXT "li.next a" MAX 3', processing=""):
    return (f'FETCH "https://example.com/catalogo" {pagination} EACH "article" '
            'EXTRACT { titulo: text FROM "h1" AS STRING, precio: text FROM ".precio" AS NUMBER } '
            f'{processing} EXPORT AS JSON TO "datos.json";')


def source(name, pagination=""):
    return (f'SOURCE {name} {{ FETCH "https://example.com/{name}" {pagination} EACH "article" '
            'EXTRACT { codigo: text FROM ".codigo" AS STRING } } ')


def test_new_keywords_reuse_the_existing_max_token_and_keep_number_literals():
    lexer = FetchucciniLexer(InputStream('PAGINATE NEXT MAX paginate next NEXT_PAGE MAXIMUM -2.5 "ñ"'))
    stream = CommonTokenStream(lexer)
    stream.fill()
    assert [lexer.symbolicNames[item.type] for item in stream.tokens[:-1]] == [
        "KW_PAGINATE", "KW_NEXT", "KW_MAX", "ID", "ID", "ID", "ID", "NUMBER", "STRING",
    ]
    assert len(lexer.symbolicNames) - 3 == 78
    assert RESERVED_IDENTIFIERS_V4 - RESERVED_IDENTIFIERS_V3 == {"PAGINATE", "NEXT"}


@pytest.mark.parametrize("word", ["NEXT", "PAGINATE"])
@pytest.mark.parametrize("version", [1, 2, 3])
def test_historical_identifier_versions_keep_their_original_vocabulary(word, version):
    assert validate_identifier(word, version=version) is None
    with pytest.raises(DomainValidationError):
        validate_identifier(word, version=4)
    with pytest.raises(DomainValidationError):
        validate_identifier(word)


@pytest.mark.parametrize("lexeme,expected", [("1", 1), ("3", 3), ("20", 20), ("0002", 2), ("0" * 5000 + "1", 1)])
def test_max_pages_accepts_only_positive_decimal_integer_lexemes(lexeme, expected):
    result = compile_source(query(f'PAGINATE NEXT "a.next" MAX {lexeme}'))
    assert result.success, result.diagnostics
    assert type(result.plan.pagination.max_pages) is int
    assert result.plan.pagination.max_pages == expected


@pytest.mark.parametrize("lexeme", ["0", "-0", "-1", "2.0", "2.5", "21", "999999", "9" * 5000])
def test_invalid_max_lexemes_are_s20_after_successful_parsing(lexeme):
    text = query(f'PAGINATE NEXT "a.next" MAX {lexeme}')
    parser = FetchucciniParser(CommonTokenStream(FetchucciniLexer(InputStream(text))))
    parser.removeErrorListeners()
    parser.program()
    assert parser.getNumberOfSyntaxErrors() == 0
    result = compile_source(text)
    assert result.phase == "semantic" and [error.code for error in result.diagnostics] == ["S20"]
    assert result.diagnostics[0].column == text.index(lexeme, text.index(" MAX "))


@pytest.mark.parametrize("selector", ["", "  ", "div["])
def test_navigation_selector_errors_use_s20_and_point_to_the_string(selector):
    text = query(f'PAGINATE NEXT "{selector}" MAX 3')
    result = compile_source(text)
    assert result.phase == "semantic" and [error.code for error in result.diagnostics] == ["S20"]
    assert result.diagnostics[0].column == text.index('"' + selector + '"', text.index("NEXT"))


def test_each_and_extract_selectors_keep_s04_instead_of_s20():
    result = compile_source(query().replace('EACH "article"', 'EACH "div["'))
    assert [error.code for error in result.diagnostics] == ["S04"]
    result = compile_source(query().replace('FROM "h1"', 'FROM "div["'))
    assert [error.code for error in result.diagnostics] == ["S04"]


def test_invalid_selector_and_max_accumulate_independent_s20_diagnostics():
    result = compile_source(query('PAGINATE NEXT "div[" MAX 0'))
    assert [error.code for error in result.diagnostics] == ["S20", "S20"]
    assert result.plan is None


def test_pagination_inside_sources_is_independent_and_preserves_positions():
    text = (source("productos", 'PAGINATE NEXT "a.siguiente" MAX 2') + source("stock")
            + 'FROM productos JOIN stock ON productos.codigo == stock.codigo EXPORT AS JSON TO "datos.json";')
    result = compile_source(text)
    assert result.success, result.diagnostics
    assert result.plan.pagination is None
    assert result.plan.sources[0].pagination == PaginationPlan("a.siguiente", 2, 1, text.index("PAGINATE"))
    assert result.plan.sources[1].pagination is None
    assert plan_version(result.plan) == 4


def test_source_name_is_included_in_a_pagination_diagnostic():
    text = (source("productos", 'PAGINATE NEXT "a.next" MAX 0')
            + 'FROM productos EXPORT AS JSON TO "datos.json";')
    result = compile_source(text)
    error = result.diagnostics[0]
    assert error.code == "S20" and "productos" in error.message


def test_pagination_and_aggregate_max_have_separate_contexts():
    result = compile_source(query(processing="AGGREGATE { mayor: MAX(precio), cantidad: COUNT(*) }"))
    assert result.success, result.diagnostics
    assert result.plan.pagination.max_pages == 3
    assert result.plan.aggregates[0].call.function_name == "MAX"
    assert result.plan.aggregates[0].inferred_type == "NUMBER"


@pytest.mark.parametrize("text", [
    query('PAGINATE "a.next" MAX 3'), query('PAGINATE NEXT "a.next" 3'),
    query('PAGINATE NEXT "a.next" MAX 3 PAGINATE NEXT "a.next" MAX 4'),
    query("").replace('EACH "article"', 'EACH "article" PAGINATE NEXT "a.next" MAX 3'),
    query("", processing='PAGINATE NEXT "a.next" MAX 3'),
    source("productos") + 'FROM productos PAGINATE NEXT "a.next" MAX 3 EXPORT AS JSON TO "datos.json";',
])
def test_pagination_requires_next_max_and_the_correct_scope_and_clause_order(text):
    result = compile_source(text)
    assert result.phase == "syntax" and result.plan is None


def test_absent_pagination_keeps_the_minimum_historical_version():
    result = compile_source(query(""))
    assert result.success and result.plan.pagination is None
    assert plan_version(result.plan) == 1


def test_new_semantic_fixture_has_one_s20_with_source_position():
    result = compile_file(ROOT / "tests" / "invalid" / "S20_paginacion_invalida.wf")
    assert result.phase == "semantic" and [error.code for error in result.diagnostics] == ["S20"]
    assert result.diagnostics[0].line == 2


@pytest.mark.parametrize("value", [True, 3, None, [], "2.0", "-1", "21"])
def test_page_bound_helper_rejects_nonlexemes_and_invalid_values(value):
    with pytest.raises(DomainValidationError) as caught:
        parse_max_pages(value)
    assert caught.value.code == "S20"
