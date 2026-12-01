# Generated from FetchucciniParser.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .FetchucciniParser import FetchucciniParser
else:
    from FetchucciniParser import FetchucciniParser

# This class defines a complete generic visitor for a parse tree produced by FetchucciniParser.

class FetchucciniParserVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by FetchucciniParser#program.
    def visitProgram(self, ctx:FetchucciniParser.ProgramContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#query.
    def visitQuery(self, ctx:FetchucciniParser.QueryContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#sourceBlock.
    def visitSourceBlock(self, ctx:FetchucciniParser.SourceBlockContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#paginateClause.
    def visitPaginateClause(self, ctx:FetchucciniParser.PaginateClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#fromClause.
    def visitFromClause(self, ctx:FetchucciniParser.FromClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#joinClause.
    def visitJoinClause(self, ctx:FetchucciniParser.JoinClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#joinType.
    def visitJoinType(self, ctx:FetchucciniParser.JoinTypeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#fieldReference.
    def visitFieldReference(self, ctx:FetchucciniParser.FieldReferenceContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#fetchClause.
    def visitFetchClause(self, ctx:FetchucciniParser.FetchClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#eachClause.
    def visitEachClause(self, ctx:FetchucciniParser.EachClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#extractClause.
    def visitExtractClause(self, ctx:FetchucciniParser.ExtractClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#fieldList.
    def visitFieldList(self, ctx:FetchucciniParser.FieldListContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#fieldDef.
    def visitFieldDef(self, ctx:FetchucciniParser.FieldDefContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#typeAnnotation.
    def visitTypeAnnotation(self, ctx:FetchucciniParser.TypeAnnotationContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#TextExtractor.
    def visitTextExtractor(self, ctx:FetchucciniParser.TextExtractorContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#AttrExtractor.
    def visitAttrExtractor(self, ctx:FetchucciniParser.AttrExtractorContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#RegexExtractor.
    def visitRegexExtractor(self, ctx:FetchucciniParser.RegexExtractorContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#deriveClause.
    def visitDeriveClause(self, ctx:FetchucciniParser.DeriveClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#deriveDef.
    def visitDeriveDef(self, ctx:FetchucciniParser.DeriveDefContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#valueExpression.
    def visitValueExpression(self, ctx:FetchucciniParser.ValueExpressionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#functionCall.
    def visitFunctionCall(self, ctx:FetchucciniParser.FunctionCallContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#functionName.
    def visitFunctionName(self, ctx:FetchucciniParser.FunctionNameContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#whereClause.
    def visitWhereClause(self, ctx:FetchucciniParser.WhereClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#condition.
    def visitCondition(self, ctx:FetchucciniParser.ConditionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#conditionAnd.
    def visitConditionAnd(self, ctx:FetchucciniParser.ConditionAndContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#conditionNot.
    def visitConditionNot(self, ctx:FetchucciniParser.ConditionNotContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#conditionPrimary.
    def visitConditionPrimary(self, ctx:FetchucciniParser.ConditionPrimaryContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#inPredicate.
    def visitInPredicate(self, ctx:FetchucciniParser.InPredicateContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#inLiteral.
    def visitInLiteral(self, ctx:FetchucciniParser.InLiteralContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#containsPredicate.
    def visitContainsPredicate(self, ctx:FetchucciniParser.ContainsPredicateContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#nullPredicate.
    def visitNullPredicate(self, ctx:FetchucciniParser.NullPredicateContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#comparison.
    def visitComparison(self, ctx:FetchucciniParser.ComparisonContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#relOp.
    def visitRelOp(self, ctx:FetchucciniParser.RelOpContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#IdExpr.
    def visitIdExpr(self, ctx:FetchucciniParser.IdExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#NumberExpr.
    def visitNumberExpr(self, ctx:FetchucciniParser.NumberExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#StringExpr.
    def visitStringExpr(self, ctx:FetchucciniParser.StringExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#selectClause.
    def visitSelectClause(self, ctx:FetchucciniParser.SelectClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#selectItem.
    def visitSelectItem(self, ctx:FetchucciniParser.SelectItemContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#orderByClause.
    def visitOrderByClause(self, ctx:FetchucciniParser.OrderByClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#orderItem.
    def visitOrderItem(self, ctx:FetchucciniParser.OrderItemContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#groupByClause.
    def visitGroupByClause(self, ctx:FetchucciniParser.GroupByClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#groupItem.
    def visitGroupItem(self, ctx:FetchucciniParser.GroupItemContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#aggregateClause.
    def visitAggregateClause(self, ctx:FetchucciniParser.AggregateClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#aggregateDef.
    def visitAggregateDef(self, ctx:FetchucciniParser.AggregateDefContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#aggregateCall.
    def visitAggregateCall(self, ctx:FetchucciniParser.AggregateCallContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#aggregateName.
    def visitAggregateName(self, ctx:FetchucciniParser.AggregateNameContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#aggregateArgument.
    def visitAggregateArgument(self, ctx:FetchucciniParser.AggregateArgumentContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#havingClause.
    def visitHavingClause(self, ctx:FetchucciniParser.HavingClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#limitClause.
    def visitLimitClause(self, ctx:FetchucciniParser.LimitClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#exportClause.
    def visitExportClause(self, ctx:FetchucciniParser.ExportClauseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FetchucciniParser#format.
    def visitFormat(self, ctx:FetchucciniParser.FormatContext):
        return self.visitChildren(ctx)



del FetchucciniParser