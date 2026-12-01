# Entrega de Fetchuccini · Hito 3, Fase 2

> Nota histórica. La Fase 2 se integró posteriormente en `hito3` mediante `657bf17`. Los resultados de este documento corresponden a su ejecución original.

La Fase 2 incorpora transformaciones escalares, filtros avanzados y operaciones sobre registros de una fuente. Se verificó la ejecución desde fuente y FIR v2 con el mismo pipeline. FIR v1 sigue siendo ejecutable en la misma CLI. El punto de partida fue `dec1035e` en `hito3`, con 444 pruebas locales aprobadas. El cierre tiene 872 pruebas locales y dos integraciones reales aprobadas. [Resultados y entorno](VALIDACION_HITO3_FASE2.md).

## Inventario del cambio

| Archivos modificados | Propósito |
| --- | --- |
| `grammar/FetchucciniLexer.g4`, `grammar/FetchucciniParser.g4` | Nuevas palabras reservadas, cláusulas, funciones y precedencia. |
| `src/generated/FetchucciniLexer.py`, `FetchucciniParser.py`, `FetchucciniParserVisitor.py` | Regeneración automática con ANTLR 4.13.2. |
| `src/compiler.py`, `src/semantic/semantic_checker.py`, `src/domain_validation.py` | Construcción e inferencia del plan, ámbitos, posiciones y vocabularios v1/v2. |
| `src/ir/models.py`, `src/ir/plan_builder.py`, `src/ir/serialization.py`, `src/ir/validator.py` | Nodos nuevos, FIR v2, selección de versión, validación por esquema y compatibilidad histórica. |
| `src/runtime/execution_engine.py`, `filter_engine.py`, `exporter.py`, `type_conversion.py` | Pipeline, predicados, estadísticas, columnas finales y conversión numérica compartida. |
| `src/workflow.py`, `src/cli.py`, `src/driver.py` | Conteos, ayudas, versión real del FIR y compatibilidad CLI. |
| `tests/test_compiler_recursion.py`, `test_domain_validation.py`, `test_ir_execution.py`, `test_ir_validation.py` | Ajuste del punto de inyección, sincronización del léxico, aislamiento con v2 y versión realmente incompatible. |
| `README.md`, `docs/PLAN_HITO3.md`, `ARQUITECTURA_HITO3.md`, `ESPECIFICACION_IR.md`, `ENTREGA_HITO3_FASE1.md` | Alcance actual, esquemas, arquitectura y nota histórica de integración de la Fase 1. |

| Archivos nuevos | Propósito |
| --- | --- |
| `src/builtins.py`, `src/processing_validation.py` | Firmas de funciones, conversiones, ámbitos y semántica compartida sin ANTLR. |
| `src/runtime/expression_engine.py`, `functions.py`, `projection_engine.py`, `sort_engine.py` | Transformación, ejecución escalar, proyección, deduplicación, orden y ventanas. |
| `examples/advanced_local.wf`, `books_advanced.wf`, `distinct_local.wf`, `filters_advanced.wf`, `empty_local.wf` | Cinco demostraciones. |
| `tests/fixtures/catalogo_avanzado.html` | Ocho productos con precios, texto y ausencias controladas. |
| `tests/invalid/S09_limite_invalido.wf`, `S10_ordenamiento_invalido.wf`, `S18_alias_calculado_duplicado.wf`, `S19_funcion_invalida.wf` | Ejemplos de diagnósticos reproducibles. |
| `tests/test_phase2_frontend.py`, `test_phase2_execution.py`, `test_functions.py`, `test_processing_runtime.py`, `test_ir_v2.py` | Pruebas de la fase y una integración web adicional. |
| `docs/GRAMATICA_HITO3_FASE2.md`, `SEMANTICA_HITO3_FASE2.md`, `FUNCIONES_HITO3_FASE2.md`, `VALIDACION_HITO3_FASE2.md`, `ENTREGA_HITO3_FASE2.md` | BNF, códigos, firmas, resultados y guía de evidencias. |

## Demostración reproducible

Ejecutar desde la raíz del repositorio en PowerShell.

```powershell
$pyFetch = ".\.venv\Scripts\python.exe"
$fixtureAvanzado = "tests/fixtures/catalogo_avanzado.html"

& $pyFetch -m src.cli validate examples/advanced_local.wf
& $pyFetch -m src.cli validate examples/advanced_local.wf --tokens
& $pyFetch -m src.cli execute examples/advanced_local.wf --html $fixtureAvanzado
& $pyFetch -m src.cli execute examples/filters_advanced.wf --html $fixtureAvanzado
& $pyFetch -m src.cli execute examples/distinct_local.wf --html $fixtureAvanzado
& $pyFetch -m src.cli execute examples/empty_local.wf --html $fixtureAvanzado

& $pyFetch -m src.cli compile examples/advanced_local.wf
& $pyFetch -m src.cli run outputs/compiled/advanced_local.fir.json --html $fixtureAvanzado
Get-Content -LiteralPath outputs/avanzados/catalogo.json, outputs/avanzados/secciones.csv

# Si falta el FIR histórico, esta fuente genera de nuevo un documento v1
& $pyFetch -m src.cli compile examples/catalogo_local.wf
& $pyFetch -m src.cli run outputs/compiled/catalogo_local.fir.json --html tests/fixtures/catalogo.html --verbose

& $pyFetch -m src.cli validate tests/invalid/S09_limite_invalido.wf
& $pyFetch -m src.cli validate tests/invalid/S10_ordenamiento_invalido.wf
& $pyFetch -m src.cli validate tests/invalid/S18_alias_calculado_duplicado.wf
& $pyFetch -m src.cli validate tests/invalid/S19_funcion_invalida.wf

& $pyFetch -m pytest -q
& $pyFetch tests/run_tests.py
& $pyFetch scripts/generate_antlr.py --check
& $pyFetch -m pip check
& $pyFetch -m compileall -q src scripts tests

& $pyFetch -m src.cli execute examples/books_advanced.wf
& $pyFetch -m pytest -q -s -m integration --run-live
```

## Guía de capturas para el informe final

Las columnas de resultado describen la ejecución verificada o la aserción comprobada por la prueba. Para una captura, ejecutar el comando y mostrar el resultado de esa sesión. Las variables de abajo se inicializan con el bloque anterior.

| Evidencia | Archivo a abrir | Comando exacto | Resultado esperado y observado | Qué capturar y qué demuestra |
| --- | --- | --- | --- | --- |
| 1. Consulta válida | `examples/advanced_local.wf` | `& $pyFetch -m src.cli validate examples/advanced_local.wf` | Consulta válida. | Fuente y mensaje OK. Orden de cláusulas y análisis. |
| 2. Nuevos tokens | `grammar/FetchucciniLexer.g4` | `& $pyFetch -m src.cli validate examples/advanced_local.wf --tokens` | KW_DERIVE, KW_SELECT, KW_DISTINCT, KW_ORDER, KW_LIMIT y KW_OFFSET en la salida. | Nombres de token con lexema y posición. Reconocimiento léxico. |
| 3. Funciones | `tests/test_functions.py` | `& $pyFetch -m pytest -q tests/test_functions.py` | 104 casos aprobados en la verificación de funciones. | Implementaciones, casos válidos y fallos controlados. Funciones escalares. |
| 4. DERIVE | `examples/advanced_local.wf` | `& $pyFetch -m src.cli execute examples/advanced_local.wf --html $fixtureAvanzado` | Nombres en mayúsculas y ofertas numéricas 27.0, 18.0, 13.5. | Bloque DERIVE y JSON de salida. Cálculos anidados. |
| 5. Predicados | `examples/filters_advanced.wf` | `& $pyFetch -m src.cli execute examples/filters_advanced.wf --html $fixtureAvanzado` | Cuatro de ocho registros sobreviven. | WHERE y conteos. IN, NOT, CONTAINS y ausencia. |
| 6. Proyección | `outputs/avanzados/catalogo.json` | `Get-Content -LiteralPath outputs/avanzados/catalogo.json` | Solo `nombre`, `seccion` y `costo`. | SELECT y nombres finales. |
| 7. DISTINCT | `examples/distinct_local.wf` | `& $pyFetch -m src.cli execute examples/distinct_local.wf --html $fixtureAvanzado` | Cuatro secciones, cuatro duplicados eliminados. | Conteos y orden de primera aparición. |
| 8. Ordenamiento | `examples/advanced_local.wf` | `& $pyFetch -m src.cli execute examples/advanced_local.wf --html $fixtureAvanzado` | Costos exportados en orden 27.0, 18.0, 13.5. | Criterios en la fuente y orden en JSON. |
| 9. Ventana | `examples/advanced_local.wf` | `& $pyFetch -m src.cli execute examples/advanced_local.wf --html $fixtureAvanzado` | Un omitido, dos recortados y tres exportados. | LIMIT, OFFSET y estadísticas. |
| 10. FIR v2 | `outputs/compiled/advanced_local.fir.json` | `& $pyFetch -m src.cli compile examples/advanced_local.wf` | Mensaje FIR v2 y archivo generado. | Versión, FunctionCall y ProjectionItem. Código intermedio persistente. |
| 11. Ejecución independiente | `tests/test_ir_execution.py` | `& $pyFetch -m pytest -q tests/test_ir_execution.py -k fir-v2` | Caso v2 aprobado en el proceso aislado. | Bloqueo de imports, retiro de fuente y resultado. |
| 12. CSV | `outputs/avanzados/secciones.csv` | `Get-Content -LiteralPath outputs/avanzados/secciones.csv` | Encabezado `seccion` y cuatro filas. | Archivo legible con encabezados y orden final. |
| 13. JSON | `outputs/avanzados/catalogo.json` | `Get-Content -LiteralPath outputs/avanzados/catalogo.json` | Tres filas, valores numéricos y Unicode. | El documento entero. Serialización y alias. |
| 14. S19 | `tests/invalid/S19_funcion_invalida.wf` | `& $pyFetch -m src.cli validate tests/invalid/S19_funcion_invalida.wf` | S19 por divisor literal cero, línea 3 y columna 17. | Llamada inválida y diagnóstico. |
| 15. S10 | `tests/invalid/S10_ordenamiento_invalido.wf` | `& $pyFetch -m src.cli validate tests/invalid/S10_ordenamiento_invalido.wf` | S10 por una columna fuera de la salida, línea 4 y columna 9. | SELECT, ORDER BY y diagnóstico. |
| 16. Suite | `docs/VALIDACION_HITO3_FASE2.md` | `& $pyFetch -m pytest -q` | 872 aprobadas, dos integraciones excluidas en la ejecución registrada. | Comando y resultado auténtico. Regresión y aceptación. |

Para contrastar ambos formatos, ejecutar `& $pyFetch -m pytest -q tests/test_phase2_execution.py -k agree`. Para documentar la integración, capturar el comando con `--run-live` y la cantidad observada. La ejecución registrada de Books avanzado encontró 20 registros y exportó 10. Los conteos web pueden cambiar.

## Decisiones, aceptación y fases posteriores

- La comprobación de aridad y tipos usa un catálogo común. Los casos conocidos por literales se validan al compilar. Los valores de HTML y los resultados numéricos se comprueban durante la ejecución.
- Se conserva la primera declaración de un alias al acumular diagnósticos. Esto permite informar la duplicación y una comparación inválida independiente con el tipo original.
- ORDER BY rechaza criterios repetidos con S10 y usa el esquema final. Los empates conservan orden estable. Los nulos quedan al final en ambas direcciones.
- Seleccionar FIR por capacidades conserva v1 para consultas históricas. La carga mantiene la versión leída y recalcula los tipos inferidos de v2.
- Las pruebas comprueban los diagnósticos, las etapas, la escritura y el aislamiento real. La fase queda completada con cero fallos y cero bloqueos. Los resultados generados permanecen bajo `outputs/` y se excluyen de Git.

Las etapas del runtime y los ámbitos facilitan agregar agrupaciones, agregaciones y uniones sobre fuentes nombradas en la Fase 3. El esquema final seguirá siendo la frontera con el exportador. La presentación, el informe final, el video y la consulta docente sobre la alternativa a LLVM corresponden al cierre académico. [Plan del Hito 3](PLAN_HITO3.md).

