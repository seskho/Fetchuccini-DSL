# Gramática de Fetchuccini en la Fase 3

Las especificaciones ejecutables son `grammar/FetchucciniLexer.g4` y `grammar/FetchucciniParser.g4`. Los tres módulos Python se generan automáticamente con ANTLR 4.13.2 mediante `scripts/generate_antlr.py`. La opción `--check` compara los artefactos byte por byte.

## Vocabulario y conteos

El lexer tiene **76 tokens significativos**. Conserva los 61 de la Fase 2 y añade 13 palabras reservadas y dos delimitadores. `FROM`, `BY` y `AS` ya existían.

| Grupo | Incorporaciones | Cantidad |
| --- | --- | ---: |
| Fuentes y uniones | `KW_SOURCE`, `KW_JOIN`, `KW_INNER`, `KW_LEFT`, `KW_ON` | 5 |
| Agrupación y agregación | `KW_GROUP`, `KW_AGGREGATE`, `KW_COUNT`, `KW_SUM`, `KW_AVG`, `KW_MIN`, `KW_MAX`, `KW_HAVING` | 8 |
| Puntuación | `DOT`, `STAR` | 2 |

`WS`, `COMMENT`, el fragmento `ESC_SEQ` y el marcador `EOF` no se cuentan como tokens significativos. El parser tiene **46 reglas ANTLR**. La BNF desarrollada a continuación contiene **78 no terminales y 147 producciones individuales**. Los auxiliares que eliminan opciones y repeticiones explican la diferencia entre ambos recuentos.

Se conserva la distinción entre `KW_NUMBER` y `NUMBER`, y entre `KW_STRING` y `STRING`. `NUMBER` admite números negativos y decimales. La coincidencia más larga reconoce `-2.5` como un solo número, mientras `productos.codigo` produce `ID DOT ID`. `SOURCE` es palabra reservada y `source` y `SOURCES` son identificadores.

Las reservadas históricas permanecen separadas en `RESERVED_IDENTIFIERS_V1`, `RESERVED_IDENTIFIERS_V2` y `RESERVED_IDENTIFIERS_V3`. El compilador de fuentes utiliza la versión vigente. Un FIR histórico mantiene las reglas de su versión aunque contenga un alias como `SOURCE` o `SUM`, que antes podía ser un identificador. Recompilar ese código puede requerir renombrarlo.

## Modalidades y orden

La consulta tradicional conserva su cabecera y añade las operaciones agrupadas.

```text
FETCH EACH? EXTRACT
DERIVE? WHERE? GROUP BY? AGGREGATE? HAVING?
SELECT? ORDER BY? LIMIT? EXPORT
```

La modalidad de fuentes nombradas utiliza una cabecera alternativa y comparte todas las operaciones posteriores.

```text
SOURCE+ FROM JOIN*
DERIVE? WHERE? GROUP BY? AGGREGATE? HAVING?
SELECT? ORDER BY? LIMIT? EXPORT
```

Cada `SOURCE` contiene un `FETCH`, un `EACH` opcional y un `EXTRACT`. Los bloques se declaran antes de `FROM`. No admiten `DERIVE`, uniones ni exportación interna. El parser exige una única aparición de cada cláusula posterior, en el orden mostrado.

`fieldReference` reconoce uno o dos identificadores separados por punto. Se utiliza en expresiones, claves de unión, agrupación, agregaciones, proyección y ordenamiento. No representa objetos anidados y rechaza referencias con tres segmentos.

## Reglas nuevas y modificadas

Se añaden `sourceBlock`, `fromClause`, `joinClause`, `joinType`, `fieldReference`, `groupByClause`, `groupItem`, `aggregateClause`, `aggregateDef`, `aggregateCall`, `aggregateName`, `aggregateArgument` y `havingClause`.

Se modifica `query` para elegir la cabecera tradicional o la modalidad `SOURCE` y para ubicar `GROUP BY`, `AGGREGATE` y `HAVING`. `expression`, `selectItem` y `orderItem` incorporan referencias cualificadas. Las etiquetas históricas `IdExpr`, `NumberExpr` y `StringExpr` se conservan.

La gramática admite operadores relacionales en `JOIN` para que un operador distinto de `==` produzca S14. También admite claves sin cualificar, rechazadas por S14. Las condiciones compuestas y las claves literales no pertenecen a la sintaxis de esta fase.

`aggregateArgument` permite `STAR` para que `SUM(*)` y otras combinaciones incorrectas puedan producir S16. Solo `COUNT(*)` es semánticamente válido. `STAR` no habilita `SELECT *` ni aritmética infija. Las llamadas escalares y agregadas permanecen separadas.

## Precedencia

Los predicados se forman antes de la negación. El orden de mayor a menor precedencia es agrupación mediante paréntesis, comparaciones y predicados, `NOT`, `AND` y `OR`. `WHERE` y `HAVING` reutilizan exactamente las mismas reglas de condición.

```text
A == 1 OR NOT B == 2 AND C == 3
⇒ (A == 1) OR ((NOT (B == 2)) AND (C == 3))
```

Las funciones escalares se anidan mediante sus argumentos, sin añadir operadores infijos. `HAVING` se reconoce sintácticamente incluso sin agrupación, pero la semántica lo rechaza con S17. La existencia de campos, las ambigüedades, los límites de fuentes y la compatibilidad de tipos se comprueban después del parser.

## GLC equivalente en BNF

Se define `G = (N, T, P, <program>)`. `N` es el conjunto de no terminales listado a continuación. `T` contiene los 76 tipos de token significativos y `EOF` como marcador técnico de fin de entrada. Este marcador no corresponde a un carácter escrito por el usuario. `P` es el conjunto de producciones numeradas y `ε` representa la cadena vacía.

### Terminales

```text
EOF, KW_SOURCE, ID, LBRACE, RBRACE, KW_FROM, KW_ON, KW_JOIN, KW_INNER, KW_LEFT, DOT, KW_FETCH, STRING, KW_EACH, KW_EXTRACT, COMMA, COLON, KW_AS, KW_NUMBER, KW_STRING, KW_TEXT, KW_ATTR, LPAREN, RPAREN, KW_REGEX, KW_DERIVE, KW_UPPER, KW_LOWER, KW_TRIM, KW_LENGTH, KW_REPLACE, KW_CONCAT, KW_TO_NUMBER, KW_TO_STRING, KW_ROUND, KW_COALESCE, KW_ADD, KW_SUB, KW_MUL, KW_DIV, KW_WHERE, OP_OR, OP_AND, OP_NOT, OP_IN, NUMBER, OP_CONTAINS, KW_IS, KW_NULL, OP_EQ, OP_NEQ, OP_LT, OP_LE, OP_GT, OP_GE, KW_GROUP, KW_BY, KW_AGGREGATE, KW_COUNT, KW_SUM, KW_AVG, KW_MIN, KW_MAX, STAR, KW_HAVING, KW_SELECT, KW_DISTINCT, KW_ORDER, KW_ASC, KW_DESC, KW_LIMIT, KW_OFFSET, KW_EXPORT, KW_TO, SEMICOLON, KW_JSON, KW_CSV
```

### No terminales

```text
program, query, queryHead, singleSourceQuery, namedSourcesQuery, sourceTail, joinTail, sourceBlock, fromClause, joinClause, joinType, fieldReference, qualificationOpt, fetchClause, eachOpt, eachClause, extractClause, fieldList, fieldTail, fieldDef, typeOpt, typeAnnotation, extractor, deriveOpt, deriveClause, deriveTail, deriveDef, valueExpression, functionCall, argumentOpt, argumentTail, functionName, whereOpt, whereClause, condition, orTail, conditionAnd, andTail, conditionNot, conditionPrimary, inPredicate, inTail, inLiteral, containsPredicate, nullPredicate, nullNotOpt, comparison, relOp, expression, groupOpt, groupByClause, groupTail, groupItem, aggregateOpt, aggregateClause, aggregateTail, aggregateDef, aggregateCall, aggregateName, aggregateArgument, havingOpt, havingClause, selectOpt, selectClause, distinctOpt, selectTail, selectItem, aliasOpt, orderOpt, orderByClause, orderTail, orderItem, directionOpt, limitOpt, limitClause, offsetOpt, exportClause, format
```

### Producciones

Cada alternativa tiene un número propio. Los nombres de tokens corresponden al lexer y los nombres entre ángulos corresponden a no terminales.

```bnf
[001] <program> ::= <query> EOF
[002] <query> ::= <queryHead> <deriveOpt> <whereOpt> <groupOpt> <aggregateOpt> <havingOpt> <selectOpt> <orderOpt> <limitOpt> <exportClause>
[003] <queryHead> ::= <singleSourceQuery>
[004] <queryHead> ::= <namedSourcesQuery>
[005] <singleSourceQuery> ::= <fetchClause> <eachOpt> <extractClause>
[006] <namedSourcesQuery> ::= <sourceBlock> <sourceTail> <fromClause> <joinTail>
[007] <sourceTail> ::= <sourceBlock> <sourceTail>
[008] <sourceTail> ::= ε
[009] <joinTail> ::= <joinClause> <joinTail>
[010] <joinTail> ::= ε
[011] <sourceBlock> ::= KW_SOURCE ID LBRACE <fetchClause> <eachOpt> <extractClause> RBRACE
[012] <fromClause> ::= KW_FROM ID
[013] <joinClause> ::= <joinType> ID KW_ON <fieldReference> <relOp> <fieldReference>
[014] <joinType> ::= KW_JOIN
[015] <joinType> ::= KW_INNER KW_JOIN
[016] <joinType> ::= KW_LEFT KW_JOIN
[017] <fieldReference> ::= ID <qualificationOpt>
[018] <qualificationOpt> ::= DOT ID
[019] <qualificationOpt> ::= ε
[020] <fetchClause> ::= KW_FETCH STRING
[021] <eachOpt> ::= <eachClause>
[022] <eachOpt> ::= ε
[023] <eachClause> ::= KW_EACH STRING
[024] <extractClause> ::= KW_EXTRACT LBRACE <fieldList> RBRACE
[025] <fieldList> ::= <fieldDef> <fieldTail>
[026] <fieldTail> ::= COMMA <fieldDef> <fieldTail>
[027] <fieldTail> ::= ε
[028] <fieldDef> ::= ID COLON <extractor> KW_FROM STRING <typeOpt>
[029] <typeOpt> ::= <typeAnnotation>
[030] <typeOpt> ::= ε
[031] <typeAnnotation> ::= KW_AS KW_NUMBER
[032] <typeAnnotation> ::= KW_AS KW_STRING
[033] <extractor> ::= KW_TEXT
[034] <extractor> ::= KW_ATTR LPAREN STRING RPAREN
[035] <extractor> ::= KW_REGEX LPAREN STRING RPAREN
[036] <deriveOpt> ::= <deriveClause>
[037] <deriveOpt> ::= ε
[038] <deriveClause> ::= KW_DERIVE LBRACE <deriveDef> <deriveTail> RBRACE
[039] <deriveTail> ::= COMMA <deriveDef> <deriveTail>
[040] <deriveTail> ::= ε
[041] <deriveDef> ::= ID COLON <valueExpression>
[042] <valueExpression> ::= <expression>
[043] <valueExpression> ::= <functionCall>
[044] <functionCall> ::= <functionName> LPAREN <argumentOpt> RPAREN
[045] <argumentOpt> ::= <valueExpression> <argumentTail>
[046] <argumentOpt> ::= ε
[047] <argumentTail> ::= COMMA <valueExpression> <argumentTail>
[048] <argumentTail> ::= ε
[049] <functionName> ::= KW_UPPER
[050] <functionName> ::= KW_LOWER
[051] <functionName> ::= KW_TRIM
[052] <functionName> ::= KW_LENGTH
[053] <functionName> ::= KW_REPLACE
[054] <functionName> ::= KW_CONCAT
[055] <functionName> ::= KW_TO_NUMBER
[056] <functionName> ::= KW_TO_STRING
[057] <functionName> ::= KW_ROUND
[058] <functionName> ::= KW_COALESCE
[059] <functionName> ::= KW_ADD
[060] <functionName> ::= KW_SUB
[061] <functionName> ::= KW_MUL
[062] <functionName> ::= KW_DIV
[063] <whereOpt> ::= <whereClause>
[064] <whereOpt> ::= ε
[065] <whereClause> ::= KW_WHERE <condition>
[066] <condition> ::= <conditionAnd> <orTail>
[067] <orTail> ::= OP_OR <conditionAnd> <orTail>
[068] <orTail> ::= ε
[069] <conditionAnd> ::= <conditionNot> <andTail>
[070] <andTail> ::= OP_AND <conditionNot> <andTail>
[071] <andTail> ::= ε
[072] <conditionNot> ::= OP_NOT <conditionNot>
[073] <conditionNot> ::= <conditionPrimary>
[074] <conditionPrimary> ::= <comparison>
[075] <conditionPrimary> ::= <inPredicate>
[076] <conditionPrimary> ::= <containsPredicate>
[077] <conditionPrimary> ::= <nullPredicate>
[078] <conditionPrimary> ::= LPAREN <condition> RPAREN
[079] <inPredicate> ::= <expression> OP_IN LPAREN <inLiteral> <inTail> RPAREN
[080] <inTail> ::= COMMA <inLiteral> <inTail>
[081] <inTail> ::= ε
[082] <inLiteral> ::= NUMBER
[083] <inLiteral> ::= STRING
[084] <containsPredicate> ::= <expression> OP_CONTAINS <expression>
[085] <nullPredicate> ::= <expression> KW_IS <nullNotOpt> KW_NULL
[086] <nullNotOpt> ::= OP_NOT
[087] <nullNotOpt> ::= ε
[088] <comparison> ::= <expression> <relOp> <expression>
[089] <relOp> ::= OP_EQ
[090] <relOp> ::= OP_NEQ
[091] <relOp> ::= OP_LT
[092] <relOp> ::= OP_LE
[093] <relOp> ::= OP_GT
[094] <relOp> ::= OP_GE
[095] <expression> ::= <fieldReference>
[096] <expression> ::= NUMBER
[097] <expression> ::= STRING
[098] <groupOpt> ::= <groupByClause>
[099] <groupOpt> ::= ε
[100] <groupByClause> ::= KW_GROUP KW_BY <groupItem> <groupTail>
[101] <groupTail> ::= COMMA <groupItem> <groupTail>
[102] <groupTail> ::= ε
[103] <groupItem> ::= <fieldReference> <aliasOpt>
[104] <aggregateOpt> ::= <aggregateClause>
[105] <aggregateOpt> ::= ε
[106] <aggregateClause> ::= KW_AGGREGATE LBRACE <aggregateDef> <aggregateTail> RBRACE
[107] <aggregateTail> ::= COMMA <aggregateDef> <aggregateTail>
[108] <aggregateTail> ::= ε
[109] <aggregateDef> ::= ID COLON <aggregateCall>
[110] <aggregateCall> ::= <aggregateName> LPAREN <aggregateArgument> RPAREN
[111] <aggregateName> ::= KW_COUNT
[112] <aggregateName> ::= KW_SUM
[113] <aggregateName> ::= KW_AVG
[114] <aggregateName> ::= KW_MIN
[115] <aggregateName> ::= KW_MAX
[116] <aggregateArgument> ::= STAR
[117] <aggregateArgument> ::= <fieldReference>
[118] <havingOpt> ::= <havingClause>
[119] <havingOpt> ::= ε
[120] <havingClause> ::= KW_HAVING <condition>
[121] <selectOpt> ::= <selectClause>
[122] <selectOpt> ::= ε
[123] <selectClause> ::= KW_SELECT <distinctOpt> <selectItem> <selectTail>
[124] <distinctOpt> ::= KW_DISTINCT
[125] <distinctOpt> ::= ε
[126] <selectTail> ::= COMMA <selectItem> <selectTail>
[127] <selectTail> ::= ε
[128] <selectItem> ::= <fieldReference> <aliasOpt>
[129] <aliasOpt> ::= KW_AS ID
[130] <aliasOpt> ::= ε
[131] <orderOpt> ::= <orderByClause>
[132] <orderOpt> ::= ε
[133] <orderByClause> ::= KW_ORDER KW_BY <orderItem> <orderTail>
[134] <orderTail> ::= COMMA <orderItem> <orderTail>
[135] <orderTail> ::= ε
[136] <orderItem> ::= <fieldReference> <directionOpt>
[137] <directionOpt> ::= KW_ASC
[138] <directionOpt> ::= KW_DESC
[139] <directionOpt> ::= ε
[140] <limitOpt> ::= <limitClause>
[141] <limitOpt> ::= ε
[142] <limitClause> ::= KW_LIMIT NUMBER <offsetOpt>
[143] <offsetOpt> ::= KW_OFFSET NUMBER
[144] <offsetOpt> ::= ε
[145] <exportClause> ::= KW_EXPORT KW_AS <format> KW_TO STRING SEMICOLON
[146] <format> ::= KW_JSON
[147] <format> ::= KW_CSV
```

## Correspondencia entre BNF y ANTLR

| Expresión EBNF de ANTLR | Desarrollo utilizado |
| --- | --- |
| `eachClause?` | `eachOpt ::= eachClause` o `ε` |
| `sourceBlock+` | Un `sourceBlock` obligatorio y `sourceTail` recursivo |
| `joinClause*` | `joinTail ::= joinClause joinTail` o `ε` |
| `ID (DOT ID)?` | `fieldReference ::= ID qualificationOpt` |
| `item (COMMA item)*` | Un primer elemento y un auxiliar de cola con alternativa `ε` |
| `groupByClause?`, `aggregateClause?`, `havingClause?` | Los auxiliares `groupOpt`, `aggregateOpt` y `havingOpt` |
| `KW_ASC \| KW_DESC` opcional | Tres producciones de `directionOpt` |
| Argumentos opcionales de función | `argumentOpt` y `argumentTail` |

Los nombres `queryHead`, `singleSourceQuery` y `namedSourcesQuery` descomponen la alternativa que el parser real mantiene dentro de `query`. No representan reglas adicionales del archivo ANTLR. Los identificadores de etiquetas y los nombres de contextos del Visitor no son terminales de la GLC.

## Ejemplos y derivaciones abreviadas

Una agregación global tradicional no necesita `GROUP BY`.

```text
FETCH "https://example.com"
EXTRACT { precio: text FROM ".precio" AS NUMBER }
AGGREGATE { cantidad: COUNT(*), promedio: AVG(precio) }
EXPORT AS JSON TO "estadisticas.json";
```

La elección de producciones se resume usando `⇒*` para varias sustituciones.

```text
<program>
⇒ <query> EOF
⇒ <queryHead> <deriveOpt> <whereOpt> <groupOpt> <aggregateOpt>
   <havingOpt> <selectOpt> <orderOpt> <limitOpt> <exportClause> EOF
⇒* <singleSourceQuery> <aggregateClause> <exportClause> EOF
⇒* <fetchClause> <extractClause>
   KW_AGGREGATE LBRACE <aggregateDef> COMMA <aggregateDef> RBRACE
   <exportClause> EOF
⇒* <fetchClause> <extractClause>
   KW_AGGREGATE LBRACE ID COLON KW_COUNT LPAREN STAR RPAREN COMMA
   ID COLON KW_AVG LPAREN ID RPAREN RBRACE <exportClause> EOF
```

En esta derivación se elige `ε` en las cláusulas opcionales ausentes y en las colas finales de listas. Sustituir los identificadores y literales por los tokens correspondientes al ejemplo completa la cadena aceptada.

Para una unión se elige la otra cabecera.

```text
<queryHead>
⇒ <namedSourcesQuery>
⇒ <sourceBlock> <sourceTail> <fromClause> <joinTail>
⇒ <sourceBlock> <sourceBlock> <sourceTail> <fromClause> <joinTail>
⇒* <sourceBlock> <sourceBlock> KW_FROM ID <joinClause>
⇒* <sourceBlock> <sourceBlock> KW_FROM ID
   KW_LEFT KW_JOIN ID KW_ON ID DOT ID OP_EQ ID DOT ID
```

Esta cadena representa dos fuentes, una fuente inicial y una unión izquierda. El resto de la consulta puede desarrollar `GROUP BY`, agregaciones y `HAVING` sin cambiar la cabecera. Los ejemplos funcionales completos se encuentran en `examples/`.

## Comprobación reproducible

```powershell
.\.venv\Scripts\python.exe scripts/generate_antlr.py --check
.\.venv\Scripts\python.exe -m pytest tests/test_phase3_frontend.py -q
```

La suite verifica las dos modalidades, el vocabulario, las referencias cualificadas, las posiciones de diagnóstico y los rechazos sintácticos. Los archivos `tests/invalid/S11_*.wf` a `S17_*.wf` son ejemplos sintácticamente válidos de cada nueva categoría semántica.

