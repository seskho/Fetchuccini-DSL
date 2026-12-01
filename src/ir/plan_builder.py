"""Traduce el árbol sintáctico a nodos IR y conserva sus posiciones."""

from src.generated.FetchucciniParser import FetchucciniParser
from src.generated.FetchucciniParserVisitor import FetchucciniParserVisitor
from src.ir.models import (
    AndExpression, Comparison, ContainsExpression, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, Identifier, InExpression, IsNullExpression, NotExpression,
    NumberLiteral, OrderItem, OrExpression, ProjectionItem, StringLiteral,
)
from src.literals import decode_string
from src.processing_validation import parse_row_bound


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
        self.locations["plan"] = ctx.start
        self.locations["plan.source_url"] = ctx.fetchClause().url
        self.locations["plan.export_path"] = export.path
        self.locations["plan.export_format"] = export.format_().start
        if each:
            self.locations["plan.each_selector"] = each.selector
        if limit:
            self.locations["plan.limit"] = limit.limitValue
            if limit.offsetValue:
                self.locations["plan.offset"] = limit.offsetValue
        return ExecutionPlan(
            source_url=decode_string(ctx.fetchClause().url.text),
            each_selector=decode_string(each.selector.text) if each else None,
            fields=tuple(self._visit_at(field, f"plan.fields[{index}]") for index, field in enumerate(ctx.extractClause().fieldList().fieldDef())),
            filter_expression=self._visit_at(where.condition(), "plan.filter_expression") if where else None,
            export_format=export.format_().getText(),
            export_path=decode_string(export.path.text),
            derived_fields=tuple(self._visit_at(item, f"plan.derived_fields[{index}]") for index, item in enumerate(derive.deriveDef())) if derive else (),
            projection=tuple(self._visit_at(item, f"plan.projection[{index}]") for index, item in enumerate(select.selectItem())) if select else None,
            distinct=select.KW_DISTINCT() is not None if select else False,
            order_by=tuple(self._visit_at(item, f"plan.order_by[{index}]") for index, item in enumerate(order.orderItem())) if order else (),
            limit=self._row_bound(limit.limitValue) if limit else None,
            offset=self._row_bound(limit.offsetValue) if limit and limit.offsetValue else 0,
        )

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
        self.locations[self._path + ".source_name"] = ctx.field
        self.locations[self._path + ".output_name"] = ctx.alias if ctx.alias else ctx.field
        return ProjectionItem(ctx.field.text, ctx.alias.text if ctx.alias else ctx.field.text, ctx.start.line, ctx.start.column)

    def visitOrderItem(self, ctx):
        self.locations[self._path + ".field_name"] = ctx.field
        return OrderItem(ctx.field.text, "DESC" if ctx.KW_DESC() is not None else "ASC", ctx.start.line, ctx.start.column)

    def visitIdExpr(self, ctx):
        return Identifier(ctx.ID().getText())

    def visitNumberExpr(self, ctx):
        return NumberLiteral(float(ctx.NUMBER().getText()))

    def visitStringExpr(self, ctx):
        return StringLiteral(decode_string(ctx.STRING().getText()))


def build_plan(tree) -> ExecutionPlan:
    """Construye el plan estructural previo a la inferencia de tipos."""
    return PlanBuilder().visit(tree)
