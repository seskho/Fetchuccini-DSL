# Fetchuccini 1.0 · WebFetch

Fetchuccini es el DSL declarativo de WebFetch para extraer y transformar información de HTML estático, filtrar registros y exportarlos como JSON o CSV. **FIR** es su representación intermedia versionada. Un proceso independiente puede cargarla y ejecutarla sin el archivo fuente ni ANTLR.

## Ejecutar una consulta

Con las dependencias instaladas, el flujo habitual es un solo comando:

```powershell
$pyFetch = ".\.venv\Scripts\python.exe"
& $pyFetch -m src.cli execute examples/books_demo.wf
```

`execute` analiza la consulta una sola vez, valida sus entradas, ejecuta el plan y exporta los resultados. **No es necesario ejecutar `validate` previamente.** Una consulta incorrecta se detiene antes de HTTP o exportación.

Para probar el mismo flujo sin internet:

```powershell
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html
```

En una terminal interactiva, la CLI muestra las etapas de compilación, un resumen organizado, una vista previa de hasta diez filas finales y el archivo generado. La tabla de pantalla no modifica el JSON, CSV ni FIR. Al redirigir la salida se conserva automáticamente el texto plano histórico.

## Proyecto y estado

| Dato | Valor |
| --- | --- |
| Institución | Universidad Peruana de Ciencias Aplicadas |
| Carrera | Ciencias de la Computación |
| Curso / sección | Teoría de Compiladores, 1ACC0218 / 13962 |
| Profesor | Marco Antonio Sobrevilla Cabezudo |
| Ciclo | 2026-2 |
| Startup / producto | WebFetch / Fetchuccini |
| Desarrollo actual | Cuatro fases funcionales completadas y mejoras de presentación de la CLI |
| Rama | `hito3`, mejoras de CLI desde `1233f90` |
| Repositorio | [Fetchuccini-DSL](https://github.com/seskho/Fetchuccini-DSL) |

| Integrante | Contribución registrada en el Hito 1 |
| --- | --- |
| Diaz Orihuela, Jose Andres | Análisis semántico y driver |
| Garcia Hernandez, Alejandro Jhoshua | Construcciones del lenguaje y gramática |
| Landauro La Rosa, Ian Joshua | Construcciones del lenguaje y pruebas |
| Meza Dagnino, Francesco Andre | Analizador léxico y analizador sintáctico |

| Etapa | Capacidad |
| --- | --- |
| Hitos 1 y 2 | `FETCH`, `EACH`, `EXTRACT`, `WHERE`, `EXPORT`, validación S01–S08 y ejecución de HTML estático. |
| Fase 1 | FIR v1 ejecutable, validación de IR y CLI con cuatro subcomandos. |
| Fase 2 | `DERIVE`, 14 funciones, predicados avanzados, `SELECT`, `DISTINCT`, ordenamiento y ventanas con `LIMIT` y `OFFSET`. FIR v2 representa estas operaciones. |
| Fase 3 | Fuentes nombradas, INNER y LEFT JOIN, referencias cualificadas, GROUP BY, cinco agregaciones, HAVING y FIR v3. |
| Fase 4 | Paginación por fuente, manifiestos HTML sin red, orígenes explícitos, robots.txt, presupuestos compartidos y FIR v4. |
| Fase 5 | Auditoría, validación y cierre académico. |

La alternativa técnica de generación intermedia requiere consulta con el docente. [Plan del Hito 3](docs/PLAN_HITO3.md) · [Validación de la Fase 4](docs/VALIDACION_HITO3_FASE4.md).

## Instalación

Se requiere Python 3.10 o superior. La verificación utiliza Python 3.12.14. Java solo es necesario para regenerar ANTLR 4.13.2; los tres módulos generados están incluidos.

Desde la raíz del repositorio, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$pyFetch = ".\.venv\Scripts\python.exe"
& $pyFetch --version
& $pyFetch -m pip check
```

Si ya existe un entorno virtual funcional, se reutiliza. Los comandos siguientes utilizan `$pyFetch`; debe asignarse en cada nueva terminal. Esto evita el acceso directo de Microsoft Store que algunos equipos Windows tienen bajo el nombre `python`.

Se mantienen ANTLR4 Runtime 4.13.2, Requests 2.32.5, Beautiful Soup 4.14.3, Soup Sieve 2.8.3, urllib3 2.8.0 y pytest 9.0.2. Rich 15.0.0 se utiliza exclusivamente para presentar la terminal. Los modelos FIR, el compilador y los motores de datos no dependen de Rich para su lógica.

## Presentación de terminal

La CLI moderna detecta si stdout es interactivo. En ese caso utiliza tablas y paneles discretos para mostrar compilación, estadísticas, navegación, JOIN, grupos y resultados. El resumen normal incluye las operaciones que aparecen en el plan. `--verbose` añade información técnica.

| Opción | Disponible en | Comportamiento |
| --- | --- | --- |
| `--preview N` | `execute`, `run` | Muestra de 0 a 100 filas finales. El valor predeterminado es 10 y 0 desactiva la vista previa. |
| `--plain` | Los cuatro subcomandos | Fuerza los mensajes textuales históricos, sin presentación visual ni vista previa automática. |
| `--tokens` | `validate`, `compile`, `execute` | Muestra todos los tokens reales, en orden, con tipo, lexema, línea y columna. |
| `--verbose` | Los cuatro subcomandos | Añade detalles disponibles, como símbolos, FIR en memoria y navegación. `run` no presenta tokens porque no analiza fuente. |

```powershell
# Cambiar cuántas filas se ven, sin cambiar cuántas se exportan
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html --preview 20
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html --preview 0

# Texto histórico para terminales, logs y automatizaciones
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html --plain

# Tokens y detalles técnicos
& $pyFetch -m src.cli validate examples/books_pagination.wf --tokens
& $pyFetch -m src.cli validate examples/advanced_local.wf --verbose
```

`--plain` prevalece sobre `--preview`. Los pipes, archivos redirigidos y entornos sin terminal interactiva reciben texto plano, sin ANSI ni tablas de vista previa. `NO_COLOR` desactiva los colores. La presentación se adapta al ancho y a la codificación de la terminal.

La vista previa usa los registros finales en memoria y el mismo esquema de columnas del exportador. Su índice de fila es exclusivamente visual. Los textos largos pueden truncarse en pantalla y los números pueden mostrarse con hasta cuatro decimales. Los datos completos, sus tipos y su precisión permanecen en el archivo exportado. Los valores ausentes se distinguen de cero y de una cadena vacía.

Los valores externos se presentan como texto literal, sin interpretar etiquetas Rich ni secuencias de control de terminal. Los diagnósticos conservan sus códigos y ubicaciones disponibles. En modo visual, `--tokens` explícito conserva los lexemas y hace visibles sus controles. Los tokens incluidos por `--verbose` redactan las URL sensibles, igual que el FIR mostrado en pantalla y los detalles de navegación. [Cambios y verificación de la CLI](docs/MEJORAS_CLI_HITO3.md).

## Compilar y ejecutar son operaciones distintas

```mermaid
flowchart LR
    A["Fuente .wf"] --> B["Compilador ANTLR + semántica"]
    B --> C["FIR .fir.json"]
    C --> D["Carga y validación de FIR"]
    D --> E["Runtime sin ANTLR"]
    E --> F["Resultados JSON / CSV"]
```

**Compilar** verifica el programa y genera `outputs/compiled/<nombre>.fir.json`. No realiza HTTP ni genera los datos de EXPORT. **Ejecutar un FIR** lee ese archivo, reconstruye sus dataclasses tras validar estructura y semántica y ejecuta el runtime. El FIR contiene URL, campos, filtros y destino; no necesita reanalizar el `.wf` original.

La compilación elige la versión mínima necesaria. FIR v1 mantiene el formato histórico, v2 representa las operaciones avanzadas de la Fase 2 y v3 admite fuentes nombradas, uniones y agrupaciones. Una consulta que usa `PAGINATE` genera FIR v4. Al cargar y serializar un artefacto se conserva su versión. [Especificación FIR](docs/ESPECIFICACION_IR.md).

## CLI canónica

```powershell
& $pyFetch -m src.cli --help
& $pyFetch -m src.cli validate --help
& $pyFetch -m src.cli compile --help
& $pyFetch -m src.cli run --help
& $pyFetch -m src.cli execute --help
```

| Subcomando | Entrada | Efectos |
| --- | --- | --- |
| `validate` | Fuente `.wf` | Analiza y construye el plan; no escribe ni hace HTTP. |
| `compile` | Fuente `.wf` | Analiza y escribe únicamente el FIR. |
| `run` | FIR existente | Carga, valida y ejecuta sin compilar la fuente. |
| `execute` | Fuente `.wf` | Compila y ejecuta; puede conservar un FIR con `--emit-ir`. |

```powershell
# Validación y tokens
& $pyFetch -m src.cli validate examples/books_demo.wf
& $pyFetch -m src.cli validate examples/books_demo.wf --tokens
& $pyFetch -m src.cli validate examples/books_demo.wf --verbose

# Compilación: salida predeterminada y ruta personalizada bajo outputs/
& $pyFetch -m src.cli compile examples/catalogo_local.wf
& $pyFetch -m src.cli compile examples/books_demo.wf -o compiled/consulta.fir.json

# Ejecución independiente con HTML local, sin HTTP
& $pyFetch -m src.cli run outputs/compiled/catalogo_local.fir.json --html tests/fixtures/catalogo.html

# Ejecución directa con el mismo fixture
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html

# Compilar, conservar FIR y ejecutar
& $pyFetch -m src.cli execute examples/catalogo_local.wf --html tests/fixtures/catalogo.html --emit-ir compiled/catalogo_guardado.fir.json

# Web autorizada: compile no accede a la red; run sí la utiliza
& $pyFetch -m src.cli compile examples/books_demo.wf
& $pyFetch -m src.cli run outputs/compiled/books_demo.fir.json

# Diagnóstico semántico S05; código de salida 1
& $pyFetch -m src.cli compile tests/invalid/S05_regex_invalida.wf
```

`compile -o/--output` y `execute --emit-ir` requieren el sufijo `.fir.json`. Sus rutas de escritura son relativas a `outputs/` de la raíz del proyecto. No se debe anteponer `outputs/` al valor de `-o`: `-o compiled/consulta.fir.json` genera `outputs/compiled/consulta.fir.json`.

La ruta de lectura proporcionada a `run` y el archivo de `--html` se eligen explícitamente en la CLI y pueden estar en otra ubicación. El contenido del FIR no puede indicar un archivo HTML local ni habilitar nuevos orígenes HTTP. EXPORT sigue confinado a outputs.

`run --verbose` informa del plan cargado y su ejecución; no tiene `--tokens`, porque el código fuente no es una entrada de esa operación. Los cuatro subcomandos usan código 0 para éxito, 1 para un error de compilación/IR/IO/runtime y 2 para uso incorrecto de argumentos.

El programa informa los conteos reales del runtime. La presentación visual normal muestra las operaciones relevantes del plan. `--verbose` amplía las estadísticas, el plan y los detalles de navegación. En `--plain` y salida no interactiva se conservan las líneas históricas, incluidas sus estadísticas completas.

## Consultas paginadas de la Fase 4

`PAGINATE NEXT "selector CSS" MAX entero` se escribe inmediatamente después de `FETCH`. Cada bloque `SOURCE` puede fijar su propio selector y máximo. Se procesa la página inicial y luego las siguientes hasta alcanzar `MAX` (1–20), no encontrar el selector o detectar un ciclo. El runtime resuelve enlaces relativos con la URL efectiva y mantiene cada recorrido en su origen efectivo. `JOIN`, `WHERE`, agregaciones, orden y ventanas se aplican al conjunto acumulado.

```powershell
$catalogo = 'tests/fixtures/pagination/manifest.json'
$relacional = 'tests/fixtures/pagination_relational/manifest.json'
& $pyFetch -m src.cli execute examples/pagination_local.wf --pages-manifest $catalogo
& $pyFetch -m src.cli execute examples/pagination_statistics_local.wf --pages-manifest $catalogo
& $pyFetch -m src.cli execute examples/pagination_relational.wf --pages-manifest $relacional
& $pyFetch -m src.cli compile examples/pagination_relational.wf
& $pyFetch -m src.cli run outputs/compiled/pagination_relational.fir.json --pages-manifest $relacional --verbose
& $pyFetch -m src.cli execute examples/books_pagination.wf
& $pyFetch -m src.cli execute examples/quotes_pagination.wf --allow-origin https://quotes.toscrape.com
```

`--pages-manifest` usa un JSON v1 con `pages`, un mapa de URL a HTML UTF-8 en rutas relativas a su directorio. La modalidad local tiene cero DNS, peticiones HTTP y consultas a robots.txt. `--html` y `--source-html` siguen disponibles para planes sin paginación. `--allow-origin` se puede repetir con `run` y `execute` web. Las opciones locales y la autorización de orígenes son incompatibles. [Paginación y manifiestos](docs/PAGINACION_HITO3_FASE4.md) · [Seguridad HTTP](docs/SEGURIDAD_HTTP_HITO3_FASE4.md).

## Consultas relacionales de la Fase 3

```powershell
$local = @("--source-html", "productos=tests/fixtures/productos_join.html",
           "--source-html", "inventario=tests/fixtures/inventario_join.html")
& $pyFetch -m src.cli execute examples/relational_advanced.wf @local
& $pyFetch -m src.cli compile examples/relational_advanced.wf
& $pyFetch -m src.cli run outputs/compiled/relational_advanced.fir.json @local
& $pyFetch -m src.cli execute examples/group_local.wf --html tests/fixtures/catalogo_avanzado.html
& $pyFetch -m src.cli execute examples/books_statistics.wf
```

Una consulta tradicional inicia con FETCH. Una consulta relacional declara bloques SOURCE y elige la fuente inicial con FROM. JOIN e INNER JOIN incorporan las coincidencias y LEFT JOIN conserva las filas izquierdas sin coincidencia. Una referencia como `productos.codigo` identifica su fuente y su campo. Una referencia simple solo puede designar un campo disponible de manera inequívoca.

Después de DERIVE y WHERE, GROUP BY define las claves y AGGREGATE calcula COUNT, SUM, AVG, MIN y MAX. Sin GROUP BY, AGGREGATE produce un grupo global, incluso con entrada vacía. Tras agrupar, HAVING y SELECT consultan las claves y las agregaciones. Cada JOIN admite hasta 100 000 filas intermedias y cada consulta admite hasta 16 fuentes.

La opción repetible `--source-html NOMBRE=ARCHIVO` exige una asociación por fuente. La CLI rechaza mapas incompletos, asociaciones duplicadas y colisiones de salida con los documentos HTML. El cliente HTTP conserva su política de orígenes autorizados. [Fuentes y JOIN](docs/FUENTES_Y_JOIN_HITO3_FASE3.md) · [Agregaciones](docs/AGREGACIONES_HITO3_FASE3.md).

## Consultas de la Fase 2

```powershell
$htmlAvanzado = "tests/fixtures/catalogo_avanzado.html"
& $pyFetch -m src.cli validate examples/advanced_local.wf --tokens
& $pyFetch -m src.cli compile examples/advanced_local.wf
& $pyFetch -m src.cli run outputs/compiled/advanced_local.fir.json --html $htmlAvanzado
& $pyFetch -m src.cli execute examples/advanced_local.wf --html $htmlAvanzado
& $pyFetch -m src.cli execute examples/filters_advanced.wf --html $htmlAvanzado
& $pyFetch -m src.cli execute examples/distinct_local.wf --html $htmlAvanzado
& $pyFetch -m src.cli execute examples/empty_local.wf --html $htmlAvanzado
```

El orden de cláusulas de estos ejemplos de la Fase 2 es `FETCH EACH? EXTRACT DERIVE? WHERE? SELECT? ORDER BY? LIMIT? EXPORT`. OFFSET aparece dentro de LIMIT. DERIVE evalúa sus declaraciones de izquierda a derecha y WHERE puede usar los campos calculados. SELECT fija las columnas y permite renombrarlas con AS. ORDER BY utiliza los nombres de salida, con `ASC` por defecto. DISTINCT conserva la primera fila de cada combinación proyectada. Los nulos quedan al final con ASC y DESC.

El ejemplo integral combina los cálculos, un filtro sobre la oferta, la proyección y la deduplicación antes de ordenar por costo y luego por nombre. OFFSET omite la primera fila ordenada y LIMIT conserva tres. La variante vacía exporta únicamente los encabezados. [Gramática](docs/GRAMATICA_HITO3_FASE2.md) · [Funciones](docs/FUNCIONES_HITO3_FASE2.md) · [Semántica](docs/SEMANTICA_HITO3_FASE2.md).

## Lenguaje conservado

```text
FETCH "https://books.toscrape.com/"
EACH "article.product_pod"
EXTRACT {
    titulo: attr("title") FROM "h3 a" AS STRING,
    precio: regex("[0-9.]+") FROM "p.price_color" AS NUMBER,
    disponibilidad: text FROM ".availability" AS STRING
}
WHERE precio < 25.00
EXPORT AS CSV TO "libros.csv";
```

En la modalidad tradicional FETCH, EXTRACT y EXPORT son obligatorios. PAGINATE, EACH y WHERE son opcionales. Sin EACH, el documento completo es un contexto. Con EACH, cada coincidencia CSS es un registro y los selectores de los campos se evalúan dentro de él.

`text` normaliza espacios del primer elemento coincidente. `attr("nombre")` obtiene su atributo. `regex("patrón")` devuelve la primera coincidencia completa sobre su texto original, conservando espacios y saltos. Selector sin coincidencias, atributo ausente o regex sin coincidencias producen `None`; EACH sin coincidencias produce cero registros.

`AS NUMBER` convierte a float finito; `AS STRING` mantiene texto. Sin anotación, AUTO conserva el texto hasta que una comparación requiere conversión numérica. Un campo STRING no participa en ordenamientos numéricos. Las comparaciones `==`, `!=`, `<`, `<=`, `>` y `>=` se validan por compatibilidad de tipos. Toda comparación con None es falsa, incluso `!=`; JSON lo representa como null y CSV como celda vacía.

Los paréntesis agrupan condiciones. Los predicados tienen prioridad sobre NOT, luego siguen AND y OR. AND y OR conservan el cortocircuito. `IN` compara contra literales homogéneos y `CONTAINS` busca texto respetando mayúsculas. `IS NULL` e `IS NOT NULL` comprueban ausencia. Las comparaciones ordinarias con `None` resultan falsas, por lo que NOT puede convertir ese falso en verdadero. NUMBER acepta enteros y decimales negativos. Los comentarios comienzan con `--`.

Las palabras clave se escriben en mayúsculas y los extractores en minúsculas. Las cadenas usan comillas dobles y mantienen los escapes del lexer; un patrón que necesite `\d` se escribe `regex("\\d+")`. Se conservan Unicode, posiciones y agrupación al serializar FIR.

Las nuevas palabras reservadas pueden exigir renombrar alias en mayúsculas al recompilar una fuente antigua. Un FIR v1 existente conserva su vocabulario histórico, incluso si tenía un alias como `SELECT`.

## Diagnósticos y validación de FIR

Los diagnósticos S01–S19 cubren las reglas de las fases anteriores. S20 identifica un selector NEXT CSS vacío o inválido o un MAX fuera del rango entero de 1 a 20. Los diagnósticos incluyen fase, código y posición. [Semántica S01–S20](docs/SEMANTICA_HITO3_FASE4.md).

| Código FIR | Significado |
| --- | --- |
| IR01 | Archivo inexistente/ilegible o JSON malformado. |
| IR02 | Versión no admitida. |
| IR03 | Estructura, nodo, propiedad o tipo JSON inválido. |
| IR04 | Plan que viola las reglas semánticas del lenguaje. |
| IR05 | Límite de tamaño, profundidad o nodos excedido. |

La fase `ir` se distingue de `io`, `lexical`, `syntax`, `semantic` y `runtime`. Los errores FIR indican su ruta estructural cuando está disponible; no inventan posiciones del archivo fuente.

El cargador rechaza claves duplicadas, nodos no admitidos, propiedades desconocidas, números no finitos y booleanos usados como números. Los límites iniciales son 5 MiB, profundidad 128 y 100 000 nodos. Una IR manipulada debe rechazarse antes de HTTP, lectura de HTML o escritura de resultados. La reconstrucción utiliza exclusivamente los nodos conocidos; no usa evaluación dinámica, pickle ni imports controlados por el documento.

## Compatibilidad con el driver anterior

```powershell
& $pyFetch src/driver.py tests/valid/01_consulta_basica.wf
& $pyFetch src/driver.py tests/valid/03_filtro_complejo.wf --verbose
& $pyFetch src/driver.py examples/books_demo.wf --tokens
& $pyFetch src/driver.py examples/books_demo.wf --validate-only
& $pyFetch src/driver.py examples/books_demo.wf --emit-ir planes/books.json
& $pyFetch src/driver.py examples/catalogo_local.wf --execute --html tests/fixtures/catalogo.html
```

El driver conserva `run_compiler(...) -> (éxito, fase_fallida)` y permite `--emit-ir` con nombres `.json` históricos. El nuevo `run` puede cargar esos documentos compatibles por su contenido. El driver y la nueva CLI comparten la lógica de compilación y ejecución.

Una operación que conserva FIR y datos comprueba que sus destinos sean distintos. `run` también impide que EXPORT reemplace el FIR de entrada. Las rutas se comparan resueltas y, para archivos existentes, se consideran sus identidades; usar variantes de ruta no evita esta comprobación.

## Red, archivos y limitaciones

El cliente de Requests/urllib3 admite por defecto `http://books.toscrape.com:80` y `https://books.toscrape.com:443`. `--allow-origin` agrega un origen HTTP/HTTPS exacto a esa ejecución. Un origen autorizado sigue sujeto a la validación de DNS y a las reglas de robots.txt.

El runtime comprueba IP pública, peer, TLS y destinos de redirección. Consulta robots.txt por origen, sin proxies del entorno, y aplica al menos un segundo entre intentos al mismo origen. El plazo individual de 30 s y el global de 120 s son cooperativos. Un bloqueo en DNS del sistema puede prolongar el tiempo observado. Las regex carecen de plazo individual. Las comprobaciones de archivos tienen límites frente a cambios simultáneos de otro proceso.

FIR y resultados se escriben bajo outputs con validación de extensión y bloqueo de rutas absolutas, traversal, nombres reservados, enlaces y junctions que escapen del directorio. Las escrituras son atómicas para evitar reemplazar un archivo válido con una exportación parcial. Los límites de FIR reducen consumos indebidos, sin ofrecer una garantía universal frente a cualquier entrada hostil.

## Pruebas y regeneración

```powershell
& $pyFetch -m pytest -q
& $pyFetch tests/run_tests.py
& $pyFetch scripts/generate_antlr.py --check
& $pyFetch -m compileall -q src scripts tests
& $pyFetch -m pip check

# Integración externa optativa
& $pyFetch -m pytest -q -s -m integration --run-live
```

La suite normal bloquea DNS y sockets reales. Incluye round-trip FIR v1–v4, entradas manipuladas, navegación local y simulada, equivalencia de archivos y ejecución en otro proceso sin fuente ni ANTLR. Las seis integraciones web se habilitan explícitamente y dependen de la política y disponibilidad de los sitios.

El script ANTLR usa la herramienta oficial 4.13.2, valida su hash y regenera lexer, parser y Visitor. `--check` compara los tres módulos con las gramáticas. Puede recibir `--jar RUTA` para usar el JAR local; nunca se editan los generados manualmente.

## Documentación

- [Mejoras de la CLI](docs/MEJORAS_CLI_HITO3.md): presentación, compatibilidad y comprobación de archivos idénticos.
- [Plan Hito 3](docs/PLAN_HITO3.md): cinco fases y alcance actual.
- [Arquitectura Hito 3](docs/ARQUITECTURA_HITO3.md): compilación separada, ejecución directa y dependencias.
- [Especificación FIR](docs/ESPECIFICACION_IR.md): esquema, validaciones, errores y compatibilidad.
- [Gramática Fase 4](docs/GRAMATICA_HITO3_FASE4.md), [semántica](docs/SEMANTICA_HITO3_FASE4.md), [paginación](docs/PAGINACION_HITO3_FASE4.md) y [seguridad HTTP](docs/SEGURIDAD_HTTP_HITO3_FASE4.md).
- [Validación Fase 4](docs/VALIDACION_HITO3_FASE4.md) y [guía de capturas](docs/ENTREGA_HITO3_FASE4.md).
- [Validación Fase 2](docs/VALIDACION_HITO3_FASE2.md) y [entrega Fase 2](docs/ENTREGA_HITO3_FASE2.md).
- [Gramática Fase 3](docs/GRAMATICA_HITO3_FASE3.md), [validación Fase 3](docs/VALIDACION_HITO3_FASE3.md) y [entrega Fase 3](docs/ENTREGA_HITO3_FASE3.md).
- [Validación Fase 1](docs/VALIDACION_HITO3_FASE1.md): entorno, resultados y evidencia real.
- [Entrega Fase 1](docs/ENTREGA_HITO3_FASE1.md): inventario, decisiones, comandos y guía de capturas.
- Documentos históricos: [arquitectura Hito 2](docs/ARQUITECTURA_HITO2.md), [gramática](docs/GRAMATICA_HITO2.md), [semántica](docs/SEMANTICA_HITO2.md), [plan de validación](docs/PLAN_VALIDACION_HITO2.md), [estado](docs/ESTADO_HITO2.md) y [entrega](docs/ENTREGA_HITO2.md).

La Fase 4 cubre las capacidades funcionales de Fetchuccini 1.0. La auditoría, instalación desde clon limpio y preparación de entrega corresponden a la Fase 5.
