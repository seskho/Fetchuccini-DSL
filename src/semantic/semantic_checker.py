"""Visitor semántico: extracción, ámbitos e inferencia compartida con FIR."""

from dataclasses import dataclass, replace
from typing import Dict, List, Optional

from src.domain_validation import (
    DomainValidationError, validate_attribute_name,
    validate_regex, validate_selector, validate_source_url,
)
from src.generated.FetchucciniParser import FetchucciniParser
from src.generated.FetchucciniParserVisitor import FetchucciniParserVisitor
from src.ir.plan_builder import PlanBuilder
from src.literals import decode_string
from src.output_paths import validate_export_path
from src.pagination_validation import parse_max_pages, validate_next_selector
from src.processing_validation import analyze_processing, parse_row_bound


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
    origin: str = "EXTRACT"
    source_name: Optional[str] = None
    qualified_name: Optional[str] = None
    source: Optional[str] = None
    scope: str = "processing"


class SymbolTable:
    """Tabla hash de alias, reutilizada y ampliada desde el Hito 1."""

    def __init__(self):
        self.symbols: Dict[str, Symbol] = {}

    def declare(
        self, name: str, extractor_type: str, line: int, column: int,
        declared_type: str = "AUTO", selector: Optional[str] = None,
        extractor_argument: Optional[str] = None,
        origin: str = "EXTRACT", source_name: Optional[str] = None,
    ) -> None:
        if name in self.symbols:
            raise SemanticError(f"El campo '{name}' ya fue definido en EXTRACT", line, column, "S01")
        self.symbols[name] = Symbol(
            name, extractor_type, line, column, declared_type, selector, extractor_argument,
            origin, source_name,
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
        self.output_symbols: Dict[str, Symbol] = {}
        self.source_symbol_tables: Dict[str, SymbolTable] = {}
        self.group_symbols: Dict[str, Symbol] = {}
        self.plan = None

    def reset(self):
        self.symbol_table.clear()
        self.errors.clear()
        self.output_symbols.clear()
        self.source_symbol_tables.clear()
        self.group_symbols.clear()
        self.plan = None

    def check(self, tree) -> List[SemanticError]:
        self.reset()
        query = tree.query() if isinstance(tree, FetchucciniParser.ProgramContext) else tree
        # Las reglas del Hito 2 siguen acumulando errores independientes.
        if query.sourceBlock():
            processing_table = self.symbol_table
            for source in query.sourceBlock():
                self.symbol_table = SymbolTable()
                self.visit(source.fetchClause())
                if source.paginateClause() is not None:
                    self.visit(source.paginateClause())
                if source.eachClause() is not None:
                    self.visit(source.eachClause())
                self.visit(source.extractClause())
                for alias, symbol in tuple(self.symbol_table.symbols.items()):
                    self.symbol_table.symbols[alias] = replace(
                        symbol, source=source.name.text, qualified_name=f"{source.name.text}.{alias}", scope="source",
                    )
                if source.name.text not in self.source_symbol_tables:
                    self.source_symbol_tables[source.name.text] = self.symbol_table
                    for alias, symbol in self.symbol_table.symbols.items():
                        processing_table.symbols[f"{source.name.text}.{alias}"] = replace(symbol, scope="processing")
            self.symbol_table = processing_table
        else:
            self.visit(query.fetchClause())
            if query.paginateClause() is not None:
                self.visit(query.paginateClause())
            if query.eachClause() is not None:
                self.visit(query.eachClause())
            self.visit(query.extractClause())
        self.visit(query.exportClause())
        if query.limitClause() is not None:
            self.visit(query.limitClause())
        builder = PlanBuilder()
        raw_plan = builder.visit(tree)
        analysis = analyze_processing(raw_plan, version=4)
        for issue in analysis.issues:
            token = self._location(builder.locations, issue.path)
            line = token.line if token is not None else issue.line
            column = token.column if token is not None else issue.column
            self.errors.append(SemanticError(str(issue), line, column, issue.code or "S08"))
        aggregate_types = getattr(analysis, "aggregate_types", {})
        grouped_types = getattr(analysis, "grouped_types", {})
        self.plan = replace(
            raw_plan,
            derived_fields=tuple(replace(item, inferred_type=analysis.derived_types.get(item.alias, "AUTO")) for item in raw_plan.derived_fields),
            aggregates=tuple(replace(item, inferred_type=aggregate_types.get(item.alias, "AUTO")) for item in raw_plan.aggregates),
        )
        for item in self.plan.derived_fields:
            if item.alias not in self.symbol_table.symbols and item.alias in analysis.derived_types:
                self.symbol_table.declare(
                    item.alias, "derived", item.line, item.column, item.inferred_type,
                    origin="DERIVE",
                )
        for item in self.plan.group_by:
            if item.output_name in grouped_types and item.output_name not in self.group_symbols:
                reference = item.source_reference
                source_name = f"{reference.source}.{reference.name}" if hasattr(reference, "source") else reference.name
                self.group_symbols[item.output_name] = Symbol(
                    item.output_name, "group", item.line, item.column, grouped_types[item.output_name],
                    origin="GROUP BY", source_name=source_name, scope="grouped",
                )
        for item in self.plan.aggregates:
            if item.alias in aggregate_types and item.alias not in self.group_symbols:
                self.group_symbols[item.alias] = Symbol(
                    item.alias, "aggregate", item.line, item.column, aggregate_types[item.alias],
                    origin="AGGREGATE", scope="grouped",
                )
        if self.plan.projection is None:
            symbols = self.group_symbols if self.plan.group_by or self.plan.aggregates else self.symbol_table.symbols
            self.output_symbols.update((name, symbols[name]) for name in analysis.output_types if name in symbols)
        else:
            for item in self.plan.projection:
                if item.output_name in analysis.output_types and item.output_name not in self.output_symbols:
                    self.output_symbols[item.output_name] = Symbol(
                        item.output_name, "projection", item.line, item.column,
                        analysis.output_types[item.output_name], origin="SELECT", source_name=item.source_name,
                    )
        return self.errors

    @staticmethod
    def _location(locations, path):
        while path:
            if path in locations:
                return locations[path]
            path = path.rsplit(".", 1)[0] if "." in path else ""
        return None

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

    def visitLimitClause(self, ctx):
        for token in (ctx.limitValue, ctx.offsetValue):
            if token is not None:
                try:
                    parse_row_bound(token.text)
                except DomainValidationError as error:
                    self._error("S09", str(error), token)

    def visitPaginateClause(self, ctx):
        source = ctx.parentCtx.name.text if isinstance(ctx.parentCtx, FetchucciniParser.SourceBlockContext) else None
        prefix = f"Fuente '{source}': " if source else ""
        try:
            validate_next_selector(decode_string(ctx.selector.text))
        except DomainValidationError as error:
            self._error("S20", prefix + str(error), ctx.selector)
        try:
            parse_max_pages(ctx.maxPages.text)
        except DomainValidationError as error:
            self._error("S20", prefix + str(error), ctx.maxPages)

    def visitExportClause(self, ctx):
        try:
            validate_export_path(decode_string(ctx.path.text), ctx.format_().getText())
        except ValueError as error:
            self._error("S07", str(error), ctx.path)
        return self.visitChildren(ctx)
