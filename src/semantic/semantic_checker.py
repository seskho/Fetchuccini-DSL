"""Visitor semántico de Fetchuccini: tabla de símbolos y reglas S01-S08."""

from dataclasses import dataclass
from typing import Dict, List, Optional

from src.domain_validation import (
    DomainValidationError, validate_attribute_name, validate_comparison,
    validate_number_literal, validate_regex, validate_selector, validate_source_url,
)
from src.generated.FetchucciniParser import FetchucciniParser
from src.generated.FetchucciniParserVisitor import FetchucciniParserVisitor
from src.literals import decode_string
from src.output_paths import validate_export_path


class SemanticError(Exception):
    """Error con código estable, fase y posición (columna desde cero de ANTLR)."""

    phase = "semantic"

    def __init__(self, message: str, line: int, column: int, code: str = "S01"):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column
        self.code = code

    def __str__(self) -> str:
        return (
            f"[{self.code}] Error semántico en línea {self.line}, "
            f"columna {self.column}: {self.message}"
        )


@dataclass
class Symbol:
    """Entrada de un alias; conserva los argumentos posicionales del Hito 1."""

    name: str
    extractor_type: str
    line: int
    column: int
    declared_type: str = "AUTO"
    selector: Optional[str] = None
    extractor_argument: Optional[str] = None


class SymbolTable:
    """Tabla hash de alias, reutilizada y ampliada desde el Hito 1."""

    def __init__(self):
        self.symbols: Dict[str, Symbol] = {}

    def declare(
        self, name: str, extractor_type: str, line: int, column: int,
        declared_type: str = "AUTO", selector: Optional[str] = None,
        extractor_argument: Optional[str] = None,
    ) -> None:
        if name in self.symbols:
            raise SemanticError(f"El campo '{name}' ya fue definido en EXTRACT", line, column, "S01")
        self.symbols[name] = Symbol(
            name, extractor_type, line, column, declared_type, selector, extractor_argument,
        )

    def lookup(self, name: str, line: int, column: int) -> Symbol:
        if name not in self.symbols:
            raise SemanticError(f"El campo '{name}' no existe en EXTRACT", line, column, "S02")
        return self.symbols[name]

    def contains(self, name: str) -> bool:
        return name in self.symbols

    def names(self) -> List[str]:
        return sorted(self.symbols)

    def clear(self) -> None:
        self.symbols.clear()


class FetchucciniSemanticChecker(FetchucciniParserVisitor):
    """Acumula errores independientes antes de permitir la construcción del plan."""

    def __init__(self):
        super().__init__()
        self.symbol_table = SymbolTable()
        self.errors: List[SemanticError] = []
        self._in_where = False

    def reset(self):
        self.symbol_table.clear()
        self.errors.clear()
        self._in_where = False

    def check(self, tree) -> List[SemanticError]:
        self.reset()
        self.visit(tree)
        return self.errors

    def _error(self, code, message, token):
        self.errors.append(SemanticError(message, token.line, token.column, code))

    def _validate_selector(self, token, description):
        try:
            validate_selector(decode_string(token.text))
        except DomainValidationError as error:
            self._error("S04", f"El selector CSS {description} no es válido: {error}", token)

    def visitFetchClause(self, ctx):
        try:
            validate_source_url(decode_string(ctx.url.text))
        except ValueError as error:
            self._error("S03", str(error), ctx.url)
        return self.visitChildren(ctx)

    def visitEachClause(self, ctx):
        self._validate_selector(ctx.selector, "de EACH")
        return self.visitChildren(ctx)

    def visitFieldDef(self, ctx):
        extractor = ctx.extractor()
        extractor_type = extractor.start.text
        argument = None
        if isinstance(extractor, FetchucciniParser.AttrExtractorContext):
            argument = decode_string(extractor.attrName.text).strip()
            try:
                validate_attribute_name(argument)
            except DomainValidationError:
                self._error("S06", f"El nombre de atributo del campo '{ctx.alias.text}' está vacío", extractor.attrName)
        elif isinstance(extractor, FetchucciniParser.RegexExtractorContext):
            argument = decode_string(extractor.pattern.text)
            try:
                validate_regex(argument)
            except DomainValidationError as error:
                self._error("S05", f"La expresión regular del campo '{ctx.alias.text}' no es válida: {error}", extractor.pattern)
        annotation = ctx.typeAnnotation()
        declared_type = annotation.stop.text if annotation else "AUTO"
        try:
            self.symbol_table.declare(
                ctx.alias.text, extractor_type, ctx.alias.line, ctx.alias.column,
                declared_type, decode_string(ctx.selector.text), argument,
            )
        except SemanticError as error:
            self.errors.append(error)
        self._validate_selector(ctx.selector, f"del campo '{ctx.alias.text}'")
        return self.visitChildren(ctx)

    def visitWhereClause(self, ctx):
        self._in_where = True
        result = self.visitChildren(ctx)
        self._in_where = False
        return result

    def visitIdExpr(self, ctx):
        if self._in_where:
            token = ctx.ID().getSymbol()
            try:
                self.symbol_table.lookup(token.text, token.line, token.column)
            except SemanticError as error:
                self.errors.append(error)
        return self.visitChildren(ctx)

    def _expression_type(self, ctx):
        if isinstance(ctx, FetchucciniParser.IdExprContext):
            symbol = self.symbol_table.symbols.get(ctx.ID().getText())
            return symbol.declared_type if symbol else None
        if isinstance(ctx, FetchucciniParser.NumberExprContext):
            return "NUMBER"
        return "STRING"

    def visitNumberExpr(self, ctx):
        try:
            validate_number_literal(float(ctx.NUMBER().getText()))
        except DomainValidationError as error:
            self._error("S08", str(error), ctx.start)
        return self.visitChildren(ctx)

    def visitComparison(self, ctx):
        self.visitChildren(ctx)
        left_type = self._expression_type(ctx.left)
        right_type = self._expression_type(ctx.right)
        if left_type is None or right_type is None:
            return None  # S02 ya describe el identificador; evita errores derivados.
        operator = ctx.relOp().getText()
        def string_literal(expression):
            if isinstance(expression, FetchucciniParser.StringExprContext):
                return decode_string(expression.STRING().getText())
            return None
        try:
            validate_comparison(
                operator, left_type, right_type,
                string_literal(ctx.left), string_literal(ctx.right),
            )
        except DomainValidationError as error:
            self._error("S08", str(error), ctx.relOp().start)
        return None

    def visitExportClause(self, ctx):
        try:
            validate_export_path(decode_string(ctx.path.text), ctx.format_().getText())
        except ValueError as error:
            self._error("S07", str(error), ctx.path)
        return self.visitChildren(ctx)
