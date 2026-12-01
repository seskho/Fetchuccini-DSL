# Mejoras de experiencia de la CLI de Fetchuccini 1.0

## Problema y alcance

El compilador y el runtime ya completaron las cuatro fases funcionales. Sus salidas extensas de terminal dificultaban distinguir navegación, filas, grupos y resultados. Además, era necesario abrir el JSON o CSV para inspeccionar el resultado.

Este cambio se limita a presentación. `execute` sigue compilando una sola vez y ejecutando en un solo comando. No se añaden construcciones, reglas semánticas, versiones FIR ni algoritmos. Los bytes de JSON, CSV y FIR deben coincidir con los del baseline para las mismas entradas.

## Estado inicial registrado

Verificación del 1 de diciembre de 2026 en Windows, rama `hito3`, desde `1233f90738b4706e767334dff940860d4656a3d1`, con Python 3.12.14 del entorno `.venv`. La consulta personal `examples/mi_consulta.wf` se conserva.

| Comprobación anterior a los cambios | Resultado real |
| --- | --- |
| Suite local | 1509 aprobadas, 0 fallidas, 6 excluidas, 16.56 s. |
| Pruebas históricas | 9/9 aprobadas. |
| ANTLR | Tres módulos idénticos byte por byte a las gramáticas. |
| Dependencias | `pip check` sin incompatibilidades. |

Se generaron referencias SHA-256 de diez artefactos deterministas antes de modificar la presentación. Esos valores se incluyen más adelante y no sustituyen la comparación posterior.

## Presentación y arquitectura

La CLI moderna selecciona presentación visual cuando stdout es interactivo. `src/presentation.py` contiene TerminalPresenter y sanitize_text. `src/cli.py` elige el modo y `src/workflow.py` entrega al presentador los resultados de compilación, plan y ExecutionResult. Si no recibe presentador, workflow conserva sus mensajes históricos.

```text
Compilación existente → plan → runtime existente → ExecutionResult
                                                     ↓
                                            TerminalPresenter
                                                     ↓
                                            Rich Console / tablas
```

El presentador no extrae datos, no hace HTTP, no vuelve a ejecutar filtros ni agregaciones y no lee otra vez el archivo exportado para construir la vista previa. La serialización existente permite mostrar el plan en memoria sin escribir FIR por usar --verbose. `run` conserva su ejecución independiente de fuente y ANTLR.

La presentación organiza compilación, resumen, navegación, JOIN y agrupaciones según las operaciones del plan. La vista previa respeta las columnas y filas finales del exportador. Sus índices, truncamiento y formato numérico son exclusivamente visuales. El archivo conserva valores completos, tipos y precisión.

Los textos externos no se interpretan como markup Rich. La sanitización visible neutraliza secuencias de control sin modificar las filas originales. En modo visual, `--tokens` solicitado explícitamente conserva los lexemas y representa sus controles de forma visible. Los tokens incluidos por `--verbose` redactan las URL sensibles. El FIR mostrado en pantalla y las URL de navegación también protegen credenciales, consultas y fragmentos, sin alterar el FIR guardado.

## Dependencia añadida

Se fija [Rich 15.0.0](https://pypi.org/project/rich/15.0.0/) en `requirements.txt`. Es una dependencia de presentación, sin incorporarse a los modelos, la semántica o los motores de procesamiento. No se actualizan los pins anteriores.

En el entorno utilizado, pip instaló markdown-it-py 4.3.0 y mdurl 0.1.2 como transitivas y reutilizó Pygments 2.21.0. No son nuevas dependencias directas declaradas por Fetchuccini.

## Opciones y compatibilidad

| Opción / contexto | Resultado |
| --- | --- |
| `--preview N`, execute y run | De 0 a 100 filas visibles. Predeterminado 10. Cero desactiva la vista previa. No cambia LIMIT ni la exportación. |
| `--plain`, cuatro subcomandos | Fuerza salida histórica y prevalece sobre --preview. |
| Salida no interactiva, pipes o redirecciones | Texto plano automático, sin tablas de vista previa ni ANSI innecesario. |
| `NO_COLOR` | Desactiva colores, conservando la información. |
| `--tokens` | Tokens reales y completos con tipo, lexema, línea y columna. |
| `--verbose` | Símbolos, FIR en memoria y navegación detallada cuando están disponibles. |

Los códigos de salida permanecen en 0 para éxito, 1 para fallo de operación y 2 para argumentos incorrectos. Los diagnósticos conservan códigos, mensajes y posiciones disponibles. No se muestran estados aprobados de etapas que no se ejecutaron.

El driver histórico y `run_compiler(...)` mantienen su interfaz. El modo plano no añade la vista previa visual. La independencia FIR v1–v4 y las políticas de seguridad siguen siendo requisitos de regresión.

## Comandos de demostración

Desde la raíz, en una terminal interactiva para observar tablas:

```powershell
$pyFetch = ".\.venv\Scripts\python.exe"

# Un solo comando valida, ejecuta y muestra los resultados
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html

# Consulta avanzada y paginación, sin internet
& $pyFetch -m src.cli execute examples/advanced_local.wf --html tests/fixtures/catalogo_avanzado.html
& $pyFetch -m src.cli execute examples/pagination_local.wf --pages-manifest tests/fixtures/pagination/manifest.json
& $pyFetch -m src.cli execute examples/pagination_relational.wf --pages-manifest tests/fixtures/pagination_relational/manifest.json

# Control exclusivo de la vista previa
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html --preview 20
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html --preview 0
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html --plain

# Separación académica de compilación y ejecución
& $pyFetch -m src.cli compile examples/pagination_relational.wf
& $pyFetch -m src.cli run outputs/compiled/pagination_relational.fir.json --pages-manifest tests/fixtures/pagination_relational/manifest.json

# Tokens, detalles y diagnóstico
& $pyFetch -m src.cli validate examples/books_pagination.wf --tokens
& $pyFetch -m src.cli validate examples/advanced_local.wf --verbose
& $pyFetch -m src.cli validate tests/invalid/S20_paginacion_invalida.wf
```

No hace falta ejecutar validate antes de execute. Los comandos de compilación y ejecución FIR siguen disponibles para demostrar la separación de etapas.

## Ejemplos reales de terminal

Fragmentos obtenidos al ejecutar las demostraciones en PowerShell con terminal interactiva y `NO_COLOR`. Se omiten algunas líneas de cada pantalla.

```text
FETCHUCCINI 1.0
Archivo: examples/catalogo_local.wf
Modo: HTML local

02 — Resumen de ejecución
  Páginas procesadas               1
  Registros extraídos              3
  Conservados tras WHERE           2
  Registros exportados             2

03 — Vista previa de resultados
  #   titulo                     enlace     precio   disponibilidad
  1   Álgebra, "edición" nueva   uno.html     12.5   En stock
  2   Cuentos                    null           20   En stock
```

```text
Archivo: examples/pagination_local.wf
Registros por página en FETCH: 1: 2 · 2: 2 · 3: 2

03 — Vista previa de resultados
  #   codigo   nombre    precio
  1   P05      Manual        15
  2   P02      Revista       20
  3   P06      Atlas         25

  Archivo: outputs/paginacion/catalogo.csv
  Formato: CSV
```

```text
Fuentes y navegación
  Fuente       Páginas   Registros   Finalización
  productos          2           4   Sin enlace a la siguiente página
  inventario         2           5   Máximo de páginas alcanzado
  Total              4           9
Unión 1: LEFT JOIN inventario
  Resultado de la unión              5

03 — Vista previa de resultados
  #   categoria   cantidad   stock_total   valor_total
  1   B                  2             5           200
  2   A                  3             5            50
```

```text
Tokens reconocidos
  #    Línea   Columna   Tipo          Lexema
  3        2         0   KW_PAGINATE   PAGINATE
  4        2         9   KW_NEXT       NEXT
  6        2        26   KW_MAX        MAX

Código: S20
Fase: análisis semántico
Línea: 2
Columna: 30
MAX requiere un entero decimal entre 1 y 20 páginas.
2 │ PAGINATE NEXT "li.next a" MAX 0
  │                               ^

COMPILACIÓN COMPLETADA
Versión: FIR v4
Archivo: outputs/compiled/pagination_relational.fir.json
```

El caso avanzado exportó tres registros. `run` produjo los dos grupos relacionales y mostró `FIR v4 validado`. Los seis comandos de ejecución local, compilación y carga terminaron con código 0. También terminaron con 0 `--tokens`, `--verbose`, `--plain` y `--preview 0`. `--verbose` mostró la tabla de símbolos y el JSON FIR v2 de la consulta avanzada. Los ejemplos de diagnóstico S20 y R01 devolvieron 1, y Quotes quedó rechazado por origen antes de la petición.

## Comparación de archivos

Las rutas de la tabla son relativas a `outputs/`. Cada caso se ejecutó con las mismas entradas en cinco modos: salida redirigida, `--plain`, visual predeterminado, `--preview 0` y `--preview 20`. Se compararon la ejecución directa, la ejecución independiente y el FIR generado por `compile` y por `execute --emit-ir`. Las **80 comparaciones de hashes y bytes** coincidieron para diez artefactos distintos.

| Artefacto | SHA-256 antes y después | Verificación posterior |
| --- | --- | --- |
| `catalogo/productos.json` | `190656BC10898839EFA7668DBC5F6AA266A145E3001FBB207EB7BA2281F4CC76` | Idéntico. |
| `compiled/catalogo_local.fir.json` | `EB26250DFC6ED1966B367E6C12F2CE07CEA4F5D483B9D7F9DA47096B6BAEDFEE` | Idéntico. |
| `avanzados/catalogo.json` | `50BF91505AAD817AAD6F9BAF1567B7AE30CEB4D9F8673874CBDCA1F0F1EE39FF` | Idéntico. |
| `compiled/advanced_local.fir.json` | `1ACA9C2A9C6B5F630CEA009B4F910269488F321714CAB84F2BA399E048A21E53` | Idéntico. |
| `resumen/inventario.json` | `2ECF74AD0E08F810DFB5A8921FCA78A39B4D76E11321F35C672093D16A802971` | Idéntico. |
| `compiled/relational_advanced.fir.json` | `6ADBF99804F5CCFCF01E482829425AD3748CF14A90A476C7B3C4454B9EE346F9` | Idéntico. |
| `paginacion/resumen.json` | `80F85DC0A31C6C3C0EA56C317E9A56393A9A1DDACC4EDF4D22787C2BDF66F08B` | Idéntico. |
| `compiled/pagination_relational.fir.json` | `7E64FB16793417FA9B4AA103C5EB59651C491C9644C393162296CEBC6DC462FA` | Idéntico. |
| `paginacion/catalogo.csv` | `9E062DEC245C90A4571F53FB0315D1881B2BDB19DB7907A7BD6434F7B0E09BBD` | Idéntico. |
| `compiled/pagination_local.fir.json` | `09E65F4DD4D7F3E0F10467FCE0D944605F85B34B75189C346E1392C2FA951876` | Idéntico. |

Cada artefacto posterior se comparó con los bytes guardados antes del cambio. El SHA-256 del JSON relacional paginado se calculó de nuevo en ambas ejecuciones.

## Verificación posterior

La suite final aprobó **1540 casos locales** en 15.55 s, incluidos 31 casos de presentación nuevos. Hubo cero fallos y seis integraciones quedaron excluidas de la corrida local. Los nueve casos históricos pasaron. La ejecución independiente de FIR v1–v4 aprobó sus cuatro casos. `pip check`, `compileall` y `git diff --check` terminaron con código 0. ANTLR confirmó los tres artefactos byte por byte.

Después del cierre local, `execute examples/books_demo.wf` en la terminal mostró una página, 20 libros extraídos, siete conservados y exportados, dos peticiones HTTP y 51 447 bytes descargados. La vista previa mostró siete filas y señaló el archivo completo al recortar títulos largos. Se generó `outputs/libros.csv`. La suite externa aprobó **6 de 6** integraciones en 15.99 s, con 1540 casos locales excluidos y sin bloqueos. Books paginado procesó tres páginas y 60 libros. Quotes paginado procesó tres páginas y agrupó 30 citas en 20 autores.

```powershell
& $pyFetch -m pytest -q
& $pyFetch tests/run_tests.py
& $pyFetch scripts/generate_antlr.py --check
& $pyFetch -m pip check
& $pyFetch -m compileall -q src scripts tests
& $pyFetch -m pytest -v tests/test_ir_execution.py -k independent_process
git diff --check

# Integraciones externas explícitas, con las políticas HTTP vigentes
& $pyFetch -m pytest -q -s -rs -m integration --run-live
```

Las pruebas de presentación usan `Console` inyectada para controlar ancho, codificación y modo. Verifican archivos idénticos, compilación única de `execute`, ausencia de efectos ante consultas inválidas y carga de FIR en otro proceso con los imports del compilador y la red bloqueados.

## Límites y decisiones

La presentación visual depende de una terminal interactiva. Una captura redirigida utiliza texto plano por diseño, por lo que no demuestra la apariencia de tablas con color. NO_COLOR no equivale a modificar los resultados ni suprimir diagnósticos.

La cantidad de filas visibles se acota a cien. Las tablas pueden dividir columnas en terminales estrechas o truncar celdas largas en pantalla. Los archivos conservan los valores completos y su precisión. El plan guarda `OFFSET 0` igual que la omisión de la cláusula, por lo que el resumen normal muestra OFFSET si es distinto de cero y el modo detallado muestra también el cero.

Las evidencias no sustituyen validación manual de todos los emuladores de terminal. Los PDF y documentos académicos históricos permanecen sin cambios. Este documento no es el informe universitario final.
