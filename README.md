# Fetchuccini · Hito 3, Fase 1

Fetchuccini es el DSL declarativo de WebFetch para extraer información de HTML estático, filtrar registros y exportarlos como JSON o CSV. Esta fase convierte el plan intermedio existente en **FIR (Fetchuccini Intermediate Representation)**: un archivo JSON versionado que puede cargarse, validarse y ejecutarse en otro proceso, sin conservar el código fuente ni importar ANTLR.

## Proyecto y estado

| Dato | Valor |
| --- | --- |
| Institución | Universidad Peruana de Ciencias Aplicadas |
| Carrera | Ciencias de la Computación |
| Curso / sección | Teoría de Compiladores, 1ACC0218 / 13962 |
| Profesor | Marco Antonio Sobrevilla Cabezudo |
| Ciclo | 2026-2 |
| Startup / producto | WebFetch / Fetchuccini |
| Desarrollo actual | Hito 3, Fase 1 de cinco |
| Rama | `hito3`, desde el Hito 2 integrado en main |
| Repositorio | [Fetchuccini-DSL](https://github.com/seskho/Fetchuccini-DSL) |

| Integrante | Contribución registrada en el Hito 1 |
| --- | --- |
| Diaz Orihuela, Jose Andres | Análisis semántico y driver |
| Garcia Hernandez, Alejandro Jhoshua | Construcciones del lenguaje y gramática |
| Landauro La Rosa, Ian Joshua | Construcciones del lenguaje y pruebas |
| Meza Dagnino, Francesco Andre | Analizador léxico y analizador sintáctico |

Se conservan las cinco construcciones, los ocho diagnósticos semánticos, los tipos y las protecciones HTTP y de archivos. Esta fase añade la carga y validación de FIR, una CLI con cuatro subcomandos y pruebas de ejecución independiente. No incorpora nuevas construcciones al lenguaje.

El estado verificado y sus resultados están en [VALIDACION_HITO3_FASE1.md](docs/VALIDACION_HITO3_FASE1.md). El [plan del Hito 3](docs/PLAN_HITO3.md) separa lo implementado de las fases posteriores. La elección técnica de IR propia con runtime Python **no implica aprobación formal del docente** de una alternativa a LLVM. No se generan en esta fase el informe final universitario, la presentación ni el video.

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

Se mantienen ANTLR4 Runtime 4.13.2, Requests 2.32.5, Beautiful Soup 4.14.3, Soup Sieve 2.8.3, urllib3 2.8.0 y pytest 9.0.2. FIR usa JSON, dataclasses, argparse y manejo de archivos de la biblioteca estándar; no necesita dependencias adicionales.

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

FIR versión 1 mantiene el formato exportado en el Hito 2. Es código intermedio de un DSL, no código máquina, LLVM IR ni un ejecutable nativo. Su estructura completa y sus límites están en [ESPECIFICACION_IR.md](docs/ESPECIFICACION_IR.md).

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

El programa informa registros encontrados, conservados, descartados y exportados, y la ruta final. Los archivos del fixture tienen resultados conocidos; las cantidades de una página web se informan según la respuesta observada, sin asumir las del Hito 2.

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

FETCH, EXTRACT y EXPORT son obligatorios; EACH y WHERE son opcionales. Solo se admite una fuente. Sin EACH, el documento completo es un contexto; con EACH, cada coincidencia CSS es un registro y los selectores de los campos se evalúan dentro de él.

`text` normaliza espacios del primer elemento coincidente. `attr("nombre")` obtiene su atributo. `regex("patrón")` devuelve la primera coincidencia completa sobre su texto original, conservando espacios y saltos. Selector sin coincidencias, atributo ausente o regex sin coincidencias producen `None`; EACH sin coincidencias produce cero registros.

`AS NUMBER` convierte a float finito; `AS STRING` mantiene texto. Sin anotación, AUTO conserva el texto hasta que una comparación requiere conversión numérica. Un campo STRING no participa en ordenamientos numéricos. Las comparaciones `==`, `!=`, `<`, `<=`, `>` y `>=` se validan por compatibilidad de tipos. Toda comparación con None es falsa, incluso `!=`; JSON lo representa como null y CSV como celda vacía.

AND tiene mayor precedencia que OR, ambos tienen cortocircuito y se admiten paréntesis anidados. NUMBER acepta enteros/decimales negativos con el signo unido al número; `--` sigue iniciando un comentario. No existe un literal NULL ni aritmética general.

Las palabras clave se escriben en mayúsculas y los extractores en minúsculas. Las cadenas usan comillas dobles y mantienen los escapes del lexer; un patrón que necesite `\d` se escribe `regex("\\d+")`. Se conservan Unicode, posiciones y agrupación al serializar FIR.

## Diagnósticos y validación de FIR

Los diagnósticos de fuente S01-S08 se conservan: alias duplicado, campo no declarado, URL inválida, selector CSS inválido, regex inválida, atributo vacío, salida inválida y comparación incompatible. Tienen fase `semantic`, código y posición ANTLR.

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

Se mantiene el cliente de Requests/urllib3 con los orígenes predeterminados `http://books.toscrape.com:80` y `https://books.toscrape.com:443`. Una URL puede ser válida en el lenguaje y estar prohibida en la red. Esta fase no añade ampliación de orígenes desde la CLI.

Se conservan conexión a IP pública aprobada, comprobación del peer, redirecciones validadas, TLS, proxies del entorno desactivados y límites de descarga. El plazo HTTP de 30 s es cooperativo; no interrumpe DNS de sistema, y cada conexión/lectura mantiene sus timeouts. Las regex no tienen timeout individual y el sistema de archivos no se considera protegido frente a modificaciones hostiles simultáneas de otro proceso.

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

La suite normal bloquea DNS y sockets reales; conserva la regresión histórica y añade round-trip de IR, entradas manipuladas, CLI, equivalencia de archivos y ejecución en un proceso sin fuente/ANTLR. La integración web está excluida salvo solicitud explícita.

El script ANTLR usa la herramienta oficial 4.13.2, valida su hash y regenera lexer, parser y Visitor. `--check` compara los tres módulos con las gramáticas. Puede recibir `--jar RUTA` para usar el JAR local; nunca se editan los generados manualmente.

## Documentación

- [Plan Hito 3](docs/PLAN_HITO3.md): cinco fases y alcance actual.
- [Arquitectura Hito 3](docs/ARQUITECTURA_HITO3.md): compilación separada, ejecución directa y dependencias.
- [Especificación FIR](docs/ESPECIFICACION_IR.md): esquema, validaciones, errores y compatibilidad.
- [Validación Fase 1](docs/VALIDACION_HITO3_FASE1.md): entorno, resultados y evidencia real.
- [Entrega Fase 1](docs/ENTREGA_HITO3_FASE1.md): inventario, decisiones, comandos y guía de capturas.
- Documentos históricos: [arquitectura Hito 2](docs/ARQUITECTURA_HITO2.md), [gramática](docs/GRAMATICA_HITO2.md), [semántica](docs/SEMANTICA_HITO2.md), [plan de validación](docs/PLAN_VALIDACION_HITO2.md), [estado](docs/ESTADO_HITO2.md) y [entrega](docs/ENTREGA_HITO2.md).

Las transformaciones, funciones incorporadas, proyección, DISTINCT, nuevos filtros, ordenamiento, límites, agrupaciones, agregaciones, múltiples fuentes, JOIN y paginación corresponden a fases posteriores. No hay ejemplos que presupongan su ejecución. Los documentos y PDF anteriores permanecen como historial del proyecto.
