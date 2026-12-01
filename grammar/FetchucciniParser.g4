parser grammar FetchucciniParser;

options {
    tokenVocab = FetchucciniLexer;
}

program
    : query EOF
    ;

query
    : (fetchClause paginateClause? eachClause? extractClause | sourceBlock+ fromClause joinClause*)
      deriveClause? whereClause? groupByClause? aggregateClause? havingClause?
      selectClause? orderByClause? limitClause? exportClause
    ;

sourceBlock
    : KW_SOURCE name=ID LBRACE fetchClause paginateClause? eachClause? extractClause RBRACE
    ;

paginateClause
    : KW_PAGINATE KW_NEXT selector=STRING KW_MAX maxPages=NUMBER
    ;

fromClause
    : KW_FROM name=ID
    ;

joinClause
    : joinType sourceName=ID KW_ON left=fieldReference relOp right=fieldReference
    ;

joinType
    : KW_JOIN
    | KW_INNER KW_JOIN
    | KW_LEFT KW_JOIN
    ;

fieldReference
    : ID (DOT ID)?
    ;

fetchClause
    : KW_FETCH url=STRING
    ;

eachClause
    : KW_EACH selector=STRING
    ;

extractClause
    : KW_EXTRACT LBRACE fieldList RBRACE
    ;

fieldList
    : fieldDef (COMMA fieldDef)*
    ;

fieldDef
    : alias=ID COLON extractor KW_FROM selector=STRING typeAnnotation?
    ;

typeAnnotation
    : KW_AS (KW_NUMBER | KW_STRING)
    ;

extractor
    : KW_TEXT                               # TextExtractor
    | KW_ATTR LPAREN attrName=STRING RPAREN # AttrExtractor
    | KW_REGEX LPAREN pattern=STRING RPAREN # RegexExtractor
    ;

deriveClause
    : KW_DERIVE LBRACE deriveDef (COMMA deriveDef)* RBRACE
    ;

deriveDef
    : alias=ID COLON valueExpression
    ;

valueExpression
    : expression
    | functionCall
    ;

functionCall
    : functionName LPAREN (valueExpression (COMMA valueExpression)*)? RPAREN
    ;

functionName
    : KW_UPPER | KW_LOWER | KW_TRIM | KW_LENGTH | KW_REPLACE | KW_CONCAT
    | KW_TO_NUMBER | KW_TO_STRING | KW_ROUND | KW_COALESCE
    | KW_ADD | KW_SUB | KW_MUL | KW_DIV
    ;

whereClause
    : KW_WHERE condition
    ;

condition
    : conditionAnd (OP_OR conditionAnd)*
    ;

conditionAnd
    : conditionNot (OP_AND conditionNot)*
    ;

conditionNot
    : OP_NOT conditionNot
    | conditionPrimary
    ;

conditionPrimary
    : comparison
    | inPredicate
    | containsPredicate
    | nullPredicate
    | LPAREN condition RPAREN
    ;

inPredicate
    : operand=expression OP_IN LPAREN inLiteral (COMMA inLiteral)* RPAREN
    ;

inLiteral
    : NUMBER
    | STRING
    ;

containsPredicate
    : left=expression OP_CONTAINS right=expression
    ;

nullPredicate
    : operand=expression KW_IS OP_NOT? KW_NULL
    ;

comparison
    : left=expression relOp right=expression
    ;

relOp
    : OP_EQ
    | OP_NEQ
    | OP_LT
    | OP_LE
    | OP_GT
    | OP_GE
    ;

expression
    : fieldReference # IdExpr
    | NUMBER    # NumberExpr
    | STRING    # StringExpr
    ;

selectClause
    : KW_SELECT KW_DISTINCT? selectItem (COMMA selectItem)*
    ;

selectItem
    : field=fieldReference (KW_AS alias=ID)?
    ;

orderByClause
    : KW_ORDER KW_BY orderItem (COMMA orderItem)*
    ;

orderItem
    : field=fieldReference (KW_ASC | KW_DESC)?
    ;

groupByClause
    : KW_GROUP KW_BY groupItem (COMMA groupItem)*
    ;

groupItem
    : field=fieldReference (KW_AS alias=ID)?
    ;

aggregateClause
    : KW_AGGREGATE LBRACE aggregateDef (COMMA aggregateDef)* RBRACE
    ;

aggregateDef
    : alias=ID COLON aggregateCall
    ;

aggregateCall
    : aggregateName LPAREN aggregateArgument RPAREN
    ;

aggregateName
    : KW_COUNT | KW_SUM | KW_AVG | KW_MIN | KW_MAX
    ;

aggregateArgument
    : STAR
    | fieldReference
    ;

havingClause
    : KW_HAVING condition
    ;

limitClause
    : KW_LIMIT limitValue=NUMBER (KW_OFFSET offsetValue=NUMBER)?
    ;

exportClause
    : KW_EXPORT KW_AS format KW_TO path=STRING SEMICOLON
    ;

format
    : KW_JSON
    | KW_CSV
    ;
