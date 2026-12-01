# Gramática de Fetchuccini en la Fase 2

`grammar/FetchucciniLexer.g4` y `grammar/FetchucciniParser.g4` son las gramáticas ejecutables. Los archivos Python de `src/generated/` se regeneran con ANTLR 4.13.2 mediante `scripts/generate_antlr.py`. El control `--check` verifica los tres artefactos byte por byte.

## Vocabulario

| Grupo | Terminales | Cantidad |
| --- | --- | ---: |
| Palabras y mecanismos históricos | `KW_FETCH`, `KW_EACH`, `KW_EXTRACT`, `KW_FROM`, `KW_WHERE`, `KW_EXPORT`, `KW_AS`, `KW_TO`, `KW_JSON`, `KW_CSV`, `KW_TEXT`, `KW_ATTR`, `KW_REGEX`, `KW_NUMBER`, `KW_STRING` | 15 |
| Cláusulas y predicados nuevos | `KW_DERIVE`, `KW_SELECT`, `KW_DISTINCT`, `KW_ORDER`, `KW_BY`, `KW_ASC`, `KW_DESC`, `KW_LIMIT`, `KW_OFFSET`, `KW_IS`, `KW_NULL` | 11 |
| Funciones | `KW_UPPER`, `KW_LOWER`, `KW_TRIM`, `KW_LENGTH`, `KW_REPLACE`, `KW_CONCAT`, `KW_TO_NUMBER`, `KW_TO_STRING`, `KW_ROUND`, `KW_COALESCE`, `KW_ADD`, `KW_SUB`, `KW_MUL`, `KW_DIV` | 14 |
| Operadores históricos | `OP_AND`, `OP_OR`, `OP_EQ`, `OP_NEQ`, `OP_LT`, `OP_LE`, `OP_GT`, `OP_GE` | 8 |
| Operadores nuevos | `OP_NOT`, `OP_IN`, `OP_CONTAINS` | 3 |
| Puntuación | `LBRACE`, `RBRACE`, `LPAREN`, `RPAREN`, `COLON`, `COMMA`, `SEMICOLON` | 7 |
| Identificadores y literales | `ID`, `NUMBER`, `STRING` | 3 |

El conjunto de terminales de la GLC es la unión de esas filas y `EOF` como marcador de fin de entrada. El lenguaje tiene **61 tokens significativos**, 28 más que en el Hito 2. `WS`, `COMMENT`, `ESC_SEQ` y `EOF` quedan fuera del recuento.

`NUMBER` admite signo negativo y fracción. `KW_NUMBER` es la anotación de tipo. `STRING` representa una cadena con comillas y escapes, y `KW_STRING` nombra el tipo. El lexer distingue mayúsculas y aplica la coincidencia más larga. Por ejemplo, `SELECT` se reserva y `select` y `SELECTOR` son identificadores. Los FIR v1 mantienen su conjunto original de reservadas. Una fuente histórica puede requerir renombrar un alias que ahora es una palabra clave.

## Gramática libre de contexto equivalente

El símbolo inicial es `<program>`. Los no terminales son los siguientes.

```text
program, query, fetchClause, eachOpt, eachClause, extractClause, fieldList
fieldTail, fieldDef, typeOpt, typeAnnotation, extractor, deriveOpt, deriveClause
deriveTail, deriveDef, valueExpression, functionCall, argumentOpt, argumentTail, functionName
whereOpt, whereClause, condition, orTail, conditionAnd, andTail, conditionNot
conditionPrimary, inPredicate, inTail, inLiteral, containsPredicate, nullPredicate, nullNotOpt
comparison, relOp, expression, selectOpt, selectClause, distinctOpt, selectTail
selectItem, aliasOpt, orderOpt, orderByClause, orderTail, orderItem, directionOpt
limitOpt, limitClause, offsetOpt, exportClause, format
```

Cada alternativa constituye una producción. Esta expansión BNF tiene 54 no terminales y 107 producciones. Las etiquetas de token y de alternativa de ANTLR sirven para construir la IR y se omiten aquí.

```bnf
01. <program> ::= <query> EOF
02. <query> ::= <fetchClause> <eachOpt> <extractClause> <deriveOpt> <whereOpt> <selectOpt> <orderOpt> <limitOpt> <exportClause>
03. <fetchClause> ::= KW_FETCH STRING
04. <eachOpt> ::= <eachClause>
05. <eachOpt> ::= ε
06. <eachClause> ::= KW_EACH STRING
07. <extractClause> ::= KW_EXTRACT LBRACE <fieldList> RBRACE
08. <fieldList> ::= <fieldDef> <fieldTail>
09. <fieldTail> ::= COMMA <fieldDef> <fieldTail>
10. <fieldTail> ::= ε
11. <fieldDef> ::= ID COLON <extractor> KW_FROM STRING <typeOpt>
12. <typeOpt> ::= <typeAnnotation>
13. <typeOpt> ::= ε
14. <typeAnnotation> ::= KW_AS KW_NUMBER
15. <typeAnnotation> ::= KW_AS KW_STRING
16. <extractor> ::= KW_TEXT
17. <extractor> ::= KW_ATTR LPAREN STRING RPAREN
18. <extractor> ::= KW_REGEX LPAREN STRING RPAREN
19. <deriveOpt> ::= <deriveClause>
20. <deriveOpt> ::= ε
21. <deriveClause> ::= KW_DERIVE LBRACE <deriveDef> <deriveTail> RBRACE
22. <deriveTail> ::= COMMA <deriveDef> <deriveTail>
23. <deriveTail> ::= ε
24. <deriveDef> ::= ID COLON <valueExpression>
25. <valueExpression> ::= <expression>
26. <valueExpression> ::= <functionCall>
27. <functionCall> ::= <functionName> LPAREN <argumentOpt> RPAREN
28. <argumentOpt> ::= <valueExpression> <argumentTail>
29. <argumentOpt> ::= ε
30. <argumentTail> ::= COMMA <valueExpression> <argumentTail>
31. <argumentTail> ::= ε
32. <functionName> ::= KW_UPPER
33. <functionName> ::= KW_LOWER
34. <functionName> ::= KW_TRIM
35. <functionName> ::= KW_LENGTH
36. <functionName> ::= KW_REPLACE
37. <functionName> ::= KW_CONCAT
38. <functionName> ::= KW_TO_NUMBER
39. <functionName> ::= KW_TO_STRING
40. <functionName> ::= KW_ROUND
41. <functionName> ::= KW_COALESCE
42. <functionName> ::= KW_ADD
43. <functionName> ::= KW_SUB
44. <functionName> ::= KW_MUL
45. <functionName> ::= KW_DIV
46. <whereOpt> ::= <whereClause>
47. <whereOpt> ::= ε
48. <whereClause> ::= KW_WHERE <condition>
49. <condition> ::= <conditionAnd> <orTail>
50. <orTail> ::= OP_OR <conditionAnd> <orTail>
51. <orTail> ::= ε
52. <conditionAnd> ::= <conditionNot> <andTail>
53. <andTail> ::= OP_AND <conditionNot> <andTail>
54. <andTail> ::= ε
55. <conditionNot> ::= OP_NOT <conditionNot>
56. <conditionNot> ::= <conditionPrimary>
57. <conditionPrimary> ::= <comparison>
58. <conditionPrimary> ::= <inPredicate>
59. <conditionPrimary> ::= <containsPredicate>
60. <conditionPrimary> ::= <nullPredicate>
61. <conditionPrimary> ::= LPAREN <condition> RPAREN
62. <inPredicate> ::= <expression> OP_IN LPAREN <inLiteral> <inTail> RPAREN
63. <inTail> ::= COMMA <inLiteral> <inTail>
64. <inTail> ::= ε
65. <inLiteral> ::= NUMBER
66. <inLiteral> ::= STRING
67. <containsPredicate> ::= <expression> OP_CONTAINS <expression>
68. <nullPredicate> ::= <expression> KW_IS <nullNotOpt> KW_NULL
69. <nullNotOpt> ::= OP_NOT
70. <nullNotOpt> ::= ε
71. <comparison> ::= <expression> <relOp> <expression>
72. <relOp> ::= OP_EQ
73. <relOp> ::= OP_NEQ
74. <relOp> ::= OP_LT
75. <relOp> ::= OP_LE
76. <relOp> ::= OP_GT
77. <relOp> ::= OP_GE
78. <expression> ::= ID
79. <expression> ::= NUMBER
80. <expression> ::= STRING
81. <selectOpt> ::= <selectClause>
82. <selectOpt> ::= ε
83. <selectClause> ::= KW_SELECT <distinctOpt> <selectItem> <selectTail>
84. <distinctOpt> ::= KW_DISTINCT
85. <distinctOpt> ::= ε
86. <selectTail> ::= COMMA <selectItem> <selectTail>
87. <selectTail> ::= ε
88. <selectItem> ::= ID <aliasOpt>
89. <aliasOpt> ::= KW_AS ID
90. <aliasOpt> ::= ε
91. <orderOpt> ::= <orderByClause>
92. <orderOpt> ::= ε
93. <orderByClause> ::= KW_ORDER KW_BY <orderItem> <orderTail>
94. <orderTail> ::= COMMA <orderItem> <orderTail>
95. <orderTail> ::= ε
96. <orderItem> ::= ID <directionOpt>
97. <directionOpt> ::= KW_ASC
98. <directionOpt> ::= KW_DESC
99. <directionOpt> ::= ε
100. <limitOpt> ::= <limitClause>
101. <limitOpt> ::= ε
102. <limitClause> ::= KW_LIMIT NUMBER <offsetOpt>
103. <offsetOpt> ::= KW_OFFSET NUMBER
104. <offsetOpt> ::= ε
105. <exportClause> ::= KW_EXPORT KW_AS <format> KW_TO STRING SEMICOLON
106. <format> ::= KW_JSON
107. <format> ::= KW_CSV
```

En EBNF, `regla?` se expande como `<reglaOpt> ::= <regla> | ε`. Una secuencia `(COMMA regla)*` se expande mediante `<cola> ::= COMMA <regla> <cola> | ε`. El parser aplica esta forma a los campos, argumentos, opciones de IN, proyecciones y criterios de ordenamiento. El primer elemento obligatorio queda fuera de la cola. Una lista de argumentos vacía se reconoce para que la validación informe S19.

## Orden y precedencia

FETCH, EXTRACT y EXPORT son obligatorias. EACH, DERIVE, WHERE, SELECT, ORDER BY y LIMIT son opcionales en el orden de `<query>`. DISTINCT pertenece a SELECT y OFFSET pertenece a LIMIT. `NULL` solo aparece en los predicados de ausencia. Las funciones aparecen en DERIVE y pueden anidarse en argumentos.

Los predicados y las condiciones entre paréntesis son primarios. NOT se aplica sobre la condición inmediata con recursión derecha, por lo que `NOT NOT a IS NULL` es válido. AND agrupa condiciones NOT y OR agrupa secuencias AND. `a == 1 OR NOT b == 2 AND c == 3` se representa como `Or(Comparación, And(Not(Comparación), Comparación))`. Las listas de IN contienen exclusivamente literales.

## Ejemplo de derivación

Para `UPPER(TRIM(titulo))`, se elige `<functionCall>` desde `<valueExpression>`. La función exterior produce `KW_UPPER LPAREN <argumentOpt> RPAREN`. Su argumento vuelve a elegir `<functionCall>` y produce `KW_TRIM LPAREN <argumentOpt> RPAREN`. En la llamada interior, `<valueExpression>` elige `<expression>` y luego `ID`. Ambas colas de argumentos se reducen a `ε`. El resultado terminal es el siguiente.

```text
KW_UPPER LPAREN KW_TRIM LPAREN ID RPAREN RPAREN
```

La consulta integral combina esa forma de anidamiento con predicados y proyección. Las pruebas contrastan las palabras reservadas con el lexer y comprueban cláusulas fuera de orden, listas inválidas, precedencia y tipos de error. [Consulta integral](../examples/advanced_local.wf) · [Pruebas del front-end](../tests/test_phase2_frontend.py).

```powershell
.\.venv\Scripts\python.exe scripts/generate_antlr.py
.\.venv\Scripts\python.exe scripts/generate_antlr.py --check
```
