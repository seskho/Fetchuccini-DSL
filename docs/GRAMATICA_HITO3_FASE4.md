# Gramática de Fetchuccini en la Fase 4

La gramática completa vigente reside en `grammar/FetchucciniLexer.g4` y `grammar/FetchucciniParser.g4`. ANTLR 4.13.2 genera automáticamente los tres módulos Python. `scripts/generate_antlr.py --check` compara los artefactos byte por byte.

## Vocabulario y conteos

El lexer tiene **78 tokens significativos**. Se conservan los 76 anteriores y se incorporan únicamente `KW_PAGINATE` y `KW_NEXT`. `KW_MAX` es el mismo token utilizado por la agregación MAX. `WS`, `COMMENT`, el fragmento `ESC_SEQ` y `EOF` no forman parte del recuento significativo.

| Medida | Cantidad |
| --- | ---: |
| Tokens significativos | 78 |
| Reglas del parser ANTLR | 47 |
| No terminales de la BNF expandida | 80 |
| Producciones individuales numeradas | 150 |

La diferencia entre reglas ANTLR y producciones BNF procede de desarrollar las alternativas, opciones y repeticiones. Los conteos se comprobaron contra los nombres de regla reales y las producciones de este documento.

Las palabras reservadas distinguen mayúsculas. `PAGINATE` y `NEXT` son reservadas, mientras `paginate`, `next` y `NEXT_PAGE` son identificadores. NUMBER conserva el signo negativo y los decimales, aunque S20 exige una escritura entera positiva para MAX. Se mantienen las cadenas, escapes y comentarios del lenguaje anterior.

Los vocabularios `RESERVED_IDENTIFIERS_V1`, `V2`, `V3` y `V4` conservan la semántica de cada artefacto histórico. Un FIR v3 con un alias NEXT sigue siendo válido. Recompilar una fuente con ese alias puede exigir renombrarlo conforme al lexer vigente.

## Modalidades y orden de cláusulas

La consulta tradicional tiene la siguiente estructura.

```text
FETCH PAGINATE? EACH? EXTRACT
DERIVE? WHERE? GROUP BY? AGGREGATE? HAVING?
SELECT? ORDER BY? LIMIT? EXPORT
```

Cada bloque de una consulta con fuentes nombradas puede paginar de forma independiente.

```text
SOURCE nombre { FETCH PAGINATE? EACH? EXTRACT }
SOURCE ...
FROM JOIN*
DERIVE? WHERE? GROUP BY? AGGREGATE? HAVING?
SELECT? ORDER BY? LIMIT? EXPORT
```

PAGINATE aparece inmediatamente después de FETCH. Solo se permite una configuración por fuente. No puede aparecer después de EACH o EXTRACT, ni en el nivel exterior de una consulta SOURCE. Ambos modos comparten las operaciones posteriores y el EXPORT terminado en punto y coma.

La regla nueva es `paginateClause`. Se modifican `query` y `sourceBlock` para incluir su aparición opcional. Las 46 reglas anteriores permanecen con la misma función.

```antlr
paginateClause
    : KW_PAGINATE KW_NEXT selector=STRING KW_MAX maxPages=NUMBER
    ;
```

El parser admite el token NUMBER completo para que escrituras como MAX 2.0 o MAX -1 se rechacen en semántica con S20. El rango permitido es de una a veinte páginas e incluye la página inicial. El límite de navegación es independiente de LIMIT y OFFSET, que afectan registros exportados.

## Precedencia y restricciones conservadas

La precedencia continúa siendo paréntesis, comparaciones y predicados, NOT, AND y OR. WHERE y HAVING comparten la misma gramática de condiciones. DERIVE conserva las funciones escalares y AGGREGATE conserva las cinco funciones de agregación.

Las referencias siguen admitiendo uno o dos identificadores separados por DOT. STAR solo aparece como argumento de agregación y su uso semánticamente válido es COUNT(*). No se introduce SELECT *, aritmética infija, navegación mediante patrones de URL, formularios ni JavaScript.

## GLC equivalente en BNF

Se define `G = (N, T, P, <program>)`. El símbolo inicial es `<program>`. T contiene los 78 tipos de token significativos y EOF como marcador técnico de fin de entrada. EOF no representa un carácter que el usuario escriba. ε representa la cadena vacía.

### Terminales

```text
EOF, KW_SOURCE, ID, LBRACE, RBRACE, KW_FROM, KW_ON, KW_JOIN, KW_INNER, KW_LEFT, DOT, KW_PAGINATE, KW_NEXT, STRING, KW_MAX, NUMBER, KW_FETCH, KW_EACH, KW_EXTRACT, COMMA, COLON, KW_AS, KW_NUMBER, KW_STRING, KW_TEXT, KW_ATTR, LPAREN, RPAREN, KW_REGEX, KW_DERIVE, KW_UPPER, KW_LOWER, KW_TRIM, KW_LENGTH, KW_REPLACE, KW_CONCAT, KW_TO_NUMBER, KW_TO_STRING, KW_ROUND, KW_COALESCE, KW_ADD, KW_SUB, KW_MUL, KW_DIV, KW_WHERE, OP_OR, OP_AND, OP_NOT, OP_IN, OP_CONTAINS, KW_IS, KW_NULL, OP_EQ, OP_NEQ, OP_LT, OP_LE, OP_GT, OP_GE, KW_GROUP, KW_BY, KW_AGGREGATE, KW_COUNT, KW_SUM, KW_AVG, KW_MIN, STAR, KW_HAVING, KW_SELECT, KW_DISTINCT, KW_ORDER, KW_ASC, KW_DESC, KW_LIMIT, KW_OFFSET, KW_EXPORT, KW_TO, SEMICOLON, KW_JSON, KW_CSV
```

### No terminales

```text
program, query, queryHead, singleSourceQuery, namedSourcesQuery, sourceTail, joinTail, sourceBlock, fromClause, joinClause, joinType, fieldReference, qualificationOpt, paginateOpt, paginateClause, fetchClause, eachOpt, eachClause, extractClause, fieldList, fieldTail, fieldDef, typeOpt, typeAnnotation, extractor, deriveOpt, deriveClause, deriveTail, deriveDef, valueExpression, functionCall, argumentOpt, argumentTail, functionName, whereOpt, whereClause, condition, orTail, conditionAnd, andTail, conditionNot, conditionPrimary, inPredicate, inTail, inLiteral, containsPredicate, nullPredicate, nullNotOpt, comparison, relOp, expression, groupOpt, groupByClause, groupTail, groupItem, aggregateOpt, aggregateClause, aggregateTail, aggregateDef, aggregateCall, aggregateName, aggregateArgument, havingOpt, havingClause, selectOpt, selectClause, distinctOpt, selectTail, selectItem, aliasOpt, orderOpt, orderByClause, orderTail, orderItem, directionOpt, limitOpt, limitClause, offsetOpt, exportClause, format
```

### Producciones

```bnf
[001] <program> ::= <query> EOF
[002] <query> ::= <queryHead> <deriveOpt> <whereOpt> <groupOpt> <aggregateOpt> <havingOpt> <selectOpt> <orderOpt> <limitOpt> <exportClause>
[003] <queryHead> ::= <singleSourceQuery>
[004] <queryHead> ::= <namedSourcesQuery>
[005] <singleSourceQuery> ::= <fetchClause> <paginateOpt> <eachOpt> <extractClause>
[006] <namedSourcesQuery> ::= <sourceBlock> <sourceTail> <fromClause> <joinTail>
[007] <sourceTail> ::= <sourceBlock> <sourceTail>
[008] <sourceTail> ::= ε
[009] <joinTail> ::= <joinClause> <joinTail>
[010] <joinTail> ::= ε
[011] <sourceBlock> ::= KW_SOURCE ID LBRACE <fetchClause> <paginateOpt> <eachOpt> <extractClause> RBRACE
[012] <fromClause> ::= KW_FROM ID
[013] <joinClause> ::= <joinType> ID KW_ON <fieldReference> <relOp> <fieldReference>
[014] <joinType> ::= KW_JOIN
[015] <joinType> ::= KW_INNER KW_JOIN
[016] <joinType> ::= KW_LEFT KW_JOIN
[017] <fieldReference> ::= ID <qualificationOpt>
[018] <qualificationOpt> ::= DOT ID
[019] <qualificationOpt> ::= ε
[020] <paginateOpt> ::= <paginateClause>
[021] <paginateOpt> ::= ε
[022] <paginateClause> ::= KW_PAGINATE KW_NEXT STRING KW_MAX NUMBER
[023] <fetchClause> ::= KW_FETCH STRING
[024] <eachOpt> ::= <eachClause>
[025] <eachOpt> ::= ε
[026] <eachClause> ::= KW_EACH STRING
[027] <extractClause> ::= KW_EXTRACT LBRACE <fieldList> RBRACE
[028] <fieldList> ::= <fieldDef> <fieldTail>
[029] <fieldTail> ::= COMMA <fieldDef> <fieldTail>
[030] <fieldTail> ::= ε
[031] <fieldDef> ::= ID COLON <extractor> KW_FROM STRING <typeOpt>
[032] <typeOpt> ::= <typeAnnotation>
[033] <typeOpt> ::= ε
[034] <typeAnnotation> ::= KW_AS KW_NUMBER
[035] <typeAnnotation> ::= KW_AS KW_STRING
[036] <extractor> ::= KW_TEXT
[037] <extractor> ::= KW_ATTR LPAREN STRING RPAREN
[038] <extractor> ::= KW_REGEX LPAREN STRING RPAREN
[039] <deriveOpt> ::= <deriveClause>
[040] <deriveOpt> ::= ε
[041] <deriveClause> ::= KW_DERIVE LBRACE <deriveDef> <deriveTail> RBRACE
[042] <deriveTail> ::= COMMA <deriveDef> <deriveTail>
[043] <deriveTail> ::= ε
[044] <deriveDef> ::= ID COLON <valueExpression>
[045] <valueExpression> ::= <expression>
[046] <valueExpression> ::= <functionCall>
[047] <functionCall> ::= <functionName> LPAREN <argumentOpt> RPAREN
[048] <argumentOpt> ::= <valueExpression> <argumentTail>
[049] <argumentOpt> ::= ε
[050] <argumentTail> ::= COMMA <valueExpression> <argumentTail>
[051] <argumentTail> ::= ε
[052] <functionName> ::= KW_UPPER
[053] <functionName> ::= KW_LOWER
[054] <functionName> ::= KW_TRIM
[055] <functionName> ::= KW_LENGTH
[056] <functionName> ::= KW_REPLACE
[057] <functionName> ::= KW_CONCAT
[058] <functionName> ::= KW_TO_NUMBER
[059] <functionName> ::= KW_TO_STRING
[060] <functionName> ::= KW_ROUND
[061] <functionName> ::= KW_COALESCE
[062] <functionName> ::= KW_ADD
[063] <functionName> ::= KW_SUB
[064] <functionName> ::= KW_MUL
[065] <functionName> ::= KW_DIV
[066] <whereOpt> ::= <whereClause>
[067] <whereOpt> ::= ε
[068] <whereClause> ::= KW_WHERE <condition>
[069] <condition> ::= <conditionAnd> <orTail>
[070] <orTail> ::= OP_OR <conditionAnd> <orTail>
[071] <orTail> ::= ε
[072] <conditionAnd> ::= <conditionNot> <andTail>
[073] <andTail> ::= OP_AND <conditionNot> <andTail>
[074] <andTail> ::= ε
[075] <conditionNot> ::= OP_NOT <conditionNot>
[076] <conditionNot> ::= <conditionPrimary>
[077] <conditionPrimary> ::= <comparison>
[078] <conditionPrimary> ::= <inPredicate>
[079] <conditionPrimary> ::= <containsPredicate>
[080] <conditionPrimary> ::= <nullPredicate>
[081] <conditionPrimary> ::= LPAREN <condition> RPAREN
[082] <inPredicate> ::= <expression> OP_IN LPAREN <inLiteral> <inTail> RPAREN
[083] <inTail> ::= COMMA <inLiteral> <inTail>
[084] <inTail> ::= ε
[085] <inLiteral> ::= NUMBER
[086] <inLiteral> ::= STRING
[087] <containsPredicate> ::= <expression> OP_CONTAINS <expression>
[088] <nullPredicate> ::= <expression> KW_IS <nullNotOpt> KW_NULL
[089] <nullNotOpt> ::= OP_NOT
[090] <nullNotOpt> ::= ε
[091] <comparison> ::= <expression> <relOp> <expression>
[092] <relOp> ::= OP_EQ
[093] <relOp> ::= OP_NEQ
[094] <relOp> ::= OP_LT
[095] <relOp> ::= OP_LE
[096] <relOp> ::= OP_GT
[097] <relOp> ::= OP_GE
[098] <expression> ::= <fieldReference>
[099] <expression> ::= NUMBER
[100] <expression> ::= STRING
[101] <groupOpt> ::= <groupByClause>
[102] <groupOpt> ::= ε
[103] <groupByClause> ::= KW_GROUP KW_BY <groupItem> <groupTail>
[104] <groupTail> ::= COMMA <groupItem> <groupTail>
[105] <groupTail> ::= ε
[106] <groupItem> ::= <fieldReference> <aliasOpt>
[107] <aggregateOpt> ::= <aggregateClause>
[108] <aggregateOpt> ::= ε
[109] <aggregateClause> ::= KW_AGGREGATE LBRACE <aggregateDef> <aggregateTail> RBRACE
[110] <aggregateTail> ::= COMMA <aggregateDef> <aggregateTail>
[111] <aggregateTail> ::= ε
[112] <aggregateDef> ::= ID COLON <aggregateCall>
[113] <aggregateCall> ::= <aggregateName> LPAREN <aggregateArgument> RPAREN
[114] <aggregateName> ::= KW_COUNT
[115] <aggregateName> ::= KW_SUM
[116] <aggregateName> ::= KW_AVG
[117] <aggregateName> ::= KW_MIN
[118] <aggregateName> ::= KW_MAX
[119] <aggregateArgument> ::= STAR
[120] <aggregateArgument> ::= <fieldReference>
[121] <havingOpt> ::= <havingClause>
[122] <havingOpt> ::= ε
[123] <havingClause> ::= KW_HAVING <condition>
[124] <selectOpt> ::= <selectClause>
[125] <selectOpt> ::= ε
[126] <selectClause> ::= KW_SELECT <distinctOpt> <selectItem> <selectTail>
[127] <distinctOpt> ::= KW_DISTINCT
[128] <distinctOpt> ::= ε
[129] <selectTail> ::= COMMA <selectItem> <selectTail>
[130] <selectTail> ::= ε
[131] <selectItem> ::= <fieldReference> <aliasOpt>
[132] <aliasOpt> ::= KW_AS ID
[133] <aliasOpt> ::= ε
[134] <orderOpt> ::= <orderByClause>
[135] <orderOpt> ::= ε
[136] <orderByClause> ::= KW_ORDER KW_BY <orderItem> <orderTail>
[137] <orderTail> ::= COMMA <orderItem> <orderTail>
[138] <orderTail> ::= ε
[139] <orderItem> ::= <fieldReference> <directionOpt>
[140] <directionOpt> ::= KW_ASC
[141] <directionOpt> ::= KW_DESC
[142] <directionOpt> ::= ε
[143] <limitOpt> ::= <limitClause>
[144] <limitOpt> ::= ε
[145] <limitClause> ::= KW_LIMIT NUMBER <offsetOpt>
[146] <offsetOpt> ::= KW_OFFSET NUMBER
[147] <offsetOpt> ::= ε
[148] <exportClause> ::= KW_EXPORT KW_AS <format> KW_TO STRING SEMICOLON
[149] <format> ::= KW_JSON
[150] <format> ::= KW_CSV
```

## Correspondencia BNF y EBNF

| Expresión del parser | Desarrollo en BNF |
| --- | --- |
| `paginateClause?` | `paginateOpt ::= paginateClause` o `ε` |
| `fetchClause paginateClause? eachClause? extractClause` | Cabecera tradicional con `paginateOpt` y `eachOpt` |
| `sourceBlock+` | Primer bloque obligatorio y `sourceTail` recursivo |
| `joinClause*` | `joinTail` con alternativa vacía |
| `item (COMMA item)*` | Primer elemento y auxiliar de cola |
| `ID (DOT ID)?` | `fieldReference` y `qualificationOpt` |
| Cláusula opcional | Auxiliar correspondiente con dos alternativas |

`queryHead`, `singleSourceQuery` y `namedSourcesQuery` descomponen la alternativa que el parser real conserva dentro de query. Los auxiliares de cola eliminan los operadores EBNF y no añaden construcciones al lenguaje. Cada alternativa de la BNF tiene su propia numeración.

## Ejemplo y derivación tradicional

```text
FETCH "https://example.com/catalogo"
PAGINATE NEXT "a.next" MAX 3
EACH "article"
EXTRACT { titulo: text FROM "h1" AS STRING }
EXPORT AS JSON TO "datos.json";
```

La derivación se abrevia mediante ⇒* para varias sustituciones.

```text
<program>
⇒ <query> EOF
⇒* <queryHead> <exportClause> EOF
⇒ <singleSourceQuery> <exportClause> EOF
⇒ <fetchClause> <paginateOpt> <eachOpt> <extractClause> <exportClause> EOF
⇒ <fetchClause> <paginateClause> <eachOpt> <extractClause> <exportClause> EOF
⇒* KW_FETCH STRING KW_PAGINATE KW_NEXT STRING KW_MAX NUMBER
   KW_EACH STRING KW_EXTRACT LBRACE ID COLON KW_TEXT KW_FROM STRING
   KW_AS KW_STRING RBRACE KW_EXPORT KW_AS KW_JSON KW_TO STRING SEMICOLON EOF
```

Se seleccionan ε para las cláusulas de procesamiento ausentes y las colas de listas. Los tokens STRING, NUMBER e ID se sustituyen por los lexemas del ejemplo.

## Ejemplo dentro de SOURCE

```text
SOURCE catalogo {
    FETCH "https://example.com/catalogo"
    PAGINATE NEXT "a.next" MAX 2
    EXTRACT { titulo: text FROM "h1" AS STRING }
}
FROM catalogo
SELECT catalogo.titulo AS titulo
EXPORT AS JSON TO "datos.json";
```

```text
<queryHead>
⇒ <namedSourcesQuery>
⇒ <sourceBlock> <sourceTail> <fromClause> <joinTail>
⇒* KW_SOURCE ID LBRACE <fetchClause> <paginateOpt> <eachOpt>
   <extractClause> RBRACE KW_FROM ID
⇒* KW_SOURCE ID LBRACE KW_FETCH STRING
   KW_PAGINATE KW_NEXT STRING KW_MAX NUMBER <extractClause> RBRACE KW_FROM ID
```

En esta cabecera se eligen las alternativas vacías de sourceTail, joinTail y eachOpt. Las cláusulas posteriores se desarrollan con las mismas producciones que en la modalidad tradicional.

## Verificación reproducible

```powershell
.\.venv\Scripts\python.exe scripts/generate_antlr.py --check
.\.venv\Scripts\python.exe -m pytest tests/test_pagination_frontend.py tests/test_ir_v4.py -q
```

Los casos nuevos comprueban reconocimiento, orden, alcance, posiciones, validación S20 y vocabularios históricos. El archivo `tests/invalid/S20_paginacion_invalida.wf` supera lexer y parser antes de fallar semánticamente.
