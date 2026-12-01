"""Traduce el árbol sintáctico a nodos IR y conserva sus posiciones."""

from src.generated.FetchucciniParser import FetchucciniParser
from src.generated.FetchucciniParserVisitor import FetchucciniParserVisitor
from src.ir.models import (
    AggregateCall, AggregateFieldPlan, AndExpression, Comparison, ContainsExpression, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, Identifier, InExpression, IsNullExpression, NotExpression,
    GroupKeyPlan, JoinPlan, NumberLiteral, OrderItem, OrExpression, PaginationPlan, ProjectionItem,
    QualifiedIdentifier, SourcePlan, StringLiteral,
)
from src.literals import decode_string
from src.processing_validation import parse_row_bound
from src.pagination_validation import parse_max_pages


class PlanBuilder(FetchucciniParserVisitor):
    def __init__(self):
        super().__init__()
        self.locations = {}
        self._path = "plan"

    def _visit_at(self, ctx, path):
        previous = self._path
        self._path = path
        try:
            self.locations[path] = ctx.start
            return self.visit(ctx)
        finally:
            self._path = previous

    def visitProgram(self, ctx):
        return self.visit(ctx.query())

    def visitQuery(self, ctx):
        each = ctx.eachClause()
        where = ctx.whereClause()
        export = ctx.exportClause()
        derive = ctx.deriveClause()
        select = ctx.selectClause()
        order = ctx.orderByClause()
        limit = ctx.limitClause()
        fetch = ctx.fetchClause()
        extract = ctx.extractClause()
        group = ctx.groupByClause()
        aggregate = ctx.aggregateClause()
        having = ctx.havingClause()
        self.locations["plan"] = ctx.start
        if fetch:
            self.locations["plan.source_url"] = fetch.url
        if ctx.fromClause():
            self.locations["plan.base_source"] = ctx.fromClause().name
        self.locations["plan.export_path"] = export.path
        self.locations["plan.export_format"] = export.format_().start
        if each:
            self.locations["plan.each_selector"] = each.selector
        if limit:
            self.locations["plan.limit"] = limit.limitValue
            if limit.offsetValue:
                self.locations["plan.offset"] = limit.offsetValue
        return ExecutionPlan(
            source_url=decode_string(fetch.url.text) if fetch else None,
            each_selector=decode_string(each.selector.text) if each else None,
            fields=tuple(self._visit_at(field, f"plan.fields[{index}]") for index, field in enumerate(extract.fieldList().fieldDef())) if extract else (),
            filter_expression=self._visit_at(where.condition(), "plan.filter_expression") if where else None,
            export_format=export.format_().getText(),
            export_path=decode_string(export.path.text),
            derived_fields=tuple(self._visit_at(item, f"plan.derived_fields[{index}]") for index, item in enumerate(derive.deriveDef())) if derive else (),
            projection=tuple(self._visit_at(item, f"plan.projection[{index}]") for index, item in enumerate(select.selectItem())) if select else None,
            distinct=select.KW_DISTINCT() is not None if select else False,
            order_by=tuple(self._visit_at(item, f"plan.order_by[{index}]") for index, item in enumerate(order.orderItem())) if order else (),
            limit=self._row_bound(limit.limitValue) if limit else None,
            offset=self._row_bound(limit.offsetValue) if limit and limit.offsetValue else 0,
            sources=tuple(self._visit_at(source, f"plan.sources[{index}]") for index, source in enumerate(ctx.sourceBlock())),
            base_source=ctx.fromClause().name.text if ctx.fromClause() else None,
            joins=tuple(self._visit_at(join, f"plan.joins[{index}]") for index, join in enumerate(ctx.joinClause())),
            group_by=tuple(self._visit_at(item, f"plan.group_by[{index}]") for index, item in enumerate(group.groupItem())) if group else (),
            aggregates=tuple(self._visit_at(item, f"plan.aggregates[{index}]") for index, item in enumerate(aggregate.aggregateDef())) if aggregate else (),
            having_expression=self._visit_at(having.condition(), "plan.having_expression") if having else None,
            pagination=self._visit_at(ctx.paginateClause(), "plan.pagination") if ctx.paginateClause() else None,
        )

    def visitSourceBlock(self, ctx):
        fetch = ctx.fetchClause()
        each = ctx.eachClause()
        self.locations[self._path + ".name"] = ctx.name
        self.locations[self._path + ".source_url"] = fetch.url
        if each:
            self.locations[self._path + ".each_selector"] = each.selector
        return SourcePlan(
            ctx.name.text, decode_string(fetch.url.text), decode_string(each.selector.text) if each else None,
            tuple(self._visit_at(field, f"{self._path}.fields[{index}]") for index, field in enumerate(ctx.extractClause().fieldList().fieldDef())),
            ctx.name.line, ctx.name.column,
            pagination=self._visit_at(ctx.paginateClause(), self._path + ".pagination") if ctx.paginateClause() else None,
        )

    def visitPaginateClause(self, ctx):
        self.locations[self._path + ".next_selector"] = ctx.selector
        self.locations[self._path + ".max_pages"] = ctx.maxPages
        try:
            maximum = parse_max_pages(ctx.maxPages.text)
        except ValueError:
            maximum = 1  # El Visitor registra S20 y no permite ejecutar este plan.
        return PaginationPlan(decode_string(ctx.selector.text), maximum, ctx.start.line, ctx.start.column)

    def visitJoinClause(self, ctx):
        self.locations[self._path + ".source_name"] = ctx.sourceName
        self.locations[self._path + ".operator"] = ctx.relOp().start
        return JoinPlan(
            "LEFT" if ctx.joinType().KW_LEFT() is not None else "INNER", ctx.sourceName.text,
            self._visit_at(ctx.left, self._path + ".left_key"),
            self._visit_at(ctx.right, self._path + ".right_key"),
            ctx.start.line, ctx.start.column, ctx.relOp().getText(),
        )

    def visitFieldReference(self, ctx):
        identifiers = ctx.ID()
        self.locations[self._path + ".name"] = identifiers[-1].getSymbol()
        if len(identifiers) == 2:
            self.locations[self._path + ".source"] = identifiers[0].getSymbol()
            return QualifiedIdentifier(identifiers[0].getText(), identifiers[1].getText())
        return Identifier(identifiers[0].getText())

    @staticmethod
    def _row_bound(token):
        try:
            return parse_row_bound(token.text)
        except ValueError:
            # El Visitor ya registra S09; el plan inválido nunca llegará al runtime.
            return 0

    def visitFieldDef(self, ctx):
        extractor = ctx.extractor()
        argument = None
        if isinstance(extractor, FetchucciniParser.AttrExtractorContext):
            argument = decode_string(extractor.attrName.text).strip()
        elif isinstance(extractor, FetchucciniParser.RegexExtractorContext):
            argument = decode_string(extractor.pattern.text)
        annotation = ctx.typeAnnotation()
        return FieldPlan(
            alias=ctx.alias.text,
            extractor_type=extractor.start.text,
            selector=decode_string(ctx.selector.text),
            extractor_argument=argument,
            declared_type=annotation.stop.text if annotation else "AUTO",
            line=ctx.alias.line,
            column=ctx.alias.column,
        )

    def visitCondition(self, ctx):
        children = ctx.conditionAnd()
        if len(children) == 1:
            return self.visit(children[0])
        operands = tuple(self._visit_at(child, f"{self._path}.operands[{index}]") for index, child in enumerate(children))
        return operands[0] if len(operands) == 1 else OrExpression(operands)

    def visitConditionAnd(self, ctx):
        children = ctx.conditionNot()
        if len(children) == 1:
            return self.visit(children[0])
        operands = tuple(self._visit_at(child, f"{self._path}.operands[{index}]") for index, child in enumerate(children))
        return operands[0] if len(operands) == 1 else AndExpression(operands)

    def visitConditionNot(self, ctx):
        if ctx.OP_NOT() is not None:
            self.locations[self._path] = ctx.OP_NOT().getSymbol()
            return NotExpression(self._visit_at(ctx.conditionNot(), self._path + ".operand"))
        return self.visit(ctx.conditionPrimary())

    def visitConditionPrimary(self, ctx):
        for child in (ctx.condition(), ctx.comparison(), ctx.inPredicate(), ctx.containsPredicate(), ctx.nullPredicate()):
            if child is not None:
                return self.visit(child)

    def visitComparison(self, ctx):
        self.locations[self._path] = ctx.relOp().start
        return Comparison(
            left=self._visit_at(ctx.left, self._path + ".left"), operator=ctx.relOp().getText(),
            right=self._visit_at(ctx.right, self._path + ".right"), line=ctx.start.line, column=ctx.start.column,
        )

    def visitInPredicate(self, ctx):
        token = ctx.OP_IN().getSymbol()
        self.locations[self._path] = token
        return InExpression(
            self._visit_at(ctx.operand, self._path + ".operand"),
            tuple(self._visit_at(value, f"{self._path}.values[{index}]") for index, value in enumerate(ctx.inLiteral())),
            ctx.start.line, ctx.start.column,
        )

    def visitInLiteral(self, ctx):
        return NumberLiteral(float(ctx.NUMBER().getText())) if ctx.NUMBER() is not None else StringLiteral(decode_string(ctx.STRING().getText()))

    def visitContainsPredicate(self, ctx):
        self.locations[self._path] = ctx.OP_CONTAINS().getSymbol()
        return ContainsExpression(
            self._visit_at(ctx.left, self._path + ".left"),
            self._visit_at(ctx.right, self._path + ".right"),
            ctx.start.line, ctx.start.column,
        )

    def visitNullPredicate(self, ctx):
        self.locations[self._path] = ctx.KW_IS().getSymbol()
        return IsNullExpression(
            self._visit_at(ctx.operand, self._path + ".operand"), ctx.OP_NOT() is not None,
            ctx.start.line, ctx.start.column,
        )

    def visitDeriveDef(self, ctx):
        self.locations[self._path + ".alias"] = ctx.alias
        return DerivedFieldPlan(
            ctx.alias.text, self._visit_at(ctx.valueExpression(), self._path + ".expression"),
            "AUTO", ctx.alias.line, ctx.alias.column,
        )

    def visitValueExpression(self, ctx):
        return self.visit(ctx.expression() if ctx.expression() is not None else ctx.functionCall())

    def visitFunctionCall(self, ctx):
        self.locations[self._path] = ctx.functionName().start
        return FunctionCall(
            ctx.functionName().getText(),
            tuple(self._visit_at(argument, f"{self._path}.arguments[{index}]") for index, argument in enumerate(ctx.valueExpression())),
            ctx.start.line, ctx.start.column,
        )

    def visitSelectItem(self, ctx):
        self.locations[self._path + ".source_name"] = ctx.field.start
        self.locations[self._path + ".output_name"] = ctx.alias if ctx.alias else ctx.field.stop
        return ProjectionItem(ctx.field.getText(), ctx.alias.text if ctx.alias else ctx.field.ID()[-1].getText(), ctx.start.line, ctx.start.column)

    def visitOrderItem(self, ctx):
        self.locations[self._path + ".field_name"] = ctx.field.start
        return OrderItem(ctx.field.getText(), "DESC" if ctx.KW_DESC() is not None else "ASC", ctx.start.line, ctx.start.column)

    def visitGroupItem(self, ctx):
        self.locations[self._path + ".output_name"] = ctx.alias if ctx.alias else ctx.field.stop
        return GroupKeyPlan(
            self._visit_at(ctx.field, self._path + ".source_reference"),
            ctx.alias.text if ctx.alias else ctx.field.ID()[-1].getText(), ctx.start.line, ctx.start.column,
        )

    def visitAggregateDef(self, ctx):
        self.locations[self._path + ".alias"] = ctx.alias
        return AggregateFieldPlan(
            ctx.alias.text, self._visit_at(ctx.aggregateCall(), self._path + ".call"),
            "AUTO", ctx.alias.line, ctx.alias.column,
        )

    def visitAggregateCall(self, ctx):
        argument = ctx.aggregateArgument()
        self.locations[self._path + ".function_name"] = ctx.aggregateName().start
        if argument.STAR() is not None:
            self.locations[self._path + ".count_all"] = argument.STAR().getSymbol()
            self.locations[self._path + ".argument"] = argument.STAR().getSymbol()
            reference = None
        else:
            reference = self._visit_at(argument.fieldReference(), self._path + ".argument")
        return AggregateCall(ctx.aggregateName().getText(), reference, argument.STAR() is not None, ctx.start.line, ctx.start.column)

    def visitIdExpr(self, ctx):
        return self.visit(ctx.fieldReference())

    def visitNumberExpr(self, ctx):
        return NumberLiteral(float(ctx.NUMBER().getText()))

    def visitStringExpr(self, ctx):
        return StringLiteral(decode_string(ctx.STRING().getText()))


def build_plan(tree) -> ExecutionPlan:
    """Construye el plan estructural previo a la inferencia de tipos."""
    return PlanBuilder().visit(tree)
