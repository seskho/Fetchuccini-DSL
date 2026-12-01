# Validación de Fetchuccini, Hito 3 Fase 4

## Entorno y referencia

La validación se realizó el 1 de diciembre de 2026 (Lima) en Windows, con Python 3.12.14 del entorno `.venv`, PowerShell, Temurin 25.0.4.1 y ANTLR 4.13.2. El punto de partida fue `be92a8ae04c3e368a0da8319631496107567afc6` en `hito3`, con árbol limpio. Los resultados históricos de las fases anteriores permanecen en sus documentos de validación.

| Verificación | Base Fase 3 | Cierre Fase 4 |
| --- | --- | --- |
| Suite local sin DNS ni sockets | 1151 aprobadas, 0 fallidas, 3 excluidas | 1509 aprobadas, 0 fallidas, 6 excluidas. 36.13 s. |
| Driver y ejemplos históricos | 9/9 correctos | 9/9 correctos. |
| Gramáticas y módulos ANTLR | 3 coincidencias | 3 coincidencias byte por byte. |
| Dependencias y `compileall` | Ambos con salida 0 | Ambos con salida 0. Dependencias conservadas. |
| `git diff --check` | Correcto | Correcto. |
| Integración externa | 3 casos excluidos de la suite local | 6 aprobadas, 0 fallidas, 0 bloqueadas. 16.48 s. |

La primera pasada completa durante la implementación ejecutó 1347 casos. Aprobó 1341 y seis procesos aislados excedieron su timeout de 20 s durante una ralentización del host. Los casos afectados correspondieron a la entrada de la CLI, el aislamiento del validador de dominio y la ejecución independiente de FIR v1–v4. En la repetición serial pasaron los seis con el mismo timeout. El cierre suma 358 casos locales respecto de la base.

## Cobertura nueva

- `test_pagination_frontend.py` y `test_ir_v4.py` validan tokens, sintaxis, posiciones y S20, versiones mínimas, vocabularios históricos, esquemas estrictos y presupuestos de FIR.
- `test_pagination.py` verifica navegación secuencial, URL efectiva, enlaces relativos, consulta y fragmentos, ciclo y límites. `test_pages_manifest.py` cubre JSON duplicado, claves equivalentes, rutas, enlaces, codificación, archivos ausentes y tamaños.
- Los casos de HTTP, robots y presupuesto simulan fallos y redirecciones, DNS, peer, TLS, pausa, plazo, cuerpos acotados y conteos compartidos.
- `test_phase4_cli.py` y `test_phase4_execution.py` cubren ejecución con entradas excluyentes, colisiones de salida, fallo sin resultados parciales, operaciones globales y equivalencia en CSV y JSON.
- `test_ir_execution.py` amplía el caso histórico a FIR v4. Copia la consulta a un directorio temporal, compila, retira el archivo fuente y ejecuta en otro Python con imports del compilador, semántica, PlanBuilder y ANTLR bloqueados. Bloquea DNS y apertura del socket y verifica el JSON y los conteos.
- `test_pagination_live.py` comprueba las tres consultas nuevas sobre los HTML observados durante cada ejecución. Los casos externos de fases anteriores se ejecutan con el mismo proveedor web, que aplica robots y permite reutilizar los documentos para calcular las expectativas.

## Demostraciones locales observadas

| Consulta | Páginas | Extraídos | Procesamiento | Salida bajo `outputs/` |
| --- | ---: | ---: | --- | --- |
| `pagination_local.wf`, `MAX 3` | 3 | 6 | 5 tras WHERE, 3 tras LIMIT. `max_pages_reached`. | `paginacion/catalogo.csv`, precios 15, 20 y 25. |
| `pagination_statistics_local.wf` | 3 | 6 | A: 3, suma 45, promedio 15. B: 3, suma 95, promedio 31.666666666666668. | `paginacion/estadisticas.json` |
| `pagination_relational.wf` | 4 | 9 | 4 productos y 5 filas de inventario. LEFT JOIN dio 5 filas, un producto sin coincidencia, 2 grupos. | `paginacion/resumen.json` |
| `pagination_relational.fir.json` | 4 | 9 | Mismas dos fuentes, filas, motivos y orden que el camino directo. | `paginacion/resumen.json`, mismos bytes. |

En los cuatro recorridos se observaron **0 intentos HTTP y 0 bytes descargados**. El catálogo registró 2 filas en cada página y sus documentos midieron 622, 653 y 633 bytes en esta ejecución. La variante de prueba `MAX 10` recorrió cuatro páginas, extrajo siete filas y terminó con `no_next_link`. En la consulta relacional, `productos` terminó por `no_next_link` e `inventario` por `max_pages_reached`.

El grupo B produjo cantidad 2, stock total 5 y valor total 200. El grupo A produjo cantidad 3, stock total 5 y valor total 50. El JSON comparado por el comando `Get-FileHash` de PowerShell dio el mismo SHA-256 en ambas rutas. `80F85DC0A31C6C3C0EA56C317E9A56393A9A1DDACC4EDF4D22787C2BDF66F08B`.

| Otro artefacto local | SHA-256 observado |
| --- | --- |
| `compiled/pagination_relational.fir.json` | `7E64FB16793417FA9B4AA103C5EB59651C491C9644C393162296CEBC6DC462FA` |
| `paginacion/catalogo.csv` | `9E062DEC245C90A4571F53FB0315D1881B2BDB19DB7907A7BD6434F7B0E09BBD` |
| `paginacion/estadisticas.json` | `076444893FEBF0D4ED0D170AB92AC0232557B9ECD4E02E511E86F28A6E00D7C8` |

Los seis ejemplos se compilaron. `validate --tokens` mostró `KW_PAGINATE` en 2:0, `KW_NEXT` en 2:9 y `KW_MAX` en 2:26 para `books_pagination.wf`. El fixture S20 mostró un MAX inválido en 2:30 y salió con código 1. [Comandos y capturas](ENTREGA_HITO3_FASE4.md).

## Cierre e integraciones

La verificación final ejecutó `pytest -q`, `tests/run_tests.py`, `scripts/generate_antlr.py --check`, `pip check`, `compileall -q src scripts tests` y `git diff --check` con salida 0. Las cuatro versiones FIR se ejecutaron en procesos nuevos con sus guardas activas. La comparación automatizada de FIR v4 verificó registros, tipos, orden, estadísticas, agrupación y bytes de JSON y CSV.

Después de las verificaciones locales, `pytest -q -s -rs -m integration --run-live` ejecutó las seis integraciones y excluyó los 1509 casos locales. La CLI también ejecutó las tres demostraciones web paginadas con la política de acceso activa. Cada integración calculó las expectativas a partir de los HTML observados durante la misma consulta.

| Integración | Páginas | Intentos HTTP | Bytes de cuerpos | Extraídos | Exportados |
| --- | ---: | ---: | ---: | ---: | ---: |
| Books histórico | 1 | 2 | 51 447 | 20 | 7 |
| Books avanzado histórico | 1 | 2 | 51 447 | 20 | 10 |
| Estadísticas Books históricas | 1 | 2 | 51 447 | 20 | 1 |
| Books paginado | 3 | 4 | 153 698 | 60 | 10 |
| Estadísticas Books paginadas | 3 | 4 | 153 698 | 60 | 1 |
| Quotes paginado | 3 | 4 | 35 045 | 30 | 20 |

Books paginado registró 20 libros en cada documento. Conservó 36 después de WHERE y exportó los 10 primeros tras el ordenamiento global. Las cinco agregaciones de las tres páginas dieron `COUNT=60`, `SUM=2100.16`, `AVG=35.00266666666666`, `MIN=12.84` y `MAX=57.31`. Las URL efectivas fueron la raíz, `/catalogue/page-2.html` y `/catalogue/page-3.html` en el origen HTTPS de Books.

Quotes registró 10 citas por página y las agrupó en 20 autores. Las URL efectivas fueron la raíz, `/page/2/` y `/page/3/` en su origen HTTPS. Antes de usar `--allow-origin`, la CLI devolvió R01 y código 1. La prueba confirmó cero intentos HTTP en ese rechazo. Las tres consultas paginadas finalizaron por `max_pages_reached`. Sus archivos se generaron en `outputs/paginacion/` como `libros.csv`, `libros_estadisticas.json` y `autores.json`.

## Límites de validez

Las cifras de los fixtures se comparan contra datos controlados. Los sitios pueden cambiar estructura, contenido o política. El subconjunto de robots, el plazo cooperativo y las comprobaciones de rutas tienen el alcance indicado en [Seguridad HTTP](SEGURIDAD_HTTP_HITO3_FASE4.md). La aceptación docente de FIR como generación intermedia sigue pendiente de consulta.
