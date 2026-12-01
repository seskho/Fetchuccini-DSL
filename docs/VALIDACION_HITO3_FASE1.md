# Validación del Hito 3, Fase 1

## Entorno y punto de partida

Fecha de ejecución: **30 de noviembre de 2026**, zona **America/Lima**. Repositorio Fetchuccini-DSL, checkout existente `webfetch`, rama `hito3`, commit de partida `50bd7e9` (`Merge pull request #1 from seskho/hito2`). El árbol inicial estaba limpio; el Hito 2 estaba integrado antes de comenzar esta fase.

Se utilizó el entorno virtual existente con Python **3.12.14**. Las dependencias fijadas son:

| Dependencia | Versión |
| --- | --- |
| antlr4-python3-runtime | 4.13.2 |
| requests | 2.32.5 |
| beautifulsoup4 | 4.14.3 |
| soupsieve | 2.8.3 |
| urllib3 | 2.8.0 |
| pytest | 9.0.2 |

La fase no añade librerías. Java Temurin **25.0.4.1** y el JAR oficial 4.13.2 se usan únicamente para verificar correspondencia de artefactos. Las pruebas principales emplean HTML local, directorios temporales y red simulada; la integración externa se solicita por separado.

## Resultados iniciales ejecutados

Los comandos se ejecutaron antes de editar código. En PowerShell se asignó `$pyFetch = ".\.venv\Scripts\python.exe"`.

| Comando | Aprobadas | Fallidas | Excluidas | Bloqueadas | Observación |
| --- | ---: | ---: | ---: | ---: | --- |
| `& $pyFetch -m pytest -q` | 229 | 0 | 1 | 0 | Regresión completa de partida, 2.75 s. |
| `& $pyFetch tests/run_tests.py` | 9 | 0 | 0 | 0 | Nueve consultas históricas. |
| `& $pyFetch scripts/generate_antlr.py --check` | 3 artefactos | 0 | 0 | 0 | Lexer, parser y Visitor idénticos a la generación actual. |
| `& $pyFetch -m pip check` | Sin incompatibilidades | 0 | 0 | 0 | Entorno funcional. |
| `& $pyFetch -m compileall -q src scripts tests` | Código 0 | 0 | 0 | 0 | Sin errores de compilación Python. |
| `git diff --check` | Código 0 | 0 | 0 | 0 | Árbol inicial sin diferencias problemáticas. |

Estas cifras son de la ejecución actual del baseline; los conteos históricos del 18 de noviembre se conservaron como antecedentes, sin presentarlos como pruebas nuevas.

## Resultados finales ejecutados

| Comando | Aprobadas | Fallidas | Excluidas | Bloqueadas | Observación |
| --- | ---: | ---: | ---: | ---: | --- |
| `& $pyFetch -m pytest -q` | **444** | **0** | **1** | **0** | Suite local final, 4.24 s, sin red real. |
| `& $pyFetch tests/run_tests.py` | 9 | 0 | 0 | 0 | Regresión histórica sin eliminar consultas. |
| `& $pyFetch -m pytest -q -s -m integration --run-live` | 1 | 0 | 444 | 0 | Integración externa, 1.37 s. |
| `& $pyFetch scripts/generate_antlr.py --check` | 3 artefactos | 0 | 0 | 0 | Coincidencia byte por byte; no se editaron los generados. |
| `& $pyFetch -m pip check` | Sin incompatibilidades | 0 | 0 | 0 | Mismas dependencias. |
| `& $pyFetch -m compileall -q src scripts tests` | Código 0 | 0 | 0 | 0 | Sin errores de compilación Python. |
| `git diff --check` | Código 0 | 0 | 0 | 0 | Sin errores de whitespace. |

La integración excluida de la suite normal se ejecutó explícitamente por separado; no es un bloqueo ni un fallo. No quedaron pruebas fallidas o bloqueadas al cerrar esta fase. Se confirmaron la rama hito3 y la conservación de los PDF históricos. Los cambios permanecen sin commit ni push.

Además, se comprobaron los enlaces y bloques Markdown de README y los cinco documentos nuevos: cero enlaces locales rotos o bloques sin cerrar. Los dos documentos JSON completos de la especificación pasaron `plan_from_dict` y su round-trip con `plan_to_dict`; son ejemplos de esquema, no evidencia inventada de una consulta compilada.

## Casos incorporados y criterios

| Archivo | Casos / propiedad comprobada |
| --- | --- |
| `tests/test_ir_serialization.py` | Round-trip en memoria y archivo, planes Hito 1/Hito 2, EACH, tipos, Unicode, regex, negativos, lógica anidada, posiciones y determinismo. |
| `tests/test_ir_validation.py` | Documento y nodos incorrectos, propiedades faltantes/desconocidas, tipos, duplicados, versión, números/booleanos, posiciones, límites y reglas semánticas del plan. |
| `tests/test_cli.py` | Los cuatro subcomandos, ayudas, argumentos, sufijos, rutas, códigos de salida, fallos sin escritura/HTTP y conflictos FIR/EXPORT. |
| `tests/test_ir_execution.py` | Equivalencia JSON/CSV y proceso separado sin fuente, compilador ni ANTLR. |
| `tests/test_domain_validation.py` | Reglas de dominio sin ANTLR y coincidencia de palabras reservadas con el lexer. |
| `tests/test_compiler_recursion.py` | Programas fuente con anidamiento que excede la recursión disponible producen P02 controlado, sin traceback. |

Se preservan las consultas y expectativas anteriores, incluidos S01-S08, agrupación, números negativos, tipos, None, cortocircuito, regex, seguridad HTTP, salidas y driver histórico. Los tests de FIR exigen códigos IR01-IR05 concretos; no usan un rechazo léxico/sintáctico como evidencia de validación de IR.

Las entradas inválidas no deben acceder a la red ni generar resultados. En run, la carga FIR completa su validación antes de leer el HTML elegido o ejecutar extractores. Las APIs de ejecución reciben planes ya validados; un consumidor que los construya manualmente debe validarlos explícitamente. Los casos de escritura fallida conservan los archivos válidos previos.

## Ejecución local y equivalencia observada

```powershell
& $pyFetch -m src.cli validate examples/catalogo_local.wf
& $pyFetch -m src.cli compile examples/catalogo_local.wf
& $pyFetch -m src.cli run outputs/compiled/catalogo_local.fir.json --html tests/fixtures/catalogo.html
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html
```

La validación y compilación conservaron el hash del resultado de datos que ya existía. La compilación produjo únicamente `outputs/compiled/catalogo_local.fir.json`. Los dos caminos de ejecución observaron **3 encontrados, 2 conservados, 1 descartado y 2 exportados**.

El archivo JSON del catálogo obtenido por ambos caminos tuvo el mismo SHA-256:

```text
190656bc10898839efa7668dbc5f6aa266a145e3001fbb207eb7ba2281f4cc76
```

La prueba parametrizada `test_direct_and_loaded_fir_produce_identical_results` utiliza directorios temporales distintos y comprueba igualdad de planes reconstruidos, cuatro conteos, valores de registros y bytes de los archivos para JSON y CSV. Para CSV verifica además encabezados; para JSON vuelve a interpretar el contenido.

## Independencia real del runtime

`test_run_fir_without_source_or_antlr_in_an_independent_process` realiza esta secuencia efectiva:

1. Copia la consulta del catálogo a un archivo temporal con espacios y Unicode.
2. La compila a FIR mediante la CLI.
3. Renombra la fuente temporal, haciendo que su ruta original deje de existir.
4. Abre otro proceso Python y bloquea las importaciones de `antlr4`, `src.compiler`, `src.generated`, `src.semantic` y `src.ir.plan_builder`.
5. Bloquea DNS y conexiones de red en ese proceso.
6. Ejecuta `run` con el FIR y el HTML local, sin pasar la ruta de la fuente.
7. Comprueba código de salida, conteos y datos exportados.

La consulta original del repositorio no se elimina. El aislamiento se verifica mediante ejecución real, no solo inspeccionando que el subcomando no llame al parser.

```powershell
& $pyFetch -m pytest tests/test_ir_execution.py::test_run_fir_without_source_or_antlr_in_an_independent_process -q
& $pyFetch -m pytest tests/test_ir_execution.py::test_direct_and_loaded_fir_produce_identical_results -q
```

## Compatibilidad y rechazos observados

Se cargó mediante el nuevo lector un FIR histórico existente, `outputs/planes/books_plan.json`, que contenía tres campos y formato CSV. La extensión `.json` anterior sigue siendo legible; la CLI nueva genera convencionalmente `.fir.json`.

La compilación de `tests/invalid/S05_regex_invalida.wf` produjo S05 en línea 2, columna 24, código de salida 1 y ningún FIR nuevo. Un documento de demostración con `ir_version=99` produjo IR02 y código 1. Las rutas inseguras y las colisiones de salida se prueban antes de HTTP o exportación.

El defecto previo de colisión entre `--emit-ir` histórico y EXPORT se cubre con regresión. También se corrige el RecursionError no controlado del parser/visitas sobre fuente muy anidada: se informa P02 de fase syntax. Ese límite efectivo de recursión de Python no debe confundirse con el límite explícito de 128 niveles de nodos FIR, que usa IR05.

## Integración externa

```powershell
& $pyFetch -m src.cli compile examples/books_demo.wf
& $pyFetch -m src.cli run outputs/compiled/books_demo.fir.json
& $pyFetch -m pytest -q -s -m integration --run-live
```

La ejecución FIR de Books to Scrape observó **20 encontrados, 7 conservados, 13 descartados y 7 exportados**, escribiendo `outputs/libros.csv`. Son cantidades de la respuesta obtenida el 30 de noviembre de 2026, no constantes que la prueba exija al servidor. El origen, TLS, IP efectiva y las demás políticas HTTP existentes se mantienen.

## Limitaciones de la evidencia

Los fixtures y mocks permiten resultados repetibles y errores controlados, pero no representan todas las páginas, redes o sistemas operativos. La integración real verifica un origen autorizado concreto; no prueba navegación arbitraria.

FIR tiene límites explícitos y rechaza estructura desconocida; no se promete seguridad universal frente a entrada hostil. Se conservan regex sin timeout individual, plazo HTTP cooperativo sin interrupción dura del DNS de sistema y un directorio de salida local controlado, sin garantía frente a modificaciones hostiles simultáneas del sistema de archivos.

Los documentos históricos y PDF anteriores permanecen intactos. La aceptación académica de generación intermedia sin LLVM requiere consulta del equipo con el docente.

## Estado final de la Fase 1

**Completado:** compilación FIR, deserialización y validación v1, cuatro subcomandos, compatibilidad histórica, diagnósticos, límites, colisiones, independencia y equivalencia, documentación y evidencias.

**Parcial:** no quedan componentes parciales dentro del núcleo encargado. Las limitaciones operativas anteriores se mantienen documentadas.

**Bloqueado:** ninguna validación quedó bloqueada por entorno, Java, dependencias o conectividad.

**Pendiente:** las fases 2–5 y la confirmación académica del equipo con el docente. No se elaboraron el informe universitario final, la presentación ni el video en esta fase.
