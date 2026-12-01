# Semántica de Fetchuccini en la Fase 3

Los diagnósticos de fuente incluyen fase `semantic`, código Sxx, mensaje, línea y columna. Los fragmentos de la tabla suponen una consulta completa con las declaraciones y tipos indicados. FIR aplica las mismas reglas en su fase `ir` con IR04 y una ruta estructural.

| Código | Regla y diagnóstico | Fragmento válido | Fragmento inválido | Prueba o fixture |
| --- | --- | --- | --- | --- |
| S01 | Los alias EXTRACT son únicos dentro de cada fuente. Informa la repetición. | `EXTRACT { a: text FROM "h1", b: text FROM "h2" }` | `EXTRACT { a: text FROM "h1", a: text FROM "h2" }` | `S01_alias_duplicado.wf` |
| S02 | El campo debe existir en su ámbito. Informa la referencia no declarada. | `WHERE precio > 10` con precio declarado | `WHERE precio > 10` sin esa declaración | `S02_campo_no_declarado.wf` |
| S03 | FETCH requiere una URL HTTP/S con host válido. | `FETCH "https://example.com/"` | `FETCH "ftp://example.com/"` | `S03_url_invalida.wf` |
| S04 | Un selector debe ser CSS válido. | `EACH ".producto"` | `EACH "["` | `S04_selector_invalido.wf` |
| S05 | El patrón regex debe compilar. | `regex("[0-9]+")` | `regex("[")` | `S05_regex_invalida.wf` |
| S06 | attr requiere un nombre de atributo no vacío. | `attr("href")` | `attr(" ")` | `S06_atributo_vacio.wf` |
| S07 | EXPORT requiere ruta relativa segura y extensión compatible. | `EXPORT AS JSON TO "datos.json";` | `EXPORT AS JSON TO "../datos.json";` | `S07_extension_incompatible.wf`, `test_output_paths.py` |
| S08 | Las comparaciones y predicados requieren tipos compatibles. | `WHERE precio > 10` con NUMBER | `WHERE precio CONTAINS "10"` con NUMBER | `S08_tipos_incompatibles.wf`, `test_phase2_frontend.py` |
| S09 | LIMIT y OFFSET requieren enteros decimales entre 0 y 2 147 483 647. | `LIMIT 10 OFFSET 0` | `LIMIT 2.0` | `S09_limite_invalido.wf` |
| S10 | ORDER BY usa nombres finales y criterios únicos. | `SELECT precio AS costo ORDER BY costo` | `SELECT precio AS costo ORDER BY precio` | `S10_ordenamiento_invalido.wf` |
| S11 | Cada nombre SOURCE se declara una vez. | `SOURCE p { … } SOURCE i { … }` | `SOURCE p { … } SOURCE p { … }` | `S11_fuente_duplicada.wf` |
| S12 | Cada fuente declarada participa una vez. Informa fuentes ausentes, repetidas, fuera de ámbito o exceso de 16. | `FROM p` con p declarada | `FROM ausente` | `S12_fuente_inexistente.wf`, `test_phase3_frontend.py` |
| S13 | Una referencia simple debe tener una coincidencia única. Enumera las alternativas cuando es ambigua. | `SELECT p.codigo` | `SELECT codigo` con `p.codigo` e `i.codigo` | `S13_campo_ambiguo.wf` |
| S14 | JOIN exige igualdad entre claves cualificadas de lados distintos y tipos explícitos compatibles. | `JOIN i ON p.codigo == i.codigo` | `JOIN i ON p.codigo > i.codigo` | `S14_join_invalido.wf` |
| S15 | GROUP BY requiere referencias válidas, claves resueltas únicas y nombres de salida únicos. | `GROUP BY p.categoria AS categoria` | `GROUP BY p.categoria, p.categoria AS otra` | `S15_agrupacion_invalida.wf` |
| S16 | Las agregaciones requieren funciones y argumentos válidos del esquema previo. | `AGGREGATE { cantidad: COUNT(*) }` | `AGGREGATE { total: SUM(*) }` | `S16_agregacion_invalida.wf`, `test_ir_v3.py` |
| S17 | HAVING requiere agrupación o agregación. Tras agrupar, SELECT y HAVING usan solo claves y agregados. | `AGGREGATE { n: COUNT(*) } HAVING n > 0` | `HAVING precio > 0` sin agrupación | `S17_ambito_agrupado_invalido.wf` |
| S18 | DERIVE, AGGREGATE y SELECT deben producir alias únicos en su etapa. | `SELECT precio AS base, precio AS referencia` | `SELECT precio AS costo, titulo AS costo` | `S18_alias_calculado_duplicado.wf`, `test_phase3_frontend.py` |
| S19 | Las funciones escalares requieren aridad, tipos y valores estáticos válidos. | `DERIVE { oferta: DIV(precio, 2) }` | `DERIVE { oferta: DIV(precio, 0) }` | `S19_funcion_invalida.wf` |

Los fixtures Sxx se encuentran en `tests/invalid/`. Los archivos de prueba enumerados también comprueban variantes que amplían esos casos.

## Ámbitos y resolución

1. **Extracción por fuente.** Cada SOURCE tiene su propia tabla de campos. El mismo alias puede existir en fuentes distintas.
2. **Incorporación.** FROM fija la base. En cada JOIN son visibles las fuentes ya incorporadas y la que se añade en esa unión.
3. **Procesamiento.** Se conservan las claves canónicas `fuente.campo` y se agregan los nombres simples de DERIVE. Una referencia simple resuelve un solo campo. Una referencia a una fuente inexistente o todavía indisponible produce S12. Un campo inexistente de una fuente disponible produce S02. Un alias de DERIVE no puede coincidir con el nombre simple de un campo disponible.
4. **Agrupación.** El esquema nuevo contiene los nombres finales de GROUP BY, seguidos de los alias de AGGREGATE. Los argumentos de agregación se resuelven en el ámbito anterior. HAVING y SELECT usan el ámbito agrupado.
5. **Salida.** SELECT fija los nombres para ORDER BY. Sin SELECT, las fuentes sin agrupación conservan nombres cualificados en el orden de FROM y JOIN. Las consultas agrupadas exportan primero las claves y luego las agregaciones.

La semántica compartida valida por etapa tanto la fuente parseada como el FIR reconstruido. FIR v3 vuelve a inferir los tipos de DERIVE y AGGREGATE. Los identificadores se verifican según la versión del formato. Los errores que dependen de un valor HTML, como el desbordamiento de una suma o los tipos efectivos incompatibles de MIN y MAX, se comunican durante la ejecución.

[Gramática](GRAMATICA_HITO3_FASE3.md) · [Agregaciones](AGREGACIONES_HITO3_FASE3.md) · [FIR](ESPECIFICACION_IR.md).

