# Generated from FetchucciniParser.g4 by ANTLR 4.13.2
# encoding: utf-8
from antlr4 import *
from io import StringIO
import sys
if sys.version_info[1] > 5:
	from typing import TextIO
else:
	from typing.io import TextIO

def serializedATN():
    return [
        4,1,63,286,2,0,7,0,2,1,7,1,2,2,7,2,2,3,7,3,2,4,7,4,2,5,7,5,2,6,7,
        6,2,7,7,7,2,8,7,8,2,9,7,9,2,10,7,10,2,11,7,11,2,12,7,12,2,13,7,13,
        2,14,7,14,2,15,7,15,2,16,7,16,2,17,7,17,2,18,7,18,2,19,7,19,2,20,
        7,20,2,21,7,21,2,22,7,22,2,23,7,23,2,24,7,24,2,25,7,25,2,26,7,26,
        2,27,7,27,2,28,7,28,2,29,7,29,2,30,7,30,2,31,7,31,2,32,7,32,1,0,
        1,0,1,0,1,1,1,1,3,1,72,8,1,1,1,1,1,3,1,76,8,1,1,1,3,1,79,8,1,1,1,
        3,1,82,8,1,1,1,3,1,85,8,1,1,1,3,1,88,8,1,1,1,1,1,1,2,1,2,1,2,1,3,
        1,3,1,3,1,4,1,4,1,4,1,4,1,4,1,5,1,5,1,5,5,5,106,8,5,10,5,12,5,109,
        9,5,1,6,1,6,1,6,1,6,1,6,1,6,3,6,117,8,6,1,7,1,7,1,7,1,8,1,8,1,8,
        1,8,1,8,1,8,1,8,1,8,1,8,3,8,131,8,8,1,9,1,9,1,9,1,9,1,9,5,9,138,
        8,9,10,9,12,9,141,9,9,1,9,1,9,1,10,1,10,1,10,1,10,1,11,1,11,3,11,
        151,8,11,1,12,1,12,1,12,1,12,1,12,5,12,158,8,12,10,12,12,12,161,
        9,12,3,12,163,8,12,1,12,1,12,1,13,1,13,1,14,1,14,1,14,1,15,1,15,
        1,15,5,15,175,8,15,10,15,12,15,178,9,15,1,16,1,16,1,16,5,16,183,
        8,16,10,16,12,16,186,9,16,1,17,1,17,1,17,3,17,191,8,17,1,18,1,18,
        1,18,1,18,1,18,1,18,1,18,1,18,3,18,201,8,18,1,19,1,19,1,19,1,19,
        1,19,1,19,5,19,209,8,19,10,19,12,19,212,9,19,1,19,1,19,1,20,1,20,
        1,21,1,21,1,21,1,21,1,22,1,22,1,22,3,22,225,8,22,1,22,1,22,1,23,
        1,23,1,23,1,23,1,24,1,24,1,25,1,25,1,25,3,25,238,8,25,1,26,1,26,
        3,26,242,8,26,1,26,1,26,1,26,5,26,247,8,26,10,26,12,26,250,9,26,
        1,27,1,27,1,27,3,27,255,8,27,1,28,1,28,1,28,1,28,1,28,5,28,262,8,
        28,10,28,12,28,265,9,28,1,29,1,29,3,29,269,8,29,1,30,1,30,1,30,1,
        30,3,30,275,8,30,1,31,1,31,1,31,1,31,1,31,1,31,1,31,1,32,1,32,1,
        32,0,0,33,0,2,4,6,8,10,12,14,16,18,20,22,24,26,28,30,32,34,36,38,
        40,42,44,46,48,50,52,54,56,58,60,62,64,0,6,1,0,14,15,1,0,27,40,1,
        0,60,61,1,0,46,51,1,0,21,22,1,0,9,10,283,0,66,1,0,0,0,2,69,1,0,0,
        0,4,91,1,0,0,0,6,94,1,0,0,0,8,97,1,0,0,0,10,102,1,0,0,0,12,110,1,
        0,0,0,14,118,1,0,0,0,16,130,1,0,0,0,18,132,1,0,0,0,20,144,1,0,0,
        0,22,150,1,0,0,0,24,152,1,0,0,0,26,166,1,0,0,0,28,168,1,0,0,0,30,
        171,1,0,0,0,32,179,1,0,0,0,34,190,1,0,0,0,36,200,1,0,0,0,38,202,
        1,0,0,0,40,215,1,0,0,0,42,217,1,0,0,0,44,221,1,0,0,0,46,228,1,0,
        0,0,48,232,1,0,0,0,50,237,1,0,0,0,52,239,1,0,0,0,54,251,1,0,0,0,
        56,256,1,0,0,0,58,266,1,0,0,0,60,270,1,0,0,0,62,276,1,0,0,0,64,283,
        1,0,0,0,66,67,3,2,1,0,67,68,5,0,0,1,68,1,1,0,0,0,69,71,3,4,2,0,70,
        72,3,6,3,0,71,70,1,0,0,0,71,72,1,0,0,0,72,73,1,0,0,0,73,75,3,8,4,
        0,74,76,3,18,9,0,75,74,1,0,0,0,75,76,1,0,0,0,76,78,1,0,0,0,77,79,
        3,28,14,0,78,77,1,0,0,0,78,79,1,0,0,0,79,81,1,0,0,0,80,82,3,52,26,
        0,81,80,1,0,0,0,81,82,1,0,0,0,82,84,1,0,0,0,83,85,3,56,28,0,84,83,
        1,0,0,0,84,85,1,0,0,0,85,87,1,0,0,0,86,88,3,60,30,0,87,86,1,0,0,
        0,87,88,1,0,0,0,88,89,1,0,0,0,89,90,3,62,31,0,90,3,1,0,0,0,91,92,
        5,1,0,0,92,93,5,61,0,0,93,5,1,0,0,0,94,95,5,2,0,0,95,96,5,61,0,0,
        96,7,1,0,0,0,97,98,5,3,0,0,98,99,5,52,0,0,99,100,3,10,5,0,100,101,
        5,53,0,0,101,9,1,0,0,0,102,107,3,12,6,0,103,104,5,57,0,0,104,106,
        3,12,6,0,105,103,1,0,0,0,106,109,1,0,0,0,107,105,1,0,0,0,107,108,
        1,0,0,0,108,11,1,0,0,0,109,107,1,0,0,0,110,111,5,59,0,0,111,112,
        5,56,0,0,112,113,3,16,8,0,113,114,5,4,0,0,114,116,5,61,0,0,115,117,
        3,14,7,0,116,115,1,0,0,0,116,117,1,0,0,0,117,13,1,0,0,0,118,119,
        5,7,0,0,119,120,7,0,0,0,120,15,1,0,0,0,121,131,5,11,0,0,122,123,
        5,12,0,0,123,124,5,54,0,0,124,125,5,61,0,0,125,131,5,55,0,0,126,
        127,5,13,0,0,127,128,5,54,0,0,128,129,5,61,0,0,129,131,5,55,0,0,
        130,121,1,0,0,0,130,122,1,0,0,0,130,126,1,0,0,0,131,17,1,0,0,0,132,
        133,5,16,0,0,133,134,5,52,0,0,134,139,3,20,10,0,135,136,5,57,0,0,
        136,138,3,20,10,0,137,135,1,0,0,0,138,141,1,0,0,0,139,137,1,0,0,
        0,139,140,1,0,0,0,140,142,1,0,0,0,141,139,1,0,0,0,142,143,5,53,0,
        0,143,19,1,0,0,0,144,145,5,59,0,0,145,146,5,56,0,0,146,147,3,22,
        11,0,147,21,1,0,0,0,148,151,3,50,25,0,149,151,3,24,12,0,150,148,
        1,0,0,0,150,149,1,0,0,0,151,23,1,0,0,0,152,153,3,26,13,0,153,162,
        5,54,0,0,154,159,3,22,11,0,155,156,5,57,0,0,156,158,3,22,11,0,157,
        155,1,0,0,0,158,161,1,0,0,0,159,157,1,0,0,0,159,160,1,0,0,0,160,
        163,1,0,0,0,161,159,1,0,0,0,162,154,1,0,0,0,162,163,1,0,0,0,163,
        164,1,0,0,0,164,165,5,55,0,0,165,25,1,0,0,0,166,167,7,1,0,0,167,
        27,1,0,0,0,168,169,5,5,0,0,169,170,3,30,15,0,170,29,1,0,0,0,171,
        176,3,32,16,0,172,173,5,42,0,0,173,175,3,32,16,0,174,172,1,0,0,0,
        175,178,1,0,0,0,176,174,1,0,0,0,176,177,1,0,0,0,177,31,1,0,0,0,178,
        176,1,0,0,0,179,184,3,34,17,0,180,181,5,41,0,0,181,183,3,34,17,0,
        182,180,1,0,0,0,183,186,1,0,0,0,184,182,1,0,0,0,184,185,1,0,0,0,
        185,33,1,0,0,0,186,184,1,0,0,0,187,188,5,43,0,0,188,191,3,34,17,
        0,189,191,3,36,18,0,190,187,1,0,0,0,190,189,1,0,0,0,191,35,1,0,0,
        0,192,201,3,46,23,0,193,201,3,38,19,0,194,201,3,42,21,0,195,201,
        3,44,22,0,196,197,5,54,0,0,197,198,3,30,15,0,198,199,5,55,0,0,199,
        201,1,0,0,0,200,192,1,0,0,0,200,193,1,0,0,0,200,194,1,0,0,0,200,
        195,1,0,0,0,200,196,1,0,0,0,201,37,1,0,0,0,202,203,3,50,25,0,203,
        204,5,44,0,0,204,205,5,54,0,0,205,210,3,40,20,0,206,207,5,57,0,0,
        207,209,3,40,20,0,208,206,1,0,0,0,209,212,1,0,0,0,210,208,1,0,0,
        0,210,211,1,0,0,0,211,213,1,0,0,0,212,210,1,0,0,0,213,214,5,55,0,
        0,214,39,1,0,0,0,215,216,7,2,0,0,216,41,1,0,0,0,217,218,3,50,25,
        0,218,219,5,45,0,0,219,220,3,50,25,0,220,43,1,0,0,0,221,222,3,50,
        25,0,222,224,5,25,0,0,223,225,5,43,0,0,224,223,1,0,0,0,224,225,1,
        0,0,0,225,226,1,0,0,0,226,227,5,26,0,0,227,45,1,0,0,0,228,229,3,
        50,25,0,229,230,3,48,24,0,230,231,3,50,25,0,231,47,1,0,0,0,232,233,
        7,3,0,0,233,49,1,0,0,0,234,238,5,59,0,0,235,238,5,60,0,0,236,238,
        5,61,0,0,237,234,1,0,0,0,237,235,1,0,0,0,237,236,1,0,0,0,238,51,
        1,0,0,0,239,241,5,17,0,0,240,242,5,18,0,0,241,240,1,0,0,0,241,242,
        1,0,0,0,242,243,1,0,0,0,243,248,3,54,27,0,244,245,5,57,0,0,245,247,
        3,54,27,0,246,244,1,0,0,0,247,250,1,0,0,0,248,246,1,0,0,0,248,249,
        1,0,0,0,249,53,1,0,0,0,250,248,1,0,0,0,251,254,5,59,0,0,252,253,
        5,7,0,0,253,255,5,59,0,0,254,252,1,0,0,0,254,255,1,0,0,0,255,55,
        1,0,0,0,256,257,5,19,0,0,257,258,5,20,0,0,258,263,3,58,29,0,259,
        260,5,57,0,0,260,262,3,58,29,0,261,259,1,0,0,0,262,265,1,0,0,0,263,
        261,1,0,0,0,263,264,1,0,0,0,264,57,1,0,0,0,265,263,1,0,0,0,266,268,
        5,59,0,0,267,269,7,4,0,0,268,267,1,0,0,0,268,269,1,0,0,0,269,59,
        1,0,0,0,270,271,5,23,0,0,271,274,5,60,0,0,272,273,5,24,0,0,273,275,
        5,60,0,0,274,272,1,0,0,0,274,275,1,0,0,0,275,61,1,0,0,0,276,277,
        5,6,0,0,277,278,5,7,0,0,278,279,3,64,32,0,279,280,5,8,0,0,280,281,
        5,61,0,0,281,282,5,58,0,0,282,63,1,0,0,0,283,284,7,5,0,0,284,65,
        1,0,0,0,26,71,75,78,81,84,87,107,116,130,139,150,159,162,176,184,
        190,200,210,224,237,241,248,254,263,268,274
    ]

class FetchucciniParser ( Parser ):

    grammarFileName = "FetchucciniParser.g4"

    atn = ATNDeserializer().deserialize(serializedATN())

    decisionsToDFA = [ DFA(ds, i) for i, ds in enumerate(atn.decisionToState) ]

    sharedContextCache = PredictionContextCache()

    literalNames = [ "<INVALID>", "'FETCH'", "'EACH'", "'EXTRACT'", "'FROM'", 
                     "'WHERE'", "'EXPORT'", "'AS'", "'TO'", "'JSON'", "'CSV'", 
                     "'text'", "'attr'", "'regex'", "'NUMBER'", "'STRING'", 
                     "'DERIVE'", "'SELECT'", "'DISTINCT'", "'ORDER'", "'BY'", 
                     "'ASC'", "'DESC'", "'LIMIT'", "'OFFSET'", "'IS'", "'NULL'", 
                     "'UPPER'", "'LOWER'", "'TRIM'", "'LENGTH'", "'REPLACE'", 
                     "'CONCAT'", "'TO_NUMBER'", "'TO_STRING'", "'ROUND'", 
                     "'COALESCE'", "'ADD'", "'SUB'", "'MUL'", "'DIV'", "'AND'", 
                     "'OR'", "'NOT'", "'IN'", "'CONTAINS'", "'=='", "'!='", 
                     "'<='", "'>='", "'<'", "'>'", "'{'", "'}'", "'('", 
                     "')'", "':'", "','", "';'" ]

    symbolicNames = [ "<INVALID>", "KW_FETCH", "KW_EACH", "KW_EXTRACT", 
                      "KW_FROM", "KW_WHERE", "KW_EXPORT", "KW_AS", "KW_TO", 
                      "KW_JSON", "KW_CSV", "KW_TEXT", "KW_ATTR", "KW_REGEX", 
                      "KW_NUMBER", "KW_STRING", "KW_DERIVE", "KW_SELECT", 
                      "KW_DISTINCT", "KW_ORDER", "KW_BY", "KW_ASC", "KW_DESC", 
                      "KW_LIMIT", "KW_OFFSET", "KW_IS", "KW_NULL", "KW_UPPER", 
                      "KW_LOWER", "KW_TRIM", "KW_LENGTH", "KW_REPLACE", 
                      "KW_CONCAT", "KW_TO_NUMBER", "KW_TO_STRING", "KW_ROUND", 
                      "KW_COALESCE", "KW_ADD", "KW_SUB", "KW_MUL", "KW_DIV", 
                      "OP_AND", "OP_OR", "OP_NOT", "OP_IN", "OP_CONTAINS", 
                      "OP_EQ", "OP_NEQ", "OP_LE", "OP_GE", "OP_LT", "OP_GT", 
                      "LBRACE", "RBRACE", "LPAREN", "RPAREN", "COLON", "COMMA", 
                      "SEMICOLON", "ID", "NUMBER", "STRING", "WS", "COMMENT" ]

    RULE_program = 0
    RULE_query = 1
    RULE_fetchClause = 2
    RULE_eachClause = 3
    RULE_extractClause = 4
    RULE_fieldList = 5
    RULE_fieldDef = 6
    RULE_typeAnnotation = 7
    RULE_extractor = 8
    RULE_deriveClause = 9
    RULE_deriveDef = 10
    RULE_valueExpression = 11
    RULE_functionCall = 12
    RULE_functionName = 13
    RULE_whereClause = 14
    RULE_condition = 15
    RULE_conditionAnd = 16
    RULE_conditionNot = 17
    RULE_conditionPrimary = 18
    RULE_inPredicate = 19
    RULE_inLiteral = 20
    RULE_containsPredicate = 21
    RULE_nullPredicate = 22
    RULE_comparison = 23
    RULE_relOp = 24
    RULE_expression = 25
    RULE_selectClause = 26
    RULE_selectItem = 27
    RULE_orderByClause = 28
    RULE_orderItem = 29
    RULE_limitClause = 30
    RULE_exportClause = 31
    RULE_format = 32

    ruleNames =  [ "program", "query", "fetchClause", "eachClause", "extractClause", 
                   "fieldList", "fieldDef", "typeAnnotation", "extractor", 
                   "deriveClause", "deriveDef", "valueExpression", "functionCall", 
                   "functionName", "whereClause", "condition", "conditionAnd", 
                   "conditionNot", "conditionPrimary", "inPredicate", "inLiteral", 
                   "containsPredicate", "nullPredicate", "comparison", "relOp", 
                   "expression", "selectClause", "selectItem", "orderByClause", 
                   "orderItem", "limitClause", "exportClause", "format" ]

    EOF = Token.EOF
    KW_FETCH=1
    KW_EACH=2
    KW_EXTRACT=3
    KW_FROM=4
    KW_WHERE=5
    KW_EXPORT=6
    KW_AS=7
    KW_TO=8
    KW_JSON=9
    KW_CSV=10
    KW_TEXT=11
    KW_ATTR=12
    KW_REGEX=13
    KW_NUMBER=14
    KW_STRING=15
    KW_DERIVE=16
    KW_SELECT=17
    KW_DISTINCT=18
    KW_ORDER=19
    KW_BY=20
    KW_ASC=21
    KW_DESC=22
    KW_LIMIT=23
    KW_OFFSET=24
    KW_IS=25
    KW_NULL=26
    KW_UPPER=27
    KW_LOWER=28
    KW_TRIM=29
    KW_LENGTH=30
    KW_REPLACE=31
    KW_CONCAT=32
    KW_TO_NUMBER=33
    KW_TO_STRING=34
    KW_ROUND=35
    KW_COALESCE=36
    KW_ADD=37
    KW_SUB=38
    KW_MUL=39
    KW_DIV=40
    OP_AND=41
    OP_OR=42
    OP_NOT=43
    OP_IN=44
    OP_CONTAINS=45
    OP_EQ=46
    OP_NEQ=47
    OP_LE=48
    OP_GE=49
    OP_LT=50
    OP_GT=51
    LBRACE=52
    RBRACE=53
    LPAREN=54
    RPAREN=55
    COLON=56
    COMMA=57
    SEMICOLON=58
    ID=59
    NUMBER=60
    STRING=61
    WS=62
    COMMENT=63

    def __init__(self, input:TokenStream, output:TextIO = sys.stdout):
        super().__init__(input, output)
        self.checkVersion("4.13.2")
        self._interp = ParserATNSimulator(self, self.atn, self.decisionsToDFA, self.sharedContextCache)
        self._predicates = None




    class ProgramContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def query(self):
            return self.getTypedRuleContext(FetchucciniParser.QueryContext,0)


        def EOF(self):
            return self.getToken(FetchucciniParser.EOF, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_program

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitProgram" ):
                return visitor.visitProgram(self)
            else:
                return visitor.visitChildren(self)




    def program(self):

        localctx = FetchucciniParser.ProgramContext(self, self._ctx, self.state)
        self.enterRule(localctx, 0, self.RULE_program)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 66
            self.query()
            self.state = 67
            self.match(FetchucciniParser.EOF)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class QueryContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def fetchClause(self):
            return self.getTypedRuleContext(FetchucciniParser.FetchClauseContext,0)


        def extractClause(self):
            return self.getTypedRuleContext(FetchucciniParser.ExtractClauseContext,0)


        def exportClause(self):
            return self.getTypedRuleContext(FetchucciniParser.ExportClauseContext,0)


        def eachClause(self):
            return self.getTypedRuleContext(FetchucciniParser.EachClauseContext,0)


        def deriveClause(self):
            return self.getTypedRuleContext(FetchucciniParser.DeriveClauseContext,0)


        def whereClause(self):
            return self.getTypedRuleContext(FetchucciniParser.WhereClauseContext,0)


        def selectClause(self):
            return self.getTypedRuleContext(FetchucciniParser.SelectClauseContext,0)


        def orderByClause(self):
            return self.getTypedRuleContext(FetchucciniParser.OrderByClauseContext,0)


        def limitClause(self):
            return self.getTypedRuleContext(FetchucciniParser.LimitClauseContext,0)


        def getRuleIndex(self):
            return FetchucciniParser.RULE_query

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitQuery" ):
                return visitor.visitQuery(self)
            else:
                return visitor.visitChildren(self)




    def query(self):

        localctx = FetchucciniParser.QueryContext(self, self._ctx, self.state)
        self.enterRule(localctx, 2, self.RULE_query)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 69
            self.fetchClause()
            self.state = 71
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==2:
                self.state = 70
                self.eachClause()


            self.state = 73
            self.extractClause()
            self.state = 75
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==16:
                self.state = 74
                self.deriveClause()


            self.state = 78
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==5:
                self.state = 77
                self.whereClause()


            self.state = 81
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==17:
                self.state = 80
                self.selectClause()


            self.state = 84
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==19:
                self.state = 83
                self.orderByClause()


            self.state = 87
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==23:
                self.state = 86
                self.limitClause()


            self.state = 89
            self.exportClause()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class FetchClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.url = None # Token

        def KW_FETCH(self):
            return self.getToken(FetchucciniParser.KW_FETCH, 0)

        def STRING(self):
            return self.getToken(FetchucciniParser.STRING, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_fetchClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitFetchClause" ):
                return visitor.visitFetchClause(self)
            else:
                return visitor.visitChildren(self)




    def fetchClause(self):

        localctx = FetchucciniParser.FetchClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 4, self.RULE_fetchClause)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 91
            self.match(FetchucciniParser.KW_FETCH)
            self.state = 92
            localctx.url = self.match(FetchucciniParser.STRING)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class EachClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.selector = None # Token

        def KW_EACH(self):
            return self.getToken(FetchucciniParser.KW_EACH, 0)

        def STRING(self):
            return self.getToken(FetchucciniParser.STRING, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_eachClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitEachClause" ):
                return visitor.visitEachClause(self)
            else:
                return visitor.visitChildren(self)




    def eachClause(self):

        localctx = FetchucciniParser.EachClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 6, self.RULE_eachClause)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 94
            self.match(FetchucciniParser.KW_EACH)
            self.state = 95
            localctx.selector = self.match(FetchucciniParser.STRING)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ExtractClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def KW_EXTRACT(self):
            return self.getToken(FetchucciniParser.KW_EXTRACT, 0)

        def LBRACE(self):
            return self.getToken(FetchucciniParser.LBRACE, 0)

        def fieldList(self):
            return self.getTypedRuleContext(FetchucciniParser.FieldListContext,0)


        def RBRACE(self):
            return self.getToken(FetchucciniParser.RBRACE, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_extractClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitExtractClause" ):
                return visitor.visitExtractClause(self)
            else:
                return visitor.visitChildren(self)




    def extractClause(self):

        localctx = FetchucciniParser.ExtractClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 8, self.RULE_extractClause)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 97
            self.match(FetchucciniParser.KW_EXTRACT)
            self.state = 98
            self.match(FetchucciniParser.LBRACE)
            self.state = 99
            self.fieldList()
            self.state = 100
            self.match(FetchucciniParser.RBRACE)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class FieldListContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def fieldDef(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.FieldDefContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.FieldDefContext,i)


        def COMMA(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.COMMA)
            else:
                return self.getToken(FetchucciniParser.COMMA, i)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_fieldList

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitFieldList" ):
                return visitor.visitFieldList(self)
            else:
                return visitor.visitChildren(self)




    def fieldList(self):

        localctx = FetchucciniParser.FieldListContext(self, self._ctx, self.state)
        self.enterRule(localctx, 10, self.RULE_fieldList)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 102
            self.fieldDef()
            self.state = 107
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==57:
                self.state = 103
                self.match(FetchucciniParser.COMMA)
                self.state = 104
                self.fieldDef()
                self.state = 109
                self._errHandler.sync(self)
                _la = self._input.LA(1)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class FieldDefContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.alias = None # Token
            self.selector = None # Token

        def COLON(self):
            return self.getToken(FetchucciniParser.COLON, 0)

        def extractor(self):
            return self.getTypedRuleContext(FetchucciniParser.ExtractorContext,0)


        def KW_FROM(self):
            return self.getToken(FetchucciniParser.KW_FROM, 0)

        def ID(self):
            return self.getToken(FetchucciniParser.ID, 0)

        def STRING(self):
            return self.getToken(FetchucciniParser.STRING, 0)

        def typeAnnotation(self):
            return self.getTypedRuleContext(FetchucciniParser.TypeAnnotationContext,0)


        def getRuleIndex(self):
            return FetchucciniParser.RULE_fieldDef

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitFieldDef" ):
                return visitor.visitFieldDef(self)
            else:
                return visitor.visitChildren(self)




    def fieldDef(self):

        localctx = FetchucciniParser.FieldDefContext(self, self._ctx, self.state)
        self.enterRule(localctx, 12, self.RULE_fieldDef)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 110
            localctx.alias = self.match(FetchucciniParser.ID)
            self.state = 111
            self.match(FetchucciniParser.COLON)
            self.state = 112
            self.extractor()
            self.state = 113
            self.match(FetchucciniParser.KW_FROM)
            self.state = 114
            localctx.selector = self.match(FetchucciniParser.STRING)
            self.state = 116
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==7:
                self.state = 115
                self.typeAnnotation()


        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class TypeAnnotationContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def KW_AS(self):
            return self.getToken(FetchucciniParser.KW_AS, 0)

        def KW_NUMBER(self):
            return self.getToken(FetchucciniParser.KW_NUMBER, 0)

        def KW_STRING(self):
            return self.getToken(FetchucciniParser.KW_STRING, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_typeAnnotation

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitTypeAnnotation" ):
                return visitor.visitTypeAnnotation(self)
            else:
                return visitor.visitChildren(self)




    def typeAnnotation(self):

        localctx = FetchucciniParser.TypeAnnotationContext(self, self._ctx, self.state)
        self.enterRule(localctx, 14, self.RULE_typeAnnotation)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 118
            self.match(FetchucciniParser.KW_AS)
            self.state = 119
            _la = self._input.LA(1)
            if not(_la==14 or _la==15):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ExtractorContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser


        def getRuleIndex(self):
            return FetchucciniParser.RULE_extractor

     
        def copyFrom(self, ctx:ParserRuleContext):
            super().copyFrom(ctx)



    class RegexExtractorContext(ExtractorContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a FetchucciniParser.ExtractorContext
            super().__init__(parser)
            self.pattern = None # Token
            self.copyFrom(ctx)

        def KW_REGEX(self):
            return self.getToken(FetchucciniParser.KW_REGEX, 0)
        def LPAREN(self):
            return self.getToken(FetchucciniParser.LPAREN, 0)
        def RPAREN(self):
            return self.getToken(FetchucciniParser.RPAREN, 0)
        def STRING(self):
            return self.getToken(FetchucciniParser.STRING, 0)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitRegexExtractor" ):
                return visitor.visitRegexExtractor(self)
            else:
                return visitor.visitChildren(self)


    class TextExtractorContext(ExtractorContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a FetchucciniParser.ExtractorContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def KW_TEXT(self):
            return self.getToken(FetchucciniParser.KW_TEXT, 0)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitTextExtractor" ):
                return visitor.visitTextExtractor(self)
            else:
                return visitor.visitChildren(self)


    class AttrExtractorContext(ExtractorContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a FetchucciniParser.ExtractorContext
            super().__init__(parser)
            self.attrName = None # Token
            self.copyFrom(ctx)

        def KW_ATTR(self):
            return self.getToken(FetchucciniParser.KW_ATTR, 0)
        def LPAREN(self):
            return self.getToken(FetchucciniParser.LPAREN, 0)
        def RPAREN(self):
            return self.getToken(FetchucciniParser.RPAREN, 0)
        def STRING(self):
            return self.getToken(FetchucciniParser.STRING, 0)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitAttrExtractor" ):
                return visitor.visitAttrExtractor(self)
            else:
                return visitor.visitChildren(self)



    def extractor(self):

        localctx = FetchucciniParser.ExtractorContext(self, self._ctx, self.state)
        self.enterRule(localctx, 16, self.RULE_extractor)
        try:
            self.state = 130
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [11]:
                localctx = FetchucciniParser.TextExtractorContext(self, localctx)
                self.enterOuterAlt(localctx, 1)
                self.state = 121
                self.match(FetchucciniParser.KW_TEXT)
                pass
            elif token in [12]:
                localctx = FetchucciniParser.AttrExtractorContext(self, localctx)
                self.enterOuterAlt(localctx, 2)
                self.state = 122
                self.match(FetchucciniParser.KW_ATTR)
                self.state = 123
                self.match(FetchucciniParser.LPAREN)
                self.state = 124
                localctx.attrName = self.match(FetchucciniParser.STRING)
                self.state = 125
                self.match(FetchucciniParser.RPAREN)
                pass
            elif token in [13]:
                localctx = FetchucciniParser.RegexExtractorContext(self, localctx)
                self.enterOuterAlt(localctx, 3)
                self.state = 126
                self.match(FetchucciniParser.KW_REGEX)
                self.state = 127
                self.match(FetchucciniParser.LPAREN)
                self.state = 128
                localctx.pattern = self.match(FetchucciniParser.STRING)
                self.state = 129
                self.match(FetchucciniParser.RPAREN)
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class DeriveClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def KW_DERIVE(self):
            return self.getToken(FetchucciniParser.KW_DERIVE, 0)

        def LBRACE(self):
            return self.getToken(FetchucciniParser.LBRACE, 0)

        def deriveDef(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.DeriveDefContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.DeriveDefContext,i)


        def RBRACE(self):
            return self.getToken(FetchucciniParser.RBRACE, 0)

        def COMMA(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.COMMA)
            else:
                return self.getToken(FetchucciniParser.COMMA, i)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_deriveClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitDeriveClause" ):
                return visitor.visitDeriveClause(self)
            else:
                return visitor.visitChildren(self)




    def deriveClause(self):

        localctx = FetchucciniParser.DeriveClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 18, self.RULE_deriveClause)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 132
            self.match(FetchucciniParser.KW_DERIVE)
            self.state = 133
            self.match(FetchucciniParser.LBRACE)
            self.state = 134
            self.deriveDef()
            self.state = 139
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==57:
                self.state = 135
                self.match(FetchucciniParser.COMMA)
                self.state = 136
                self.deriveDef()
                self.state = 141
                self._errHandler.sync(self)
                _la = self._input.LA(1)

            self.state = 142
            self.match(FetchucciniParser.RBRACE)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class DeriveDefContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.alias = None # Token

        def COLON(self):
            return self.getToken(FetchucciniParser.COLON, 0)

        def valueExpression(self):
            return self.getTypedRuleContext(FetchucciniParser.ValueExpressionContext,0)


        def ID(self):
            return self.getToken(FetchucciniParser.ID, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_deriveDef

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitDeriveDef" ):
                return visitor.visitDeriveDef(self)
            else:
                return visitor.visitChildren(self)




    def deriveDef(self):

        localctx = FetchucciniParser.DeriveDefContext(self, self._ctx, self.state)
        self.enterRule(localctx, 20, self.RULE_deriveDef)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 144
            localctx.alias = self.match(FetchucciniParser.ID)
            self.state = 145
            self.match(FetchucciniParser.COLON)
            self.state = 146
            self.valueExpression()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ValueExpressionContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def expression(self):
            return self.getTypedRuleContext(FetchucciniParser.ExpressionContext,0)


        def functionCall(self):
            return self.getTypedRuleContext(FetchucciniParser.FunctionCallContext,0)


        def getRuleIndex(self):
            return FetchucciniParser.RULE_valueExpression

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitValueExpression" ):
                return visitor.visitValueExpression(self)
            else:
                return visitor.visitChildren(self)




    def valueExpression(self):

        localctx = FetchucciniParser.ValueExpressionContext(self, self._ctx, self.state)
        self.enterRule(localctx, 22, self.RULE_valueExpression)
        try:
            self.state = 150
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [59, 60, 61]:
                self.enterOuterAlt(localctx, 1)
                self.state = 148
                self.expression()
                pass
            elif token in [27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40]:
                self.enterOuterAlt(localctx, 2)
                self.state = 149
                self.functionCall()
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class FunctionCallContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def functionName(self):
            return self.getTypedRuleContext(FetchucciniParser.FunctionNameContext,0)


        def LPAREN(self):
            return self.getToken(FetchucciniParser.LPAREN, 0)

        def RPAREN(self):
            return self.getToken(FetchucciniParser.RPAREN, 0)

        def valueExpression(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.ValueExpressionContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.ValueExpressionContext,i)


        def COMMA(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.COMMA)
            else:
                return self.getToken(FetchucciniParser.COMMA, i)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_functionCall

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitFunctionCall" ):
                return visitor.visitFunctionCall(self)
            else:
                return visitor.visitChildren(self)




    def functionCall(self):

        localctx = FetchucciniParser.FunctionCallContext(self, self._ctx, self.state)
        self.enterRule(localctx, 24, self.RULE_functionCall)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 152
            self.functionName()
            self.state = 153
            self.match(FetchucciniParser.LPAREN)
            self.state = 162
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if (((_la) & ~0x3f) == 0 and ((1 << _la) & 4035227465013002240) != 0):
                self.state = 154
                self.valueExpression()
                self.state = 159
                self._errHandler.sync(self)
                _la = self._input.LA(1)
                while _la==57:
                    self.state = 155
                    self.match(FetchucciniParser.COMMA)
                    self.state = 156
                    self.valueExpression()
                    self.state = 161
                    self._errHandler.sync(self)
                    _la = self._input.LA(1)



            self.state = 164
            self.match(FetchucciniParser.RPAREN)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class FunctionNameContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def KW_UPPER(self):
            return self.getToken(FetchucciniParser.KW_UPPER, 0)

        def KW_LOWER(self):
            return self.getToken(FetchucciniParser.KW_LOWER, 0)

        def KW_TRIM(self):
            return self.getToken(FetchucciniParser.KW_TRIM, 0)

        def KW_LENGTH(self):
            return self.getToken(FetchucciniParser.KW_LENGTH, 0)

        def KW_REPLACE(self):
            return self.getToken(FetchucciniParser.KW_REPLACE, 0)

        def KW_CONCAT(self):
            return self.getToken(FetchucciniParser.KW_CONCAT, 0)

        def KW_TO_NUMBER(self):
            return self.getToken(FetchucciniParser.KW_TO_NUMBER, 0)

        def KW_TO_STRING(self):
            return self.getToken(FetchucciniParser.KW_TO_STRING, 0)

        def KW_ROUND(self):
            return self.getToken(FetchucciniParser.KW_ROUND, 0)

        def KW_COALESCE(self):
            return self.getToken(FetchucciniParser.KW_COALESCE, 0)

        def KW_ADD(self):
            return self.getToken(FetchucciniParser.KW_ADD, 0)

        def KW_SUB(self):
            return self.getToken(FetchucciniParser.KW_SUB, 0)

        def KW_MUL(self):
            return self.getToken(FetchucciniParser.KW_MUL, 0)

        def KW_DIV(self):
            return self.getToken(FetchucciniParser.KW_DIV, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_functionName

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitFunctionName" ):
                return visitor.visitFunctionName(self)
            else:
                return visitor.visitChildren(self)




    def functionName(self):

        localctx = FetchucciniParser.FunctionNameContext(self, self._ctx, self.state)
        self.enterRule(localctx, 26, self.RULE_functionName)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 166
            _la = self._input.LA(1)
            if not((((_la) & ~0x3f) == 0 and ((1 << _la) & 2198889037824) != 0)):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class WhereClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def KW_WHERE(self):
            return self.getToken(FetchucciniParser.KW_WHERE, 0)

        def condition(self):
            return self.getTypedRuleContext(FetchucciniParser.ConditionContext,0)


        def getRuleIndex(self):
            return FetchucciniParser.RULE_whereClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitWhereClause" ):
                return visitor.visitWhereClause(self)
            else:
                return visitor.visitChildren(self)




    def whereClause(self):

        localctx = FetchucciniParser.WhereClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 28, self.RULE_whereClause)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 168
            self.match(FetchucciniParser.KW_WHERE)
            self.state = 169
            self.condition()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ConditionContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def conditionAnd(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.ConditionAndContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.ConditionAndContext,i)


        def OP_OR(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.OP_OR)
            else:
                return self.getToken(FetchucciniParser.OP_OR, i)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_condition

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitCondition" ):
                return visitor.visitCondition(self)
            else:
                return visitor.visitChildren(self)




    def condition(self):

        localctx = FetchucciniParser.ConditionContext(self, self._ctx, self.state)
        self.enterRule(localctx, 30, self.RULE_condition)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 171
            self.conditionAnd()
            self.state = 176
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==42:
                self.state = 172
                self.match(FetchucciniParser.OP_OR)
                self.state = 173
                self.conditionAnd()
                self.state = 178
                self._errHandler.sync(self)
                _la = self._input.LA(1)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ConditionAndContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def conditionNot(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.ConditionNotContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.ConditionNotContext,i)


        def OP_AND(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.OP_AND)
            else:
                return self.getToken(FetchucciniParser.OP_AND, i)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_conditionAnd

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitConditionAnd" ):
                return visitor.visitConditionAnd(self)
            else:
                return visitor.visitChildren(self)




    def conditionAnd(self):

        localctx = FetchucciniParser.ConditionAndContext(self, self._ctx, self.state)
        self.enterRule(localctx, 32, self.RULE_conditionAnd)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 179
            self.conditionNot()
            self.state = 184
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==41:
                self.state = 180
                self.match(FetchucciniParser.OP_AND)
                self.state = 181
                self.conditionNot()
                self.state = 186
                self._errHandler.sync(self)
                _la = self._input.LA(1)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ConditionNotContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def OP_NOT(self):
            return self.getToken(FetchucciniParser.OP_NOT, 0)

        def conditionNot(self):
            return self.getTypedRuleContext(FetchucciniParser.ConditionNotContext,0)


        def conditionPrimary(self):
            return self.getTypedRuleContext(FetchucciniParser.ConditionPrimaryContext,0)


        def getRuleIndex(self):
            return FetchucciniParser.RULE_conditionNot

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitConditionNot" ):
                return visitor.visitConditionNot(self)
            else:
                return visitor.visitChildren(self)




    def conditionNot(self):

        localctx = FetchucciniParser.ConditionNotContext(self, self._ctx, self.state)
        self.enterRule(localctx, 34, self.RULE_conditionNot)
        try:
            self.state = 190
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [43]:
                self.enterOuterAlt(localctx, 1)
                self.state = 187
                self.match(FetchucciniParser.OP_NOT)
                self.state = 188
                self.conditionNot()
                pass
            elif token in [54, 59, 60, 61]:
                self.enterOuterAlt(localctx, 2)
                self.state = 189
                self.conditionPrimary()
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ConditionPrimaryContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def comparison(self):
            return self.getTypedRuleContext(FetchucciniParser.ComparisonContext,0)


        def inPredicate(self):
            return self.getTypedRuleContext(FetchucciniParser.InPredicateContext,0)


        def containsPredicate(self):
            return self.getTypedRuleContext(FetchucciniParser.ContainsPredicateContext,0)


        def nullPredicate(self):
            return self.getTypedRuleContext(FetchucciniParser.NullPredicateContext,0)


        def LPAREN(self):
            return self.getToken(FetchucciniParser.LPAREN, 0)

        def condition(self):
            return self.getTypedRuleContext(FetchucciniParser.ConditionContext,0)


        def RPAREN(self):
            return self.getToken(FetchucciniParser.RPAREN, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_conditionPrimary

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitConditionPrimary" ):
                return visitor.visitConditionPrimary(self)
            else:
                return visitor.visitChildren(self)




    def conditionPrimary(self):

        localctx = FetchucciniParser.ConditionPrimaryContext(self, self._ctx, self.state)
        self.enterRule(localctx, 36, self.RULE_conditionPrimary)
        try:
            self.state = 200
            self._errHandler.sync(self)
            la_ = self._interp.adaptivePredict(self._input,16,self._ctx)
            if la_ == 1:
                self.enterOuterAlt(localctx, 1)
                self.state = 192
                self.comparison()
                pass

            elif la_ == 2:
                self.enterOuterAlt(localctx, 2)
                self.state = 193
                self.inPredicate()
                pass

            elif la_ == 3:
                self.enterOuterAlt(localctx, 3)
                self.state = 194
                self.containsPredicate()
                pass

            elif la_ == 4:
                self.enterOuterAlt(localctx, 4)
                self.state = 195
                self.nullPredicate()
                pass

            elif la_ == 5:
                self.enterOuterAlt(localctx, 5)
                self.state = 196
                self.match(FetchucciniParser.LPAREN)
                self.state = 197
                self.condition()
                self.state = 198
                self.match(FetchucciniParser.RPAREN)
                pass


        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class InPredicateContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.operand = None # ExpressionContext

        def OP_IN(self):
            return self.getToken(FetchucciniParser.OP_IN, 0)

        def LPAREN(self):
            return self.getToken(FetchucciniParser.LPAREN, 0)

        def inLiteral(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.InLiteralContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.InLiteralContext,i)


        def RPAREN(self):
            return self.getToken(FetchucciniParser.RPAREN, 0)

        def expression(self):
            return self.getTypedRuleContext(FetchucciniParser.ExpressionContext,0)


        def COMMA(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.COMMA)
            else:
                return self.getToken(FetchucciniParser.COMMA, i)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_inPredicate

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitInPredicate" ):
                return visitor.visitInPredicate(self)
            else:
                return visitor.visitChildren(self)




    def inPredicate(self):

        localctx = FetchucciniParser.InPredicateContext(self, self._ctx, self.state)
        self.enterRule(localctx, 38, self.RULE_inPredicate)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 202
            localctx.operand = self.expression()
            self.state = 203
            self.match(FetchucciniParser.OP_IN)
            self.state = 204
            self.match(FetchucciniParser.LPAREN)
            self.state = 205
            self.inLiteral()
            self.state = 210
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==57:
                self.state = 206
                self.match(FetchucciniParser.COMMA)
                self.state = 207
                self.inLiteral()
                self.state = 212
                self._errHandler.sync(self)
                _la = self._input.LA(1)

            self.state = 213
            self.match(FetchucciniParser.RPAREN)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class InLiteralContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def NUMBER(self):
            return self.getToken(FetchucciniParser.NUMBER, 0)

        def STRING(self):
            return self.getToken(FetchucciniParser.STRING, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_inLiteral

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitInLiteral" ):
                return visitor.visitInLiteral(self)
            else:
                return visitor.visitChildren(self)




    def inLiteral(self):

        localctx = FetchucciniParser.InLiteralContext(self, self._ctx, self.state)
        self.enterRule(localctx, 40, self.RULE_inLiteral)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 215
            _la = self._input.LA(1)
            if not(_la==60 or _la==61):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ContainsPredicateContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.left = None # ExpressionContext
            self.right = None # ExpressionContext

        def OP_CONTAINS(self):
            return self.getToken(FetchucciniParser.OP_CONTAINS, 0)

        def expression(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.ExpressionContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.ExpressionContext,i)


        def getRuleIndex(self):
            return FetchucciniParser.RULE_containsPredicate

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitContainsPredicate" ):
                return visitor.visitContainsPredicate(self)
            else:
                return visitor.visitChildren(self)




    def containsPredicate(self):

        localctx = FetchucciniParser.ContainsPredicateContext(self, self._ctx, self.state)
        self.enterRule(localctx, 42, self.RULE_containsPredicate)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 217
            localctx.left = self.expression()
            self.state = 218
            self.match(FetchucciniParser.OP_CONTAINS)
            self.state = 219
            localctx.right = self.expression()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class NullPredicateContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.operand = None # ExpressionContext

        def KW_IS(self):
            return self.getToken(FetchucciniParser.KW_IS, 0)

        def KW_NULL(self):
            return self.getToken(FetchucciniParser.KW_NULL, 0)

        def expression(self):
            return self.getTypedRuleContext(FetchucciniParser.ExpressionContext,0)


        def OP_NOT(self):
            return self.getToken(FetchucciniParser.OP_NOT, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_nullPredicate

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitNullPredicate" ):
                return visitor.visitNullPredicate(self)
            else:
                return visitor.visitChildren(self)




    def nullPredicate(self):

        localctx = FetchucciniParser.NullPredicateContext(self, self._ctx, self.state)
        self.enterRule(localctx, 44, self.RULE_nullPredicate)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 221
            localctx.operand = self.expression()
            self.state = 222
            self.match(FetchucciniParser.KW_IS)
            self.state = 224
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==43:
                self.state = 223
                self.match(FetchucciniParser.OP_NOT)


            self.state = 226
            self.match(FetchucciniParser.KW_NULL)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ComparisonContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.left = None # ExpressionContext
            self.right = None # ExpressionContext

        def relOp(self):
            return self.getTypedRuleContext(FetchucciniParser.RelOpContext,0)


        def expression(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.ExpressionContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.ExpressionContext,i)


        def getRuleIndex(self):
            return FetchucciniParser.RULE_comparison

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitComparison" ):
                return visitor.visitComparison(self)
            else:
                return visitor.visitChildren(self)




    def comparison(self):

        localctx = FetchucciniParser.ComparisonContext(self, self._ctx, self.state)
        self.enterRule(localctx, 46, self.RULE_comparison)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 228
            localctx.left = self.expression()
            self.state = 229
            self.relOp()
            self.state = 230
            localctx.right = self.expression()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class RelOpContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def OP_EQ(self):
            return self.getToken(FetchucciniParser.OP_EQ, 0)

        def OP_NEQ(self):
            return self.getToken(FetchucciniParser.OP_NEQ, 0)

        def OP_LT(self):
            return self.getToken(FetchucciniParser.OP_LT, 0)

        def OP_LE(self):
            return self.getToken(FetchucciniParser.OP_LE, 0)

        def OP_GT(self):
            return self.getToken(FetchucciniParser.OP_GT, 0)

        def OP_GE(self):
            return self.getToken(FetchucciniParser.OP_GE, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_relOp

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitRelOp" ):
                return visitor.visitRelOp(self)
            else:
                return visitor.visitChildren(self)




    def relOp(self):

        localctx = FetchucciniParser.RelOpContext(self, self._ctx, self.state)
        self.enterRule(localctx, 48, self.RULE_relOp)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 232
            _la = self._input.LA(1)
            if not((((_la) & ~0x3f) == 0 and ((1 << _la) & 4433230883192832) != 0)):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ExpressionContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser


        def getRuleIndex(self):
            return FetchucciniParser.RULE_expression

     
        def copyFrom(self, ctx:ParserRuleContext):
            super().copyFrom(ctx)



    class StringExprContext(ExpressionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a FetchucciniParser.ExpressionContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def STRING(self):
            return self.getToken(FetchucciniParser.STRING, 0)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitStringExpr" ):
                return visitor.visitStringExpr(self)
            else:
                return visitor.visitChildren(self)


    class IdExprContext(ExpressionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a FetchucciniParser.ExpressionContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def ID(self):
            return self.getToken(FetchucciniParser.ID, 0)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitIdExpr" ):
                return visitor.visitIdExpr(self)
            else:
                return visitor.visitChildren(self)


    class NumberExprContext(ExpressionContext):

        def __init__(self, parser, ctx:ParserRuleContext): # actually a FetchucciniParser.ExpressionContext
            super().__init__(parser)
            self.copyFrom(ctx)

        def NUMBER(self):
            return self.getToken(FetchucciniParser.NUMBER, 0)

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitNumberExpr" ):
                return visitor.visitNumberExpr(self)
            else:
                return visitor.visitChildren(self)



    def expression(self):

        localctx = FetchucciniParser.ExpressionContext(self, self._ctx, self.state)
        self.enterRule(localctx, 50, self.RULE_expression)
        try:
            self.state = 237
            self._errHandler.sync(self)
            token = self._input.LA(1)
            if token in [59]:
                localctx = FetchucciniParser.IdExprContext(self, localctx)
                self.enterOuterAlt(localctx, 1)
                self.state = 234
                self.match(FetchucciniParser.ID)
                pass
            elif token in [60]:
                localctx = FetchucciniParser.NumberExprContext(self, localctx)
                self.enterOuterAlt(localctx, 2)
                self.state = 235
                self.match(FetchucciniParser.NUMBER)
                pass
            elif token in [61]:
                localctx = FetchucciniParser.StringExprContext(self, localctx)
                self.enterOuterAlt(localctx, 3)
                self.state = 236
                self.match(FetchucciniParser.STRING)
                pass
            else:
                raise NoViableAltException(self)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class SelectClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def KW_SELECT(self):
            return self.getToken(FetchucciniParser.KW_SELECT, 0)

        def selectItem(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.SelectItemContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.SelectItemContext,i)


        def KW_DISTINCT(self):
            return self.getToken(FetchucciniParser.KW_DISTINCT, 0)

        def COMMA(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.COMMA)
            else:
                return self.getToken(FetchucciniParser.COMMA, i)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_selectClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitSelectClause" ):
                return visitor.visitSelectClause(self)
            else:
                return visitor.visitChildren(self)




    def selectClause(self):

        localctx = FetchucciniParser.SelectClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 52, self.RULE_selectClause)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 239
            self.match(FetchucciniParser.KW_SELECT)
            self.state = 241
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==18:
                self.state = 240
                self.match(FetchucciniParser.KW_DISTINCT)


            self.state = 243
            self.selectItem()
            self.state = 248
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==57:
                self.state = 244
                self.match(FetchucciniParser.COMMA)
                self.state = 245
                self.selectItem()
                self.state = 250
                self._errHandler.sync(self)
                _la = self._input.LA(1)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class SelectItemContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.field = None # Token
            self.alias = None # Token

        def ID(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.ID)
            else:
                return self.getToken(FetchucciniParser.ID, i)

        def KW_AS(self):
            return self.getToken(FetchucciniParser.KW_AS, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_selectItem

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitSelectItem" ):
                return visitor.visitSelectItem(self)
            else:
                return visitor.visitChildren(self)




    def selectItem(self):

        localctx = FetchucciniParser.SelectItemContext(self, self._ctx, self.state)
        self.enterRule(localctx, 54, self.RULE_selectItem)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 251
            localctx.field = self.match(FetchucciniParser.ID)
            self.state = 254
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==7:
                self.state = 252
                self.match(FetchucciniParser.KW_AS)
                self.state = 253
                localctx.alias = self.match(FetchucciniParser.ID)


        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class OrderByClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def KW_ORDER(self):
            return self.getToken(FetchucciniParser.KW_ORDER, 0)

        def KW_BY(self):
            return self.getToken(FetchucciniParser.KW_BY, 0)

        def orderItem(self, i:int=None):
            if i is None:
                return self.getTypedRuleContexts(FetchucciniParser.OrderItemContext)
            else:
                return self.getTypedRuleContext(FetchucciniParser.OrderItemContext,i)


        def COMMA(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.COMMA)
            else:
                return self.getToken(FetchucciniParser.COMMA, i)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_orderByClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitOrderByClause" ):
                return visitor.visitOrderByClause(self)
            else:
                return visitor.visitChildren(self)




    def orderByClause(self):

        localctx = FetchucciniParser.OrderByClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 56, self.RULE_orderByClause)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 256
            self.match(FetchucciniParser.KW_ORDER)
            self.state = 257
            self.match(FetchucciniParser.KW_BY)
            self.state = 258
            self.orderItem()
            self.state = 263
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            while _la==57:
                self.state = 259
                self.match(FetchucciniParser.COMMA)
                self.state = 260
                self.orderItem()
                self.state = 265
                self._errHandler.sync(self)
                _la = self._input.LA(1)

        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class OrderItemContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.field = None # Token

        def ID(self):
            return self.getToken(FetchucciniParser.ID, 0)

        def KW_ASC(self):
            return self.getToken(FetchucciniParser.KW_ASC, 0)

        def KW_DESC(self):
            return self.getToken(FetchucciniParser.KW_DESC, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_orderItem

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitOrderItem" ):
                return visitor.visitOrderItem(self)
            else:
                return visitor.visitChildren(self)




    def orderItem(self):

        localctx = FetchucciniParser.OrderItemContext(self, self._ctx, self.state)
        self.enterRule(localctx, 58, self.RULE_orderItem)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 266
            localctx.field = self.match(FetchucciniParser.ID)
            self.state = 268
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==21 or _la==22:
                self.state = 267
                _la = self._input.LA(1)
                if not(_la==21 or _la==22):
                    self._errHandler.recoverInline(self)
                else:
                    self._errHandler.reportMatch(self)
                    self.consume()


        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class LimitClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.limitValue = None # Token
            self.offsetValue = None # Token

        def KW_LIMIT(self):
            return self.getToken(FetchucciniParser.KW_LIMIT, 0)

        def NUMBER(self, i:int=None):
            if i is None:
                return self.getTokens(FetchucciniParser.NUMBER)
            else:
                return self.getToken(FetchucciniParser.NUMBER, i)

        def KW_OFFSET(self):
            return self.getToken(FetchucciniParser.KW_OFFSET, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_limitClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitLimitClause" ):
                return visitor.visitLimitClause(self)
            else:
                return visitor.visitChildren(self)




    def limitClause(self):

        localctx = FetchucciniParser.LimitClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 60, self.RULE_limitClause)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 270
            self.match(FetchucciniParser.KW_LIMIT)
            self.state = 271
            localctx.limitValue = self.match(FetchucciniParser.NUMBER)
            self.state = 274
            self._errHandler.sync(self)
            _la = self._input.LA(1)
            if _la==24:
                self.state = 272
                self.match(FetchucciniParser.KW_OFFSET)
                self.state = 273
                localctx.offsetValue = self.match(FetchucciniParser.NUMBER)


        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class ExportClauseContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser
            self.path = None # Token

        def KW_EXPORT(self):
            return self.getToken(FetchucciniParser.KW_EXPORT, 0)

        def KW_AS(self):
            return self.getToken(FetchucciniParser.KW_AS, 0)

        def format_(self):
            return self.getTypedRuleContext(FetchucciniParser.FormatContext,0)


        def KW_TO(self):
            return self.getToken(FetchucciniParser.KW_TO, 0)

        def SEMICOLON(self):
            return self.getToken(FetchucciniParser.SEMICOLON, 0)

        def STRING(self):
            return self.getToken(FetchucciniParser.STRING, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_exportClause

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitExportClause" ):
                return visitor.visitExportClause(self)
            else:
                return visitor.visitChildren(self)




    def exportClause(self):

        localctx = FetchucciniParser.ExportClauseContext(self, self._ctx, self.state)
        self.enterRule(localctx, 62, self.RULE_exportClause)
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 276
            self.match(FetchucciniParser.KW_EXPORT)
            self.state = 277
            self.match(FetchucciniParser.KW_AS)
            self.state = 278
            self.format_()
            self.state = 279
            self.match(FetchucciniParser.KW_TO)
            self.state = 280
            localctx.path = self.match(FetchucciniParser.STRING)
            self.state = 281
            self.match(FetchucciniParser.SEMICOLON)
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx


    class FormatContext(ParserRuleContext):
        __slots__ = 'parser'

        def __init__(self, parser, parent:ParserRuleContext=None, invokingState:int=-1):
            super().__init__(parent, invokingState)
            self.parser = parser

        def KW_JSON(self):
            return self.getToken(FetchucciniParser.KW_JSON, 0)

        def KW_CSV(self):
            return self.getToken(FetchucciniParser.KW_CSV, 0)

        def getRuleIndex(self):
            return FetchucciniParser.RULE_format

        def accept(self, visitor:ParseTreeVisitor):
            if hasattr( visitor, "visitFormat" ):
                return visitor.visitFormat(self)
            else:
                return visitor.visitChildren(self)




    def format_(self):

        localctx = FetchucciniParser.FormatContext(self, self._ctx, self.state)
        self.enterRule(localctx, 64, self.RULE_format)
        self._la = 0 # Token type
        try:
            self.enterOuterAlt(localctx, 1)
            self.state = 283
            _la = self._input.LA(1)
            if not(_la==9 or _la==10):
                self._errHandler.recoverInline(self)
            else:
                self._errHandler.reportMatch(self)
                self.consume()
        except RecognitionException as re:
            localctx.exception = re
            self._errHandler.reportError(self, re)
            self._errHandler.recover(self, re)
        finally:
            self.exitRule()
        return localctx





