# Entrega del Hito 3, Fase 1

> Nota histórica de la Fase 2. La implementación de esta entrega se integró posteriormente en `hito3` con el commit `dec1035e`. Los resultados de validación de la Fase 1 corresponden a su ejecución original.

## A. Estado inicial

El desarrollo se realizó en `hito3`, desde `50bd7e9`, con el Hito 2 integrado y el árbol inicialmente limpio. Se reutilizó Python 3.12.14 del entorno `.venv`, con dependencias compatibles. El 30 de noviembre de 2026, antes de los cambios, la suite aprobó 229 pruebas y excluyó una integración externa; las nueve pruebas históricas y los tres módulos ANTLR también se verificaron.

Ya existían dataclasses y exportación JSON de IR para inspección, además de paréntesis, negativos, S01-S08 y el runtime funcional. Faltaban deserialización, validación estricta y ejecución independiente desde un archivo. Se detectaron además una colisión posible entre FIR y EXPORT y un RecursionError no controlado en fuente muy anidada.

## B. Archivos existentes modificados

| Archivo | Propósito |
| --- | --- |
| `README.md` | Estado de Hito 3, FIR, CLI, compatibilidad, diagnósticos, límites y comandos reproducibles. |
| `src/compiler.py` | Convertir límites de recursión del parser/visitas en P02 controlado, preservando el pipeline. |
| `src/driver.py` | Reutilizar el workflow común manteniendo argumentos, tupla histórica y `--emit-ir .json`; proteger destinos. |
| `src/ir/serialization.py` | Mantener las APIs de exportación y añadir carga, reconstrucción explícita, validación, lectura limitada y round-trip. |
| `src/semantic/semantic_checker.py` | Reutilizar validadores de dominio independientes de ANTLR conservando S01-S08, tabla y posiciones. |

Son cinco archivos existentes modificados. La gramática, los modelos, los módulos del runtime y los artefactos ANTLR no necesitan cambios para la carga FIR. Los documentos y PDF de los hitos anteriores se conservan. Las APIs de ejecución reciben planes ya validados por el front-end o cargador; un llamador que construya dataclasses manualmente debe usar `validate_plan` antes de ejecutarlas.

## C. Archivos nuevos

| Archivo | Propósito |
| --- | --- |
| `src/cli.py` | Interfaz canónica validate, compile, run y execute. |
| `src/workflow.py` | Operaciones compartidas, importación diferida del compilador, ejecución y conflictos de destinos. |
| `src/domain_validation.py` | Reglas estáticas compartidas de URL, alias, CSS, regex, extractores, números, tipos y operadores. |
| `src/ir/errors.py` | Diagnósticos IR01-IR05, fase ir y ruta estructural. |
| `src/ir/validator.py` | Esquema v1, estructura, semántica y presupuestos de recursos. |
| `tests/test_ir_serialization.py` | Round-trip, posiciones, determinismo y compatibilidad. |
| `tests/test_ir_validation.py` | IR manipulada, diagnósticos, límites y ausencia de efectos. |
| `tests/test_cli.py` | CLI, ayudas, argumentos, rutas, códigos de salida y conflictos. |
| `tests/test_ir_execution.py` | Equivalencia de resultados e independencia en otro proceso. |
| `tests/test_domain_validation.py` | Dominio sin ANTLR y palabras reservadas coherentes con el lexer. |
| `tests/test_compiler_recursion.py` | Regresión del error de recursión en fuente. |
| `docs/PLAN_HITO3.md` | Cinco fases y separación entre alcance actual y futuro. |
| `docs/ARQUITECTURA_HITO3.md` | Compilación y ejecución separadas, ruta directa y dependencias. |
| `docs/ESPECIFICACION_IR.md` | FIR v1, nodos, tipos, restricciones, errores y compatibilidad. |
| `docs/VALIDACION_HITO3_FASE1.md` | Entorno, baseline, resultados y evidencia real. |
| `docs/ENTREGA_HITO3_FASE1.md` | Inventario, decisiones, comandos y guía de evidencias. |

Son 16 archivos nuevos: cinco módulos, seis archivos de prueba y cinco documentos. Los FIR y datos producidos bajo outputs son resultados reales ignorados por Git. No se agrega el entorno virtual ni el JAR local al código fuente. No se añaden dependencias.

## D. Funcionalidades nuevas

La exportación JSON del Hito 2 se convierte en FIR ejecutable: se puede compilar una vez, retirar la fuente y ejecutar después el archivo intermedio en otro proceso. El lector reconstruye las mismas dataclasses tras validar esquema y dominio; no recompila el programa.

La nueva CLI separa validación, compilación, ejecución FIR y ejecución directa. Una IR modificada no puede omitir las reglas S01-S08, introducir nodos desconocidos ni decidir imports o clases arbitrarias. Los errores se reportan en fase ir con ruta estructural y se aplican límites de recursos.

## E. Arquitectura resultante

```text
Compilación:
.wf → ANTLR → semántica → ExecutionPlan → serialización → .fir.json

Ejecución independiente:
.fir.json → lectura limitada → esquema → reconstrucción → dominio → runtime → datos

Ejecución directa:
.wf → compilación → plan validado → mismo runtime → datos
```

El compilador solo se importa para operaciones con fuente. El dominio se comparte entre Visitor y validador sin importar ANTLR. `ExecutionPlan` sigue siendo la única IR central; no se creó un segundo AST ejecutable. La descripción detallada y los diagramas están en [ARQUITECTURA_HITO3.md](ARQUITECTURA_HITO3.md).

## F. Validación

El baseline fue 229 pruebas locales aprobadas, una integración externa excluida y 9/9 históricas aprobadas. El cierre final fue **444 pruebas locales aprobadas, cero fallidas, una excluida y cero bloqueadas**, en 4.24 s. La integración externa aprobó **una prueba**, con 444 locales excluidas, en 1.37 s. Las nueve históricas y los tres artefactos ANTLR volvieron a verificarse; pip check, compileall y git diff --check terminaron satisfactoriamente. Los comandos, entorno y resultados completos están en [VALIDACION_HITO3_FASE1.md](VALIDACION_HITO3_FASE1.md).

La demostración local observó 3 encontrados, 2 conservados, 1 descartado y 2 exportados por ambos caminos. El JSON directo y el generado desde FIR tuvieron el mismo hash. La ejecución FIR real de Books observó 20/7/13/7 en la respuesta del 30 de noviembre, sin fijar esas cifras como requisito del servidor.

## G. Independencia del runtime

La prueba automatizada crea una copia temporal de la fuente, compila, renombra esa copia y abre otro proceso Python. Allí bloquea imports de ANTLR, compilador, generados, semántica y PlanBuilder, además de conexiones de red. `run` carga FIR, usa HTML local y produce los registros esperados.

No se elimina ni renombra una consulta real del repositorio. El aislamiento se comprueba ejecutando el proceso, no por una afirmación derivada de leer imports. Las pruebas de equivalencia comparan planes, registros, cuatro conteos, bytes, JSON interpretado y encabezados CSV.

## H. Comandos de demostración

Desde la raíz del repositorio, en PowerShell:

```powershell
$pyFetch = ".\.venv\Scripts\python.exe"

# 1. Validar una consulta
& $pyFetch -m src.cli validate examples/books_demo.wf

# 2. Mostrar tokens
& $pyFetch -m src.cli validate examples/books_demo.wf --tokens

# 3. Compilar a FIR; escribe outputs/compiled/catalogo_local.fir.json
& $pyFetch -m src.cli compile examples/catalogo_local.wf

# 4. Ruta personalizada relativa a outputs
& $pyFetch -m src.cli compile examples/books_demo.wf --output "compiled/consulta á.fir.json"

# 5. Ejecutar FIR con HTML local
& $pyFetch -m src.cli run outputs/compiled/catalogo_local.fir.json --html tests/fixtures/catalogo.html

# 6. Ejecutar directamente la fuente con el mismo HTML
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html

# 7. Ejecutar FIR contra Books to Scrape autorizado
& $pyFetch -m src.cli compile examples/books_demo.wf
& $pyFetch -m src.cli run outputs/compiled/books_demo.fir.json

# 8. Detectar S05 sin generar FIR; termina con código 1
& $pyFetch -m src.cli compile tests/invalid/S05_regex_invalida.wf

# 9. Crear una entrada FIR manipulada de demostración, sin cambiar la válida
@'
import json
from pathlib import Path
source = Path("outputs/compiled/catalogo_local.fir.json")
document = json.loads(source.read_text(encoding="utf-8"))
document["ir_version"] = 99
Path("outputs/compiled/invalida.fir.json").write_text(
    json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8"
)
'@ | & $pyFetch -
& $pyFetch -m src.cli run outputs/compiled/invalida.fir.json --html tests/fixtures/catalogo.html

# 10. Suite local, regresión y artefactos
& $pyFetch -m pytest -q
& $pyFetch tests/run_tests.py
& $pyFetch scripts/generate_antlr.py --check
& $pyFetch -m pip check
& $pyFetch -m compileall -q src scripts tests

# Integración externa optativa
& $pyFetch -m pytest -q -s -m integration --run-live
```

El paso 9 construye deliberadamente una entrada inválida para demostrar IR02. No falsifica una salida del programa ni sustituye el FIR original. Los pasos que ejecutan un plan sustituyen su archivo de datos solo al completar la exportación.

Las ayudas se obtienen con `python -m src.cli --help` y `<subcomando> --help`. La CLI nueva requiere `.fir.json` al escribir FIR; la compatibilidad antigua permite `python src/driver.py examples/books_demo.wf --emit-ir planes/books.json`.

## I. Defectos corregidos y decisiones

| Situación anterior | Corrección / decisión | Evidencia |
| --- | --- | --- |
| Solo se exportaba IR para inspección. | Cargador, reconstrucción tipada y validador v1, sin cambiar arbitrariamente el formato. | Round-trip y carga del FIR histórico. |
| La validación de URL/tipos/CSS estaba ligada al Visitor. | Extraer reglas estáticas a `domain_validation.py`, reutilizadas por ambos caminos. | Prueba de imports bloqueados y paridad de reglas. |
| FIR manual podía contener estructura no comprobada. | Esquema exacto, nodos explícitos, errores IR01-IR05 y límites. | Entradas manipuladas y ausencia de efectos. |
| FIR y EXPORT podían resolver al mismo archivo en `--emit-ir` histórico. | Comparación de rutas canónicas e identidad de archivos existentes antes de escribir o hacer HTTP. | Regresión de colisiones, incluido el FIR de entrada de run. |
| Fuente muy anidada podía mostrar RecursionError. | P02 controlado con posición disponible, sin cambiar el límite global de recursión. | Cuatro regresiones específicas de compilación. |

Los niveles 128 y 100 000 se aplican a nodos FIR tipados, no a caracteres, listas o líneas. El tamaño máximo es 5 MiB. El esquema sigue en versión 1; no hay nuevas construcciones, modelos vacíos ni dependencias añadidas.

## J. Estado y aceptación

Los criterios verificables de aceptación son:

1. Regresiones anteriores conservadas, incluidas las nueve consultas históricas y S01-S08.
2. Round-trip completo de campos, lógica, tipos, posiciones y destinos.
3. Validación estricta del FIR, errores por fase y ausencia de efectos ante entradas inválidas.
4. Cuatro subcomandos funcionales y driver histórico compatible.
5. Ejecución en otro proceso sin fuente ni ANTLR y resultados equivalentes a ejecución directa.
6. Escrituras confinadas y atómicas, conflictos bloqueados y seguridad HTTP conservada.
7. Documentación y evidencia auténtica de esta fase.

La tabla final confirma estos criterios: **Fase 1 completada**. No quedan componentes parciales ni pruebas bloqueadas en el alcance encargado. Siguen pendientes las fases 2–5 y la consulta del equipo al docente sobre la alternativa a LLVM. Las limitaciones operativas documentadas no se presentan como componentes implementados a medias ni como seguridad universal.

No se incluyen en esta entrega commits, push o cambios sobre main. El checkout hito3 mantiene los cambios para revisión.

## K. Preparación para las fases 2–5

La base ofrece nodos definidos, validación compartida, reconstrucción explícita, formato versionado e interfaces estables. Una extensión nueva debe incorporarse coherentemente al modelo, esquema, compilador, runtime y tests; no se aceptará por ignorar propiedades desconocidas.

Las fases futuras incluyen transformaciones y funciones, proyección y filtros avanzados, ordenamiento/límites, agrupaciones/agregaciones, fuentes/uniones, paginación y validación final. No se añaden todavía sus palabras reservadas ni ejemplos aparentemente ejecutables. El detalle está en [PLAN_HITO3.md](PLAN_HITO3.md).

## L. Guía de evidencias para el informe final

Las capturas deben proceder de ejecutar los comandos reales. No se generaron capturas artificiales ni una presentación o informe final. Antes de capturar, se asigna `$pyFetch` como en los comandos anteriores.

| Evidencia | Archivo que abrir | Comando exacto | Resultado y parte que capturar | Requisito que respalda |
| --- | --- | --- | --- | --- |
| 1. Compilación válida | `examples/catalogo_local.wf` | `& $pyFetch -m src.cli compile examples/catalogo_local.wf` | Consulta completa y terminal con éxito/ruta FIR; no presentar EXPORT como ejecutado por compile. | Front-end y generación de código intermedio. |
| 2. FIR generado | `outputs/compiled/catalogo_local.fir.json` | `Get-Content -LiteralPath outputs/compiled/catalogo_local.fir.json` | Envoltorio ir_version=1 y nodo ExecutionPlan, mostrando la ruta del archivo. | Artefacto compilado persistente. |
| 3. Nodos IR | El mismo FIR | `& $pyFetch -m json.tool outputs/compiled/catalogo_local.fir.json` | FieldPlan, Comparison, Identifier/NumberLiteral, tipos y posiciones; conservar datos originales. | Representación estructurada y trazabilidad. |
| 4. Ejecución FIR local | FIR y `tests/fixtures/catalogo.html` | `& $pyFetch -m src.cli run outputs/compiled/catalogo_local.fir.json --html tests/fixtures/catalogo.html` | Comando completo, conteos reales y ruta de resultados. | Backend independiente con entrada controlada. |
| 5. Datos JSON/CSV | `outputs/catalogo/productos.json` | `Get-Content -LiteralPath outputs/catalogo/productos.json` | Registros y valores numéricos reales; relacionarlos con el fixture. Para CSV usar el ejemplo Books y fixture. | Extracción, filtrado y exportación. |
| 6. IR inválida | `outputs/compiled/invalida.fir.json` preparado en el paso 9 | `& $pyFetch -m src.cli run outputs/compiled/invalida.fir.json --html tests/fixtures/catalogo.html` | Versión 99 del documento y terminal con IR02/código 1; no simular un error en una imagen. | Validador de código intermedio. |
| 7. Error semántico | `tests/invalid/S05_regex_invalida.wf` | `& $pyFetch -m src.cli compile tests/invalid/S05_regex_invalida.wf` | Fuente y S05 con fase/posición; ausencia de FIR nuevo verificada en prueba. | Conservación de reglas semánticas. |
| 8. Equivalencia | `tests/test_ir_execution.py` | `& $pyFetch -m pytest tests/test_ir_execution.py::test_direct_and_loaded_fir_produce_identical_results -q` | Aserciones de planes/conteos/bytes y aprobación de casos JSON/CSV. | Equivalencia de ejecución directa e intermedia. |
| 9. Independencia de ANTLR | `tests/test_ir_execution.py` | `& $pyFetch -m pytest tests/test_ir_execution.py::test_run_fir_without_source_or_antlr_in_an_independent_process -q` | Código que retira la fuente y bloquea imports, junto con la ejecución aprobada. | Separación real del compilador y runtime. |
| 10. Suite completa | `docs/VALIDACION_HITO3_FASE1.md` y terminal | `& $pyFetch -m pytest -q` | Comando, número real de aprobadas/fallidas/excluidas y fecha/entorno; no reutilizar un conteo histórico. | Resultados de validación del compilador. |

Para comprobar un código de salida en PowerShell, ejecutar `$LASTEXITCODE` inmediatamente después del comando Python. Las pruebas inválidas deben terminar con 1; los errores de argumentos, con 2.

Se pueden guardar transcripciones auténticas, por ejemplo `& $pyFetch -m pytest -q | Tee-Object -FilePath outputs/validacion_fase1.txt`, conservando el contenido que produzca la ejecución. No se deben editar los resultados para presentarlos como aprobados.

El informe final puede incorporar la justificación del DSL, los diagramas, la especificación FIR, las tablas de validación, los defectos corregidos y estas evidencias. Debe distinguir lo implementado de las fases propuestas y la elección técnica de IR de la aprobación formal del docente de una alternativa a LLVM.
