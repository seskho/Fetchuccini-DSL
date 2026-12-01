# Validación de Fetchuccini en la Fase 3

Verificación del **30 de noviembre de 2026**, zona America/Lima. El repositorio inició limpio en `hito3`, commit `657bf17793a56b7b1ae51743d3a9627c12f86cb5`. Se utilizó el entorno virtual de Windows con Python 3.12.14, ANTLR4 runtime 4.13.2, Requests 2.32.5, Beautiful Soup 4.14.3, Soup Sieve 2.8.3, urllib3 2.8.0 y pytest 9.0.2. La herramienta ANTLR utiliza el JAR oficial 4.13.2 y Java Temurin 25.0.4.1. No se incorporaron dependencias.

## Resultados ejecutados

Los comandos se ejecutaron desde la raíz del repositorio con `$pyFetch = ".\.venv\Scripts\python.exe"`.

| Momento | Comando | Aprobadas | Fallidas | Excluidas | Bloqueadas |
| --- | --- | ---: | ---: | ---: | ---: |
| Inicial | `& $pyFetch -m pytest -q` | 872 | 0 | 2 | 0 |
| Final | `& $pyFetch -m pytest -q` | 1151 | 0 | 3 | 0 |
| Inicial y final | `& $pyFetch tests/run_tests.py` | 9 de 9 | 0 | 0 | 0 |
| Integración web | `& $pyFetch -m pytest -q -s -m integration --run-live` | 3 | 0 | 1140 locales | 0 |
| Inicial y final | `& $pyFetch scripts/generate_antlr.py --check` | 3 artefactos | 0 | 0 | 0 |
| Inicial y final | `& $pyFetch -m pip check` | Compatible | 0 | 0 | 0 |
| Inicial y final | `& $pyFetch -m compileall -q src scripts tests` | Salida 0 | 0 | 0 | 0 |
| Inicial y final | `git diff --check` | Salida 0 | 0 | 0 | 0 |

La suite inicial tardó 5.57 s y la final 8.22 s. La integración web se ejecutó después de pasar 1140 pruebas locales y antes de añadir los últimos casos de front-end y runtime. `git status --short` y `git diff --stat` registraron el alcance local. El cliente HTTP, las dependencias y el PDF del Hito 2 quedaron intactos.

## Cobertura de la fase

- `test_phase3_frontend.py` prueba gramática, precedencia, símbolos, disponibilidad de campos, 16 fuentes y las posiciones S11–S17.
- `test_relational_runtime.py` cubre claves duplicadas, ausencia, igualdad tipada, LEFT JOIN con tablas vacías, el presupuesto del resultado, agrupación, las cinco agregaciones, HAVING y exportación.
- `test_ir_v3.py` cubre los seis nodos nuevos, el modo de fuente, round-trip, documentos alterados, reservadas históricas y límites de recurso.
- `test_phase3_cli.py` comprueba mapas de HTML, flags, rutas con Unicode y espacios, archivos de entrada protegidos y ausencia de efectos al encontrar IR inválida.
- `test_phase3_execution.py` verifica ejemplos, equivalencia con salidas JSON y CSV, estadísticas y datos HTTP.
- `test_ir_execution.py` conserva el aislamiento de v1 y v2 y lo amplía a v3. En cada caso se quita la fuente temporal y un proceso separado bloquea las conexiones y las importaciones de ANTLR, compilador, semántica, generados y constructor de IR.

Los cambios de expectativas históricas corresponden al nuevo conteo léxico de 76 y a que 3 pasa a ser una versión FIR admitida. Se mantienen los casos de versión incompatible con 4.

## Resultados de los fixtures

| Ejecución | Resultado observado |
| --- | --- |
| `join_local.wf` | Productos 4, inventario 5, tres filas izquierdas coinciden y una no. Se exportaron 4 filas. |
| `left_join_local.wf` | Se exportaron 5 filas, incluida Agenda con stock vacío. |
| `multi_join_local.wf` | Fuentes con 4, 5 y 3 filas. Se exportaron 5 filas después de dos uniones. |
| `group_local.wf` | Ocho filas, siete combinaciones de categoría y disponibilidad. |
| `aggregate_global.wf` | Un grupo sobre cuatro precios. COUNT 4, SUM 100.0, AVG 25.0, MIN 10.0 y MAX 40.0. |
| `having_local.wf` | Cuatro grupos antes de HAVING, tres después. |
| `relational_advanced.wf` | Cinco filas después de LEFT JOIN y WHERE. Dos grupos pasan HAVING. B tiene 2 filas, 5.0 unidades y 200.0 de valor. A tiene 3 filas, 5.0 unidades y 50.0 de valor. |

`run` de FIR v3 y `execute` sobre la consulta integral generaron el mismo JSON con SHA-256 `2ecf74ad0e08f810dfb5a8921fca78a39b4d76e11321f35c672093d16a802971`. La prueba reproduce la comparación en directorios separados y comprueba conteos, tipos, alias y bytes. Una variante CSV con DISTINCT, LIMIT y OFFSET también produce archivos idénticos por ambos caminos y conserva los encabezados.

Los siete ejemplos inválidos terminaron con código 1 y el diagnóstico S11 a S17 correspondiente. La suite confirma que un FIR inválido o una asociación HTML incompleta no inicia HTTP ni escribe resultados.

## Resultado HTTP

La página inicial de Books to Scrape mostró **20 registros con precio**. La consulta `books_statistics.wf` exportó un grupo con cantidad `20`, total `760.97`, promedio `38.048500000000004`, mínimo `13.99` y máximo `57.25`. La prueba calculó expectativas sobre los precios extraídos independientemente del archivo exportado. Las tres integraciones observadas fueron la consulta original, la avanzada y la estadística. Los conteos web describen la respuesta de esa ejecución.

## Límites

Las expectativas locales provienen de fixtures controlados. Las pruebas de red usan únicamente la página de demostración autorizada. La representación numérica es float salvo los conteos enteros. Los presupuestos de 16 fuentes, 100 000 filas intermedias por JOIN y los límites de FIR acotan casos definidos. Se mantienen los límites relativos a regex, DNS, tiempos HTTP y modificaciones concurrentes de archivos. [Arquitectura](ARQUITECTURA_HITO3.md) · [Guía de evidencias](ENTREGA_HITO3_FASE3.md).

