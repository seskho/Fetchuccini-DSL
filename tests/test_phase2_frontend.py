"""Lexer, sintaxis, ámbitos e inferencia de las construcciones de la Fase 2."""

from antlr4 import CommonTokenStream, InputStream
import pytest

from src.compiler import compile_source
from src.generated.FetchucciniLexer import FetchucciniLexer
from src.generated.FetchucciniParser import FetchucciniParser
from src.ir.models import AndExpression, ContainsExpression, FunctionCall, InExpression, IsNullExpression, NotExpression, OrExpression
from src.semantic.semantic_checker import FetchucciniSemanticChecker


NEW_KEYWORDS = (
    "DERIVE SELECT DISTINCT ORDER BY ASC DESC LIMIT OFFSET NOT IN CONTAINS IS NULL "
    "UPPER LOWER TRIM LENGTH REPLACE CONCAT TO_NUMBER TO_STRING ROUND COALESCE ADD SUB MUL DIV"
).split()


def query(*, derive="", where="", select="", order="", limit="", fields=None):
    fields = fields or 'titulo: text FROM "h1" AS STRING, precio: text FROM ".price" AS NUMBER, flexible: text FROM ".auto"'
    return (f'FETCH "https://example.com" EXTRACT {{ {fields} }} '
            f'{derive} {where} {select} {order} {limit} EXPORT AS JSON TO "datos.json";')


def parse(source):
    parser = FetchucciniParser(CommonTokenStream(FetchucciniLexer(InputStream(source))))
    parser.removeErrorListeners()
    tree = parser.program()
    return tree, parser.getNumberOfSyntaxErrors()


@pytest.mark.parametrize("keyword", NEW_KEYWORDS)
def test_every_phase2_keyword_is_reserved_before_identifiers(keyword):
    lexer = FetchucciniLexer(InputStream(keyword))
    token = lexer.nextToken()
    assert lexer.symbolicNames[token.type].startswith(("KW_", "OP_"))
    assert token.text == keyword


def test_token_count_case_sensitivity_longest_match_and_negative_numbers():
    lexer = FetchucciniLexer(InputStream('SELECT select SELECTOR TO_NUMBER TO_NUMBERS TO_STRING UPPERCASE -2.5 -0 "ñ"'))
    stream = CommonTokenStream(lexer)
    stream.fill()
    assert [lexer.symbolicNames[token.type] for token in stream.tokens[:-1]] == [
        "KW_SELECT", "ID", "ID", "KW_TO_NUMBER", "ID", "KW_TO_STRING", "ID", "NUMBER", "NUMBER", "STRING",
    ]
    assert len(lexer.symbolicNames) - 3 == 76


@pytest.mark.parametrize("clauses", [
    {"derive": 'DERIVE { copia: titulo }'},
    {"select": "SELECT titulo"},
    {"select": "SELECT DISTINCT titulo AS nombre, precio"},
    {"order": "ORDER BY titulo, precio DESC"},
    {"limit": "LIMIT 0"},
    {"limit": "LIMIT 5 OFFSET 2"},
    {"where": 'WHERE NOT NOT (titulo CONTAINS "Py" OR precio IN (10, 20)) AND flexible IS NULL'},
])
def test_optional_processing_clauses_are_independently_available(clauses):
    result = compile_source(query(**clauses))
    assert result.success, result.diagnostics


def test_integrated_query_builds_typed_nodes_and_inferred_fields():
    result = compile_source(query(
        derive='DERIVE { nombre: UPPER(TRIM(titulo)), oferta: ROUND(MUL(precio, 0.9), 2) }',
        where='WHERE precio >= 10 AND NOT (titulo CONTAINS "History") AND titulo IS NOT NULL',
        select="SELECT DISTINCT nombre AS titulo, oferta", order="ORDER BY oferta ASC", limit="LIMIT 10 OFFSET 0",
    ))
    assert result.success, result.diagnostics
    plan = result.plan
    assert [(item.alias, item.inferred_type) for item in plan.derived_fields] == [("nombre", "STRING"), ("oferta", "NUMBER")]
    assert isinstance(plan.derived_fields[0].expression, FunctionCall)
    assert plan.derived_fields[0].expression.arguments[0].name == "TRIM"
    assert [(item.source_name, item.output_name) for item in plan.projection] == [("nombre", "titulo"), ("oferta", "oferta")]
    assert plan.distinct and plan.order_by[0].field_name == "oferta"
    assert plan.order_by[0].direction == "ASC" and plan.limit == 10 and plan.offset == 0


def test_not_and_or_precedence_and_parentheses_survive_ir_construction():
    result = compile_source(query(where='WHERE precio == 1 OR NOT precio == 2 AND NOT NOT titulo IS NOT NULL'))
    assert result.success
    expression = result.plan.filter_expression
    assert isinstance(expression, OrExpression)
    conjunction = expression.operands[1]
    assert isinstance(conjunction, AndExpression)
    assert isinstance(conjunction.operands[0], NotExpression)
    double = conjunction.operands[1]
    assert isinstance(double, NotExpression) and isinstance(double.operand, NotExpression)
    assert isinstance(double.operand.operand, IsNullExpression)
    assert double.operand.operand.negated is True
    grouped = compile_source(query(where='WHERE NOT (precio == 1 OR precio == 2) AND titulo CONTAINS "a"')).plan
    assert isinstance(grouped.filter_expression.operands[0].operand, OrExpression)
    assert isinstance(grouped.filter_expression.operands[1], ContainsExpression)


@pytest.mark.parametrize("clauses", [
    {"derive": "DERIVE {}"},
    {"select": "SELECT"},
    {"select": "SELECT *"},
    {"select": "DISTINCT titulo"},
    {"order": "ORDER BY"},
    {"limit": "OFFSET 1"},
    {"derive": 'DERIVE { a: FOO(titulo) }'},
    {"derive": 'DERIVE { a: titulo + 1 }'},
    {"where": "WHERE precio IN ()"},
    {"where": "WHERE precio IN (precio, 1)"},
    {"where": "WHERE precio == NULL"},
    {"where": 'WHERE titulo NOT IN ("a")'},
    {"where": 'WHERE UPPER(titulo) == "A"'},
    {"derive": 'DERIVE { a: NULL }'},
    {"select": "SELECT titulo SELECT precio"},
    {"order": "ORDER BY precio ORDER BY titulo"},
    {"limit": "LIMIT 1 LIMIT 2"},
    {"derive": 'DERIVE { a: titulo } DERIVE { b: titulo }'},
    {"where": "WHERE precio > 1 WHERE precio < 2"},
    {"select": "SELECT titulo WHERE precio > 1"},
    {"order": "ORDER BY precio SELECT titulo"},
    {"limit": 'LIMIT 1 DERIVE { a: titulo }'},
])
def test_invalid_processing_syntax_is_rejected_before_semantic_analysis(clauses):
    result = compile_source(query(**clauses))
    assert not result.success and result.phase in {"syntax", "lexical"}
    assert result.plan is None


def test_empty_function_arguments_are_syntactically_recognized_but_semantically_rejected():
    source = query(derive="DERIVE { nombre: UPPER() }")
    assert parse(source)[1] == 0
    result = compile_source(source)
    assert result.phase == "semantic" and [error.code for error in result.diagnostics] == ["S19"]


@pytest.mark.parametrize("expression,inferred", [
    ("UPPER(titulo)", "STRING"), ("LOWER(titulo)", "STRING"), ("TRIM(titulo)", "STRING"),
    ("LENGTH(titulo)", "NUMBER"), ('REPLACE(titulo, "£", "")', "STRING"),
    ('CONCAT(titulo, " ", TO_STRING(precio))', "STRING"),
    ('TO_NUMBER("12.5")', "NUMBER"), ("TO_STRING(precio)", "STRING"),
    ("ROUND(precio)", "NUMBER"), ("ROUND(precio, ADD(1, 1))", "NUMBER"),
    ('COALESCE(titulo, "ausente")', "STRING"), ('COALESCE(flexible, "ausente")', "AUTO"),
    ("ADD(precio, 1)", "NUMBER"), ("SUB(precio, 1)", "NUMBER"),
    ("MUL(precio, 0.9)", "NUMBER"), ("DIV(precio, 2)", "NUMBER"),
    ("flexible", "AUTO"), ("-2.5", "NUMBER"), ('"moneda"', "STRING"),
])
def test_builtin_functions_and_references_infer_the_required_type(expression, inferred):
    result = compile_source(query(derive=f"DERIVE {{ calculado: {expression} }}"))
    assert result.success, result.diagnostics
    assert result.plan.derived_fields[0].inferred_type == inferred
    symbol = result.symbol_table.lookup("calculado", 0, 0)
    assert symbol.declared_type == inferred and symbol.origin == "DERIVE"


@pytest.mark.parametrize("expression", [
    "UPPER()", "UPPER(titulo, titulo)", "LOWER(precio)", "TRIM(1)", "LENGTH(1)",
    'REPLACE(titulo, "a")', 'CONCAT("a")', 'CONCAT("a", precio)',
    'TO_NUMBER("no-numérico")', 'TO_NUMBER("NaN")', 'TO_NUMBER("Infinity")',
    "TO_STRING()", "ADD(titulo, 1)", 'ADD("1", 1)', "SUB(1)", "MUL(1, 2, 3)",
    "DIV(10, 0)", "DIV(10, -0)", "ROUND(precio, -1)", "ROUND(precio, 16)",
    "ROUND(precio, 1.5)", 'COALESCE(titulo, 0)', "COALESCE(titulo)",
])
def test_static_function_errors_report_s19_without_execution(expression):
    result = compile_source(query(derive=f"DERIVE {{ calculado: {expression} }}"))
    assert result.phase == "semantic"
    assert [error.code for error in result.diagnostics] == ["S19"]


@pytest.mark.parametrize("clauses,code", [
    ({"derive": "DERIVE { copia: futuro, futuro: 1 }"}, "S02"),
    ({"derive": "DERIVE { copia: copia }"}, "S02"),
    ({"derive": "DERIVE { titulo: UPPER(titulo) }"}, "S18"),
    ({"derive": "DERIVE { copia: titulo, copia: titulo }"}, "S18"),
    ({"select": "SELECT desconocido"}, "S02"),
    ({"select": "SELECT titulo AS dato, precio AS dato"}, "S18"),
    ({"select": "SELECT precio AS costo", "order": "ORDER BY precio"}, "S10"),
    ({"select": "SELECT titulo", "order": "ORDER BY precio"}, "S10"),
    ({"order": "ORDER BY desconocido"}, "S10"),
    ({"order": "ORDER BY precio, precio DESC"}, "S10"),
    ({"where": 'WHERE precio CONTAINS "1"'}, "S08"),
    ({"where": 'WHERE titulo IN (1, 2)'}, "S08"),
    ({"where": 'WHERE flexible IN ("a", 1)'}, "S08"),
])
def test_processing_scopes_and_predicate_type_errors(clauses, code):
    result = compile_source(query(**clauses))
    assert result.phase == "semantic" and [error.code for error in result.diagnostics] == [code]


def test_derived_fields_are_visible_progressively_to_where_and_select():
    result = compile_source(query(
        derive='DERIVE { limpio: TRIM(titulo), normal: UPPER(limpio), longitud: LENGTH(normal) }',
        where="WHERE longitud > 3", select="SELECT normal AS titulo, longitud", order="ORDER BY longitud DESC",
    ))
    assert result.success
    assert result.symbol_table.names() == ["flexible", "limpio", "longitud", "normal", "precio", "titulo"]
    assert [field.alias for field in result.plan.derived_fields] == ["limpio", "normal", "longitud"]


def test_projection_renaming_has_a_separate_scope_without_changing_original_references():
    source = query(select="SELECT titulo AS precio, precio AS referencia", order="ORDER BY precio, referencia DESC")
    tree, errors = parse(source)
    assert errors == 0
    checker = FetchucciniSemanticChecker()
    assert checker.check(tree) == []
    assert checker.symbol_table.lookup("precio", 0, 0).declared_type == "NUMBER"
    assert checker.output_symbols["precio"].declared_type == "STRING"
    assert checker.output_symbols["precio"].origin == "SELECT"
    assert checker.output_symbols["precio"].source_name == "titulo"
    assert checker.output_symbols["referencia"].declared_type == "NUMBER"


@pytest.mark.parametrize("lexeme,expected", [("0", 0), ("10", 10), ("00015", 15), ("2147483647", 2147483647), ("0" * 5000 + "1", 1)])
def test_row_bounds_preserve_nonnegative_integer_lexemes(lexeme, expected):
    result = compile_source(query(limit=f"LIMIT {lexeme} OFFSET {lexeme}"))
    assert result.success
    assert type(result.plan.limit) is int and result.plan.limit == expected
    assert type(result.plan.offset) is int and result.plan.offset == expected


@pytest.mark.parametrize("clause", [
    "LIMIT -1", "LIMIT -0", "LIMIT 2.0", "LIMIT 2.5", "LIMIT 2147483648",
    "LIMIT 5 OFFSET -2", "LIMIT 5 OFFSET 1.0", "LIMIT 5 OFFSET 2147483648",
    "LIMIT " + "9" * 5000,
])
def test_invalid_row_bound_lexemes_produce_only_s09(clause):
    result = compile_source(query(limit=clause))
    assert result.phase == "semantic" and [error.code for error in result.diagnostics] == ["S09"]


@pytest.mark.parametrize("clauses,needle,code", [
    ({"derive": "DERIVE { nombre: UPPER() }"}, "UPPER", "S19"),
    ({"derive": "DERIVE { copia: futuro, futuro: 1 }"}, "futuro", "S02"),
    ({"select": "SELECT titulo AS dato, precio AS dato"}, "dato", "S18"),
    ({"order": "ORDER BY desconocido"}, "desconocido", "S10"),
    ({"limit": "LIMIT -1"}, "-1", "S09"),
    ({"where": "WHERE titulo > 1"}, ">", "S08"),
])
def test_new_semantic_diagnostics_keep_precise_source_positions(clauses, needle, code):
    source = query(**clauses)
    result = compile_source(source)
    error = result.diagnostics[0]
    assert error.code == code and error.phase == "semantic" and error.line == 1
    expected = source.rfind(needle, 0, source.index("EXPORT")) if code == "S18" else source.index(needle)
    assert error.column == expected


def test_unknown_derive_reference_does_not_cascade_into_function_or_filter_type_errors():
    result = compile_source(query(
        derive="DERIVE { calculado: ADD(ausente, 1) }", where="WHERE calculado > 1",
    ))
    assert result.phase == "semantic" and [error.code for error in result.diagnostics] == ["S02"]
