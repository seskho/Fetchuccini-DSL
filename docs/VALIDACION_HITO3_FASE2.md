# Validación de Fetchuccini en la Fase 2

Verificación del **30 de noviembre de 2026**, zona America/Lima. Se trabajó sobre `hito3` desde `dec1035e6ec72c9a6084ec68d7ef9401fc9ab9d1` con un árbol inicialmente limpio. El entorno de Windows utilizó Python 3.12.14 y Java Temurin 25.0.4.1 para regenerar y verificar ANTLR.

Las dependencias eran ANTLR runtime 4.13.2, Requests 2.32.5, Beautiful Soup 4.14.3, Soup Sieve 2.8.3, urllib3 2.8.0 y pytest 9.0.2. `pip check` confirmó compatibilidad antes y después. La fase no añade dependencias.

## Resultados ejecutados

En PowerShell se utilizó `$pyFetch = ".\.venv\Scripts\python.exe"`.

| Momento | Comando | Aprobadas | Fallidas | Excluidas | Bloqueadas | Observación |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Inicial | `& $pyFetch -m pytest -q` | 444 | 0 | 1 | 0 | Suite de la Fase 1, 4.09 s. |
| Final | `& $pyFetch -m pytest -q` | 872 | 0 | 2 | 0 | Suite sin red, 6.10 s. |
| Inicial y final | `& $pyFetch tests/run_tests.py` | 9 de 9 | 0 | 0 | 0 | Regresión histórica. |
| Final | `& $pyFetch -m pytest -q -s -m integration --run-live` | 2 | 0 | 872 | 0 | Integraciones de Books tradicional y avanzada, 1.46 s. |
| Inicial y final | `& $pyFetch scripts/generate_antlr.py --check` | 3 artefactos | 0 | 0 | 0 | Lexer, parser y Visitor coinciden byte por byte. |
| Inicial y final | `& $pyFetch -m pip check` | — | 0 | 0 | 0 | Dependencias consistentes. |
| Inicial y final | `& $pyFetch -m compileall -q src scripts tests` | — | 0 | 0 | 0 | Código de salida 0. |
| Inicial y final | `git diff --check` | — | 0 | 0 | 0 | Código de salida 0. |

`git status --short` y `git diff --stat` confirmaron el alcance local en `hito3`. El cliente HTTP, las dependencias, el fixture histórico y el PDF del Hito 2 quedaron intactos.

## Cobertura incorporada

| Prueba | Propiedades verificadas |
| --- | --- |
| `test_phase2_frontend.py` | 61 tokens, precedencia, listas y cláusulas válidas e inválidas, tipos, ámbitos, límites, aridad y posiciones. |
| `test_functions.py` | Las 14 funciones, tipos y valores efectivos, Unicode, ausencia, aridad, conversión, finitud y precisión dinámica. |
| `test_processing_runtime.py` | Cálculos secuenciales, filtros, esquema de salida, DISTINCT tipado, orden estable con nulos y ventana. |
| `test_ir_v2.py` | Esquemas v1/v2, nodos y datos manipulados, palabras reservadas históricas, posiciones, round-trip y fronteras de recursos. |
| `test_phase2_execution.py` | Equivalencia JSON y CSV, ejemplos, errores sin HTTP ni escritura, preservación de archivos y Books avanzado. |
| `test_ir_execution.py` | Ejecución de v1 y v2 en procesos aislados. Se retira el archivo fuente y se bloquean la red y los imports del compilador, ANTLR, generados, semántica y constructor IR. |

Las validaciones intermedias incluyeron los conjuntos históricos de front-end, runtime y seguridad HTTP, además de los esquemas FIR. Los casos de versión incompatible conservan la expectativa IR02 con una versión no admitida. Un documento que declare v2 y conserve indebidamente la forma v1 recibe IR03.

## Evidencia local observada

La CLI validó y compiló `examples/advanced_local.wf`, generando `outputs/compiled/advanced_local.fir.json` con versión 2. Luego se ejecutaron `run` y `execute` con `tests/fixtures/catalogo_avanzado.html`.

| Etapa | Resultado observado |
| --- | ---: |
| Encontrados | 8 |
| Conservados tras WHERE | 7 |
| Descartados por WHERE | 1 |
| Proyectados | 7 |
| Conservados tras DISTINCT | 6 |
| Duplicados eliminados | 1 |
| Omitidos por OFFSET | 1 |
| Descartados por LIMIT | 2 |
| Exportados | 3 |

Los dos caminos produjeron el mismo `outputs/avanzados/catalogo.json` con SHA-256 `50bf91505aad817aad6f9baf1567b7ae30ceb4d9f8673874cbdca1f0f1ee39ff`. Contenía HISTORIA MODERNA, PYTHON BÁSICO y ÁLGEBRA, con costos 27.0, 18.0 y 13.5 en ese orden. La prueba de equivalencia también recompiló la consulta con salida CSV y comparó conteos, registros, encabezados y bytes en directorios separados.

La demostración con `filters_advanced.wf` exportó cuatro registros. `distinct_local.wf` produjo cuatro secciones en su orden de primera aparición. `empty_local.wf` produjo el encabezado `nombre,costo` y cero filas. La variante de prueba JSON de LIMIT 0 produjo `[]`. El FIR histórico `outputs/compiled/catalogo_local.fir.json` se cargó como v1 y exportó dos registros a partir de tres.

Se verificaron los cuatro ejemplos de error con salida 1. S09 apuntó a la línea 3, columna 6. S10 apuntó a la línea 4, columna 9. S18 apuntó a la línea 3, columna 9. S19 apuntó a la línea 3, columna 17. Cada fixture falla en la fase semántica.

## Integración externa observada

La ejecución de `examples/books_advanced.wf` sobre Books to Scrape encontró **20**, conservó **10**, descartó **10** y exportó **10** a `outputs/avanzados/libros_filtrados.csv`. Se leyeron los encabezados `titulo,precio,oferta` y el orden de oferta fue ascendente. La integración calculó expectativas independientes sobre el HTML recibido y comprobó el filtro, el descuento del 10 %, las columnas, el orden y el límite. La consulta tradicional encontró 20 y exportó 7. Las pruebas no fijan esos conteos de la web.

## Límites de la evidencia

Los resultados locales corresponden al fixture controlado. Los resultados externos corresponden a la respuesta obtenida en esta ejecución. El cliente sigue limitado a HTML estático de los orígenes autorizados. El cálculo usa float finito, las expresiones regulares conservan sus límites operativos y el tiempo de red incluye las restricciones descritas en la arquitectura. [Arquitectura](ARQUITECTURA_HITO3.md) · [Demostración y capturas](ENTREGA_HITO3_FASE2.md).

