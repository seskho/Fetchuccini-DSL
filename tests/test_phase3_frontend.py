"""Gramática y semántica de fuentes, JOIN, GROUP BY, AGGREGATE y HAVING."""

from pathlib import Path

from antlr4 import CommonTokenStream, InputStream
import pytest

from src.compiler import compile_file, compile_source
from src.domain_validation import DomainValidationError, RESERVED_IDENTIFIERS_V1, RESERVED_IDENTIFIERS_V2, RESERVED_IDENTIFIERS_V3, validate_identifier
from src.generated.FetchucciniLexer import FetchucciniLexer
from src.generated.FetchucciniParser import FetchucciniParser
from src.ir.models import Identifier, QualifiedIdentifier
from src.semantic.semantic_checker import FetchucciniSemanticChecker


ROOT = Path(__file__).resolve().parents[1]
NEW_WORDS = "SOURCE JOIN INNER LEFT ON GROUP AGGREGATE COUNT SUM AVG MIN MAX HAVING".split()


def source(name, fields='codigo: text FROM ".codigo" AS STRING', url=None):
    return f'SOURCE {name} {{ FETCH "{url or "https://example.com/" + name}" EXTRACT {{ {fields} }} }} '


def named(processing="", join="JOIN inventario ON productos.codigo == inventario.codigo", *, right_type="STRING"):
    return (
        source("productos", 'codigo: text FROM ".codigo" AS STRING, nombre: text FROM "h1" AS STRING, categoria: text FROM ".cat" AS STRING, precio: text FROM ".price" AS NUMBER')
        + source("inventario", f'codigo: text FROM ".codigo" AS {right_type}, stock: text FROM ".stock" AS NUMBER')
        + f'FROM productos {join} {processing} EXPORT AS JSON TO "datos.json";'
    )


def single(processing=""):
    return ('FETCH "https://example.com" EXTRACT { codigo: text FROM ".codigo" AS STRING, '
            'categoria: text FROM ".cat" AS STRING, precio: text FROM ".price" AS NUMBER } '
            + processing + ' EXPORT AS JSON TO "datos.json";')


@pytest.mark.parametrize("word", NEW_WORDS)
def test_phase3_words_and_historical_identifier_versions(word):
    token = FetchucciniLexer(InputStream(word)).nextToken()
    assert token.type != FetchucciniLexer.ID
    assert word in RESERVED_IDENTIFIERS_V3 - RESERVED_IDENTIFIERS_V2
    assert validate_identifier(word, version=1) is None
    assert validate_identifier(word, version=2) is None
    with pytest.raises(DomainValidationError):
        validate_identifier(word)


def test_dots_stars_decimals_case_and_longest_match_are_distinct():
    lexer = FetchucciniLexer(InputStream("SOURCE source SOURCES productos.codigo -2.5 . COUNT(*)"))
    stream = CommonTokenStream(lexer)
    stream.fill()
    assert [lexer.symbolicNames[item.type] for item in stream.tokens[:-1]] == [
        "KW_SOURCE", "ID", "ID", "ID", "DOT", "ID", "NUMBER", "DOT", "KW_COUNT", "LPAREN", "STAR", "RPAREN",
    ]
    assert len(lexer.symbolicNames) - 3 == 76


@pytest.mark.parametrize("join", [
    "JOIN inventario ON productos.codigo == inventario.codigo",
    "INNER JOIN inventario ON productos.codigo == inventario.codigo",
    "LEFT JOIN inventario ON productos.codigo == inventario.codigo",
    "JOIN inventario ON inventario.codigo == productos.codigo",
])
def test_join_spelling_and_both_key_orientations_are_accepted(join):
    result = compile_source(named(join=join))
    assert result.success, result.diagnostics
    plan = result.plan
    assert plan.source_url is None and plan.each_selector is None and plan.fields == ()
    assert [item.name for item in plan.sources] == ["productos", "inventario"]
    assert plan.base_source == "productos" and len(plan.joins) == 1
    assert plan.joins[0].join_type == ("LEFT" if join.startswith("LEFT") else "INNER")
    assert type(plan.joins[0].left_key) is QualifiedIdentifier
    assert plan.joins[0].operator == "=="


def test_qualified_references_work_in_derive_filter_group_and_aggregate():
    result = compile_source(named(
        'DERIVE { valor: MUL(productos.precio, inventario.stock), nombre: UPPER(productos.nombre) } '
        'WHERE productos.precio >= 10 GROUP BY productos.categoria AS categoria '
        'AGGREGATE { cantidad: COUNT(*), unidades: SUM(inventario.stock), total: SUM(valor) } '
        'HAVING cantidad >= 2 AND NOT categoria IS NULL SELECT categoria, total ORDER BY total DESC'
    ))
    # Un alias DERIVE no puede ocultar un nombre simple extraído.
    assert result.phase == "semantic" and [item.code for item in result.diagnostics] == ["S18"]
    valid = compile_source(named(
        'DERIVE { valor: MUL(productos.precio, inventario.stock), nombre_alto: UPPER(productos.nombre) } '
        'WHERE productos.precio >= 10 GROUP BY productos.categoria AS categoria '
        'AGGREGATE { cantidad: COUNT(*), unidades: SUM(inventario.stock), total: SUM(valor) } '
        'HAVING cantidad >= 2 AND NOT categoria IS NULL SELECT categoria, total ORDER BY total DESC'
    ))
    assert valid.success, valid.diagnostics
    assert valid.plan.derived_fields[0].inferred_type == "NUMBER"
    assert valid.plan.group_by[0].source_reference == QualifiedIdentifier("productos", "categoria")
    assert [item.inferred_type for item in valid.plan.aggregates] == ["NUMBER", "NUMBER", "NUMBER"]
    assert valid.plan.aggregates[0].call.count_all and valid.plan.aggregates[0].call.argument is None


@pytest.mark.parametrize("processing", [
    "GROUP BY categoria",
    "GROUP BY categoria, codigo AS clave",
    "AGGREGATE { cantidad: COUNT(*) }",
    "AGGREGATE { cantidad: COUNT(codigo), total: SUM(precio), media: AVG(precio), menor: MIN(precio), mayor: MAX(precio) }",
    "GROUP BY categoria AGGREGATE { cantidad: COUNT(*) } HAVING cantidad IN (1, 2) SELECT categoria, cantidad",
    'GROUP BY categoria HAVING categoria CONTAINS "L" OR NOT categoria IS NULL',
])
def test_grouping_global_aggregation_and_having_are_optional_valid_operations(processing):
    result = compile_source(single(processing))
    assert result.success, result.diagnostics


def test_shared_aliases_are_legal_between_sources_and_symbols_keep_their_identity():
    text = named("SELECT productos.codigo AS producto, inventario.codigo AS inventario_codigo, nombre")
    parser = FetchucciniParser(CommonTokenStream(FetchucciniLexer(InputStream(text))))
    checker = FetchucciniSemanticChecker()
    assert checker.check(parser.program()) == []
    assert checker.source_symbol_tables["productos"].contains("codigo")
    assert checker.source_symbol_tables["inventario"].contains("codigo")
    symbol = checker.symbol_table.lookup("inventario.codigo", 0, 0)
    assert symbol.name == "codigo" and symbol.source == "inventario"
    assert symbol.qualified_name == "inventario.codigo" and symbol.scope == "processing"
    assert checker.output_symbols["producto"].source_name == "productos.codigo"


def test_group_and_aggregate_symbols_form_the_post_group_scope():
    text = single("GROUP BY categoria AGGREGATE { cantidad: COUNT(*), total: SUM(precio) }")
    parser = FetchucciniParser(CommonTokenStream(FetchucciniLexer(InputStream(text))))
    checker = FetchucciniSemanticChecker()
    assert checker.check(parser.program()) == []
    assert list(checker.group_symbols) == ["categoria", "cantidad", "total"]
    assert checker.group_symbols["categoria"].origin == "GROUP BY"
    assert checker.group_symbols["total"].origin == "AGGREGATE"
    assert list(checker.output_symbols) == ["categoria", "cantidad", "total"]
    assert "precio" not in checker.output_symbols


@pytest.mark.parametrize("text", [
    source("a") + 'EXPORT AS JSON TO "a.json";',
    source("a") + 'FROM a FROM a EXPORT AS JSON TO "a.json";',
    single("FROM datos"),
    single("GROUP BY"), single("GROUP BY categoria GROUP BY codigo"),
    single("AGGREGATE {}"), single("AGGREGATE { total: COUNT() }"),
    single("AGGREGATE { total: COUNT(1) }"),
    single("AGGREGATE { total: AVG(MUL(precio, 2)) }"),
    single("DERIVE { total: SUM(precio) }"),
    single("GROUP BY UPPER(categoria)"),
    single("AGGREGATE { total: SUM(precio) } HAVING COUNT(*) > 1"),
    single("SELECT *"),
    named("SELECT productos.categoria.nombre"),
    named(join='JOIN inventario ON productos.codigo == "P01"'),
    named(join="JOIN inventario ON productos.codigo == inventario.codigo AND productos.precio == inventario.stock"),
    named("GROUP BY categoria DERIVE { copia: precio }"),
    source("a", 'codigo: text FROM ".codigo"')[:-2] + ' EXPORT AS JSON TO "a.json"; } FROM a EXPORT AS JSON TO "a.json";',
])
def test_syntax_rejects_out_of_order_nested_or_out_of_scope_constructions(text):
    result = compile_source(text)
    assert not result.success and result.phase == "syntax"


@pytest.mark.parametrize("code,filename", [
    ("S11", "S11_fuente_duplicada.wf"), ("S12", "S12_fuente_inexistente.wf"),
    ("S13", "S13_campo_ambiguo.wf"), ("S14", "S14_join_invalido.wf"),
    ("S15", "S15_agrupacion_invalida.wf"), ("S16", "S16_agregacion_invalida.wf"),
    ("S17", "S17_ambito_agrupado_invalido.wf"),
])
def test_new_semantic_fixtures_are_syntactically_valid_and_report_the_exact_code(code, filename):
    result = compile_file(ROOT / "tests" / "invalid" / filename)
    assert result.phase == "semantic" and result.plan is None
    assert [item.code for item in result.diagnostics] == [code]
    assert result.diagnostics[0].line > 0 and result.diagnostics[0].column >= 0


@pytest.mark.parametrize("text,code", [
    (named("SELECT codigo"), "S13"),
    (named("WHERE codigo == \"P01\""), "S13"),
    (named("DERIVE { copia: codigo }"), "S13"),
    (named("SELECT productos.ausente"), "S02"),
    (named("SELECT inexistente.codigo"), "S12"),
    (named(join=""), "S12"),
    (named(join="JOIN inventario ON codigo == inventario.codigo"), "S14"),
    (named(join="JOIN inventario ON productos.codigo == productos.codigo"), "S14"),
    (named(join="JOIN inventario ON productos.codigo > inventario.codigo"), "S14"),
    (named(right_type="NUMBER"), "S14"),
    (single("GROUP BY ausente"), "S15"),
    (single("GROUP BY categoria, categoria AS copia"), "S15"),
    (single("GROUP BY categoria AS dato, codigo AS dato"), "S15"),
    (single("AGGREGATE { total: SUM(*) }"), "S16"),
    (single("AGGREGATE { media: AVG(*) }"), "S16"),
    (single("AGGREGATE { total: SUM(categoria) }"), "S16"),
    (single("AGGREGATE { total: COUNT(*), copia: SUM(total) }"), "S16"),
    (single("HAVING precio > 1"), "S17"),
    (single("GROUP BY categoria SELECT precio"), "S17"),
    (single("GROUP BY categoria HAVING precio > 1"), "S17"),
    (single("GROUP BY categoria AGGREGATE { categoria: COUNT(*) }"), "S18"),
    (single("AGGREGATE { total: COUNT(*), total: COUNT(codigo) }"), "S18"),
    (single("GROUP BY categoria ORDER BY precio"), "S10"),
])
def test_sources_join_and_aggregation_errors_preserve_their_categories(text, code):
    result = compile_source(text)
    assert result.phase == "semantic", result.diagnostics
    assert code in {item.code for item in result.diagnostics}


def test_source_domain_errors_accumulate_independently_without_cross_source_alias_duplicates():
    text = (
        source("a", 'codigo: attr("") FROM "div["', "ftp://example.com/a")
        + source("b", 'codigo: regex("[") FROM ".codigo"', "file:///b")
        + 'FROM a JOIN b ON a.codigo == b.codigo EXPORT AS JSON TO "datos.json";'
    )
    result = compile_source(text)
    assert result.phase == "semantic"
    assert sorted(item.code for item in result.diagnostics) == ["S03", "S03", "S04", "S05", "S06"]


def test_source_field_duplicates_stay_local_and_keep_the_second_declaration_position():
    text = (source("a", 'codigo: text FROM ".a", codigo: text FROM ".b"')
            + source("b") + 'FROM a JOIN b ON a.codigo == b.codigo EXPORT AS JSON TO "datos.json";')
    result = compile_source(text)
    assert [item.code for item in result.diagnostics] == ["S01"]
    assert result.diagnostics[0].column == text.index('codigo: text FROM ".b"')


@pytest.mark.parametrize("count,valid", [(16, True), (17, False)])
def test_source_count_limit_is_semantic_and_includes_all_joined_sources(count, valid):
    text = "".join(source(f"s{index}") for index in range(count)) + "FROM s0 "
    text += " ".join(f"JOIN s{index} ON s0.codigo == s{index}.codigo" for index in range(1, count))
    text += ' EXPORT AS JSON TO "datos.json";'
    result = compile_source(text)
    assert result.success is valid
    if not valid:
        assert [item.code for item in result.diagnostics] == ["S12"]


def test_ambiguous_diagnostic_suggests_both_canonical_alternatives():
    result = compile_source(named("SELECT codigo"))
    message = result.diagnostics[0].message
    assert "productos.codigo" in message and "inventario.codigo" in message


def test_join_operator_and_aggregate_argument_diagnostics_point_to_their_tokens():
    text = named(join="JOIN inventario ON productos.codigo != inventario.codigo")
    error = compile_source(text).diagnostics[0]
    assert error.code == "S14" and error.column == text.index("!=")
    text = single("AGGREGATE { total: SUM(categoria) }")
    error = compile_source(text).diagnostics[0]
    assert error.code == "S16" and error.column == text.index("categoria)")


def test_group_key_defaults_and_select_defaults_use_the_simple_name():
    result = compile_source(named("GROUP BY productos.categoria"))
    assert result.success and result.plan.group_by[0].output_name == "categoria"
    selected = compile_source(named("SELECT productos.nombre"))
    assert selected.success and selected.plan.projection[0].output_name == "nombre"
    unqualified = compile_source(named("SELECT nombre"))
    assert unqualified.success and unqualified.plan.projection[0].source_name == "nombre"


def test_future_join_source_is_unavailable_until_its_own_join():
    text = (source("a") + source("b") + source("c")
            + "FROM a JOIN b ON c.codigo == b.codigo JOIN c ON a.codigo == c.codigo "
            + 'EXPORT AS JSON TO "datos.json";')
    result = compile_source(text)
    assert result.phase == "semantic" and [item.code for item in result.diagnostics] == ["S12"]


def test_repeated_join_source_is_rejected_and_canonical_ordering_remains_valid():
    repeated = compile_source(named(join="JOIN inventario ON productos.codigo == inventario.codigo JOIN inventario ON productos.codigo == inventario.codigo"))
    assert repeated.phase == "semantic" and {item.code for item in repeated.diagnostics} == {"S12"}
    ordered = compile_source(named("ORDER BY productos.precio DESC"))
    assert ordered.success and ordered.plan.order_by[0].field_name == "productos.precio"


def test_default_output_symbol_order_follows_from_and_join_instead_of_declaration_order():
    text = (source("b") + source("a") + "FROM a JOIN b ON a.codigo == b.codigo "
            + 'EXPORT AS JSON TO "datos.json";')
    parser = FetchucciniParser(CommonTokenStream(FetchucciniLexer(InputStream(text))))
    checker = FetchucciniSemanticChecker()
    assert checker.check(parser.program()) == []
    assert list(checker.output_symbols) == ["a.codigo", "b.codigo"]


def test_nested_sources_are_syntax_errors():
    text = ('SOURCE a { ' + source("b") + 'FETCH "https://example.com" EXTRACT { codigo: text FROM "h1" } } '
            + 'FROM a EXPORT AS JSON TO "datos.json";')
    assert compile_source(text).phase == "syntax"
