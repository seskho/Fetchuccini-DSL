# Entrega de Fetchuccini · Hito 3, Fase 3

La fase se implementó en `hito3` desde `657bf17`. Incorpora fuentes nombradas, FROM, INNER y LEFT JOIN, referencias cualificadas, GROUP BY, COUNT, SUM, AVG, MIN, MAX, HAVING y FIR v3. El mismo runtime sigue ejecutando v1 y v2. La verificación final registró **1151 pruebas locales** y **3 integraciones web** aprobadas. [Detalle de validación](VALIDACION_HITO3_FASE3.md).

## Inventario

| Archivos modificados | Propósito |
| --- | --- |
| `grammar/FetchucciniLexer.g4`, `grammar/FetchucciniParser.g4`, `src/generated/FetchucciniLexer.py`, `FetchucciniParser.py`, `FetchucciniParserVisitor.py` | Gramática relacional y artefactos ANTLR regenerados. |
| `src/domain_validation.py`, `src/processing_validation.py`, `src/semantic/semantic_checker.py` | Vocabulario por versión, inferencia, símbolos y diagnósticos con posición. |
| `src/ir/models.py`, `plan_builder.py`, `serialization.py`, `validator.py` | Seis nodos nuevos, FIR v3 y lectura exacta de versiones históricas. |
| `src/runtime/errors.py`, `execution_engine.py`, `expression_engine.py`, `extractor.py`, `filter_engine.py`, `projection_engine.py` | Diagnósticos R07/R08, nuevas etapas, esquemas, estadísticas y referencias cualificadas. |
| `src/cli.py`, `src/workflow.py`, `src/driver.py` | Entradas completas por fuente, ayuda, protección de HTML y compatibilidad. |
| `tests/test_ir_execution.py`, `test_ir_v2.py`, `test_ir_validation.py`, `test_phase2_frontend.py` | Aislamiento v3, nuevas versiones incompatibles y recuento léxico vigente. |
| `README.md`, `docs/ARQUITECTURA_HITO3.md`, `docs/PLAN_HITO3.md`, `docs/ESPECIFICACION_IR.md`, `docs/ENTREGA_HITO3_FASE2.md` | Instrucciones, diagramas, formato, plan y nota histórica de integración. |

| Archivos nuevos | Propósito |
| --- | --- |
| `src/relational_validation.py`, `src/scope_resolution.py` | Validación de modalidades, disponibilidad, claves y agregaciones sin ANTLR. |
| `src/runtime/source_engine.py`, `join_engine.py`, `aggregation_engine.py` | Carga por fuente, hash join, GROUP BY y funciones de grupo. |
| `examples/group_local.wf`, `aggregate_global.wf`, `having_local.wf`, `join_local.wf`, `left_join_local.wf`, `multi_join_local.wf`, `relational_advanced.wf`, `books_statistics.wf` | Ocho demostraciones locales y web. |
| `tests/fixtures/productos_join.html`, `inventario_join.html`, `proveedores_join.html` | Datos controlados para comparar filas y agregaciones. |
| `tests/invalid/S11_fuente_duplicada.wf`, `S12_fuente_inexistente.wf`, `S13_campo_ambiguo.wf`, `S14_join_invalido.wf`, `S15_agrupacion_invalida.wf`, `S16_agregacion_invalida.wf`, `S17_ambito_agrupado_invalido.wf` | Fixtures semánticos de la fase. |
| `tests/test_phase3_frontend.py`, `test_relational_runtime.py`, `test_ir_v3.py`, `test_phase3_cli.py`, `test_phase3_execution.py` | Pruebas de lenguaje, runtime, esquema, CLI y equivalencia. |
| `docs/GRAMATICA_HITO3_FASE3.md`, `SEMANTICA_HITO3_FASE3.md`, `AGREGACIONES_HITO3_FASE3.md`, `FUENTES_Y_JOIN_HITO3_FASE3.md`, `VALIDACION_HITO3_FASE3.md`, `ENTREGA_HITO3_FASE3.md` | Documentación y evidencias del alcance actual. |

## Comandos de demostración

Desde la raíz del repositorio en PowerShell.

```powershell
$pyFetch = ".\.venv\Scripts\python.exe"
$catalogo = "tests/fixtures/catalogo_avanzado.html"
$local = @("--source-html", "productos=tests/fixtures/productos_join.html",
           "--source-html", "inventario=tests/fixtures/inventario_join.html")
$proveedores = @("--source-html", "proveedores=tests/fixtures/proveedores_join.html")

& $pyFetch -m src.cli validate examples/relational_advanced.wf --tokens
& $pyFetch -m src.cli execute examples/join_local.wf @local
& $pyFetch -m src.cli execute examples/left_join_local.wf @local
& $pyFetch -m src.cli execute examples/multi_join_local.wf @local @proveedores
& $pyFetch -m src.cli execute examples/group_local.wf --html $catalogo
& $pyFetch -m src.cli execute examples/aggregate_global.wf --html tests/fixtures/productos_join.html
& $pyFetch -m src.cli execute examples/having_local.wf --html $catalogo
& $pyFetch -m src.cli execute examples/relational_advanced.wf @local
& $pyFetch -m src.cli compile examples/relational_advanced.wf
& $pyFetch -m src.cli run outputs/compiled/relational_advanced.fir.json @local
Get-Content -LiteralPath outputs/resumen/inventario.json, outputs/relacional/left.csv

# FIR v1 y v2. Compilar solo si no se dispone del artefacto previo.
if (-not (Test-Path outputs/compiled/catalogo_local.fir.json)) {
    & $pyFetch -m src.cli compile examples/catalogo_local.wf
}
if (-not (Test-Path outputs/compiled/advanced_local.fir.json)) {
    & $pyFetch -m src.cli compile examples/advanced_local.wf
}
& $pyFetch -m src.cli run outputs/compiled/catalogo_local.fir.json --html tests/fixtures/catalogo.html
& $pyFetch -m src.cli run outputs/compiled/advanced_local.fir.json --html $catalogo

& $pyFetch -m src.cli validate tests/invalid/S11_fuente_duplicada.wf
& $pyFetch -m src.cli validate tests/invalid/S12_fuente_inexistente.wf
& $pyFetch -m src.cli validate tests/invalid/S13_campo_ambiguo.wf
& $pyFetch -m src.cli validate tests/invalid/S14_join_invalido.wf
& $pyFetch -m src.cli validate tests/invalid/S15_agrupacion_invalida.wf
& $pyFetch -m src.cli validate tests/invalid/S16_agregacion_invalida.wf
& $pyFetch -m src.cli validate tests/invalid/S17_ambito_agrupado_invalido.wf

& $pyFetch -m pytest -q
& $pyFetch tests/run_tests.py
& $pyFetch scripts/generate_antlr.py --check
& $pyFetch -m pip check
& $pyFetch -m compileall -q src scripts tests
& $pyFetch -m src.cli execute examples/books_statistics.wf
& $pyFetch -m pytest -q -s -m integration --run-live
```

## Guía de capturas

Los comandos usan las variables del bloque anterior. Los resultados de la tabla proceden de ejecuciones locales, de la integración web o de las aserciones de la suite. La captura debe mostrar el resultado de la sesión en que se ejecute.

| Evidencia | Archivo a abrir | Comando exacto | Resultado observado | Parte a capturar y requisito |
| --- | --- | --- | --- | --- |
| 1. Nuevos tokens | `grammar/FetchucciniLexer.g4` | `& $pyFetch -m src.cli validate examples/relational_advanced.wf --tokens` | SOURCE, LEFT, JOIN, ON, DOT, GROUP, AGGREGATE, COUNT, STAR y HAVING. | Tipo, lexema y posición. Análisis léxico. |
| 2. Bloques SOURCE | `examples/relational_advanced.wf` | `& $pyFetch -m src.cli validate examples/relational_advanced.wf` | Dos bloques y una consulta válida. | SOURCE y FROM. Selección de base. |
| 3. INNER JOIN | `examples/join_local.wf` | `& $pyFetch -m src.cli execute examples/join_local.wf @local` | Cuatro filas y tres filas izquierdas coincidentes. | Estadísticas y salida. Unión por igualdad. |
| 4. LEFT JOIN | `examples/left_join_local.wf` | `& $pyFetch -m src.cli execute examples/left_join_local.wf @local` | Cinco filas. Agenda aparece con stock vacío. | Conteo y fila sin coincidencia. |
| 5. Diferencia entre uniones | `outputs/relacional/inner.json` y `left.csv` | `Get-Content -LiteralPath outputs/relacional/inner.json, outputs/relacional/left.csv` | Agenda solo aparece en LEFT y ambas uniones preservan los dos P01. | Filas P01 y P03. Cardinalidad. |
| 6. Referencias cualificadas | `examples/multi_join_local.wf` | `& $pyFetch -m src.cli execute examples/multi_join_local.wf @local @proveedores` | Dos uniones y cinco filas finales. | Los dos predicados ON y los nombres de origen. |
| 7. S13 | `tests/invalid/S13_campo_ambiguo.wf` | `& $pyFetch -m src.cli validate tests/invalid/S13_campo_ambiguo.wf` | Alternativas `productos.codigo` e `inventario.codigo`. | SELECT ambiguo y diagnóstico. |
| 8. S14 | `tests/invalid/S14_join_invalido.wf` | `& $pyFetch -m src.cli validate tests/invalid/S14_join_invalido.wf` | S14 ante el operador `>`. | Operador y posición. Reglas de unión. |
| 9. GROUP BY múltiple | `examples/group_local.wf` | `& $pyFetch -m src.cli execute examples/group_local.wf --html $catalogo` | Siete grupos con dos claves. | Claves y conteo. Agrupación múltiple. |
| 10. Cinco agregaciones | `examples/aggregate_global.wf` | `& $pyFetch -m src.cli execute examples/aggregate_global.wf --html tests/fixtures/productos_join.html` | Una fila, 4 valores y total 100.0. | AGGREGATE y JSON con las cinco funciones. |
| 11. HAVING | `examples/having_local.wf` | `& $pyFetch -m src.cli execute examples/having_local.wf --html $catalogo` | Cuatro grupos, tres conservados. | Condición y conteos de grupos. |
| 12. Consulta integral | `examples/relational_advanced.wf` | `& $pyFetch -m src.cli execute examples/relational_advanced.wf @local` | B con valor 200.0 y A con valor 50.0. | Flujo, estadísticas y orden de salida. |
| 13. FIR v3 generado | `outputs/compiled/relational_advanced.fir.json` | `& $pyFetch -m src.cli compile examples/relational_advanced.wf` | Artefacto v3 con fuentes, claves y agregados. | Mensaje FIR v3 y nodos del archivo. |
| 14. FIR independiente | `tests/test_ir_execution.py` | `& $pyFetch -m pytest -q tests/test_ir_execution.py -k fir-v3` | Caso v3 aprobado con código fuente retirado e imports y red bloqueados. | La barrera de imports y la aprobación. |
| 15. Archivos JSON y CSV | `outputs/resumen/inventario.json` y `outputs/relacional/left.csv` | `Get-Content -LiteralPath outputs/resumen/inventario.json, outputs/relacional/left.csv` | Alias finales, números y celda vacía. | Encabezados y filas. Tipos y ausencia. |
| 16. Books real | `outputs/estadisticas/libros.json` | `& $pyFetch -m src.cli execute examples/books_statistics.wf` | 20 precios y total 760.97 en la respuesta de la verificación. | Conteos y JSON. Agregación HTTP de una página. |
| 17. Pruebas | `docs/VALIDACION_HITO3_FASE3.md` | `& $pyFetch -m pytest -q` | 1151 aprobadas y 3 integraciones excluidas en el cierre local. | Comando y resultado auténtico. Regresión y aceptación. |

## Decisiones y estado

El hash join aplica igualdad tipada y conserva todas las coincidencias en orden. Las dos orientaciones de la igualdad se validan y la ejecución identifica el lado que acaba de incorporarse. El límite de filas se comprueba antes de materializar las combinaciones que superarían el presupuesto. COUNT conserva enteros y AVG usa una suma normalizada si la suma intermedia se desborda.

La prevalidación de entradas se ejecuta antes de emitir FIR en `execute --emit-ir`. Así se evita escribir artefactos cuando falta una asociación o una salida coincide con un HTML de entrada. El registro FIR conserva las versiones anteriores, comprueba la forma de cada referencia y vuelve a inferir los tipos.

La Fase 3 se completó con cero bloqueos. La paginación y la ampliación de la configuración de orígenes corresponden a la Fase 4. El motor de fuentes separa obtención, extracción y combinación, lo que permitirá incorporar una secuencia de documentos por fuente. El informe universitario final, la presentación, el video y la consulta docente sobre la alternativa a LLVM quedan en el cierre académico.

