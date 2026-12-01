# Arquitectura del Hito 3, Fase 2

## Dos etapas independientes

La Fase 1 hizo persistente `ExecutionPlan` mediante FIR v1. La Fase 2 amplía el modelo con transformaciones, filtros y operaciones sobre columnas. La compilación consume fuente `.wf` y la ejecución independiente reconstruye el plan desde FIR v1 o v2.

```mermaid
flowchart LR
    subgraph COMPILE["Proceso de compilación"]
        A["Fuente .wf"] --> B["Lexer y parser ANTLR"]
        B --> C["Semántica y tabla de símbolos"]
        C --> D["ExecutionPlan"]
        D --> E["Validación y serialización"]
        E --> F["Archivo FIR v1 o v2"]
    end
    subgraph RUN["Proceso de ejecución"]
        F --> G["Lectura JSON limitada"]
        G --> H["Esquema y reconstrucción"]
        H --> I["Validación semántica de IR"]
        I --> J["Runtime sin ANTLR"]
        J --> K["Resultados JSON / CSV"]
    end
```

El FIR contiene la consulta compilada como nodos, no una copia del programa pendiente de volver a analizar. La ejecución no necesita conservar el `.wf`, volver a reconocer tokens ni visitar un parse tree.

## Ejecución directa y compatibilidad

```mermaid
flowchart TD
    A["CLI execute o driver --execute"] --> B["compile_query: front-end diferido"]
    B --> C["ExecutionPlan"]
    C --> D{"¿Conservar FIR?"}
    D -->|Sí| E["Comprobar destinos y export_plan"]
    D -->|No| F["execute_query"]
    E --> F
    F --> G["Plan ya validado por el front-end o cargador"]
    G --> H["Pipeline de procesamiento y exportación"]
```

La ruta directa y `run` comparten la ejecución. La CLI y el driver histórico también comparten `src/workflow.py`, evitando dos implementaciones divergentes del pipeline. El driver mantiene sus opciones y la tupla `(éxito, fase_fallida)`.

## Módulos y responsabilidades

| Módulo | Responsabilidad |
| --- | --- |
| `src/compiler.py` | `compile_source` y `compile_file`: lexer, parser, semántica y construcción del plan. |
| `src/generated/` y `grammar/` | Reconocimiento del lenguaje de la Fase 2 con ANTLR 4.13.2. |
| `src/semantic/semantic_checker.py` | Visitor, ámbitos, inferencia y doce diagnósticos semánticos con posición. |
| `src/domain_validation.py` | Reglas estáticas de URL, alias, selectores, regex, extractores, tipos, números, operadores y compatibilidad, sin ANTLR. |
| `src/builtins.py` | Firmas de las 14 funciones y conversiones comunes. |
| `src/processing_validation.py` | Referencias, tipos, predicados, proyección, orden y ventanas. Lo utilizan fuente y FIR. |
| `src/ir/models.py` | Dataclasses de plan, campos, valores, predicados y salida. |
| `src/ir/plan_builder.py` | Traduce el árbol sintáctico y registra las posiciones para el análisis estático. |
| `src/ir/serialization.py` | Documento FIR, escritura, lectura y reconstrucción explícita de nodos. |
| `src/ir/validator.py` | Esquemas v1 y v2, presupuestos de recursos y validación del plan reconstruido. |
| `src/ir/errors.py` | `IRValidationError`, fase ir, código y ruta estructural. |
| `src/workflow.py` | Compilación diferida, presentación de diagnósticos, ejecución compartida y colisiones entre destinos. |
| `src/cli.py` | Subcomandos validate, compile, run y execute con argparse. |
| `src/driver.py` | Interfaz histórica conservada, delegando operaciones compartidas. |
| `src/output_paths.py` | Confinamiento de escritura bajo outputs y resolución de rutas existentes. |
| `src/runtime/` | HTTP, selección HTML, extracción, transformación, filtrado, proyección, orden, ventana y exportación. |

## Dependencias y carga diferida

```mermaid
flowchart TD
    A["CLI y driver"] --> B["workflow"]
    B -->|"Solo operaciones con fuente"| C["compiler y generated"]
    C --> D["semantic_checker"]
    D --> E["domain_validation"]
    A --> F["ir.serialization"]
    F --> G["ir.validator"]
    G --> E
    D --> P["processing_validation y builtins"]
    G --> P
    G --> H["ir.models"]
    B --> I["runtime"]
    I --> H
    I --> Q["builtins"]
    F --> J["output_paths / exportador"]
    I --> J
```

La importación del compilador ocurre dentro de la operación que compila fuente. `run` no importa `src.compiler`, `src.generated`, el Visitor ni `antlr4`. Los modelos y los validadores no importan el parser. El cliente HTTP tampoco depende del parse tree.

Extraer reglas desde el Visitor a `domain_validation.py` permite que una IR modificada se compruebe con las mismas reglas que el código fuente. El nombre público de validación de URL sigue disponible desde `semantic_checker` para compatibilidad; ese alias no obliga al cargador de FIR a importar el Visitor.

## Fronteras de validación

La carga aplica tres niveles:

1. **Documento:** lectura UTF-8 y JSON, tamaño máximo y rechazo de claves duplicadas o constantes no válidas.
2. **Estructura:** envoltorio, versión, campos exactos, nodos por posición, tipos y presupuestos de profundidad/nodos.
3. **Dominio:** URL, alias, CSS, regex, argumentos, tipos, referencias, operadores y salida conforme al lenguaje.

En `run`, solo tras esas comprobaciones el plan puede provocar lectura de HTML, HTTP, extracción o escritura. En ejecución directa, el front-end valida la fuente antes de entregar el plan. `execute_query` y `execute_plan` reciben dataclasses ya validadas por su llamador; no se añade una segunda carga ni se modifica el runtime para repetir todo el esquema FIR. Un consumidor de la API que construya manualmente un plan debe llamar a `validate_plan` antes de pasarlo a la ejecución, especialmente antes de leer HTML local por su cuenta.

`plan_from_dict` convierte listas JSON en tuplas y reconstruye únicamente clases admitidas. No hay imports, instancias de clases arbitrarias, pickle o evaluación de código controlados por el documento.

## Escritura y conflictos

La salida FIR se serializa antes de sustituir un archivo existente y se escribe atómicamente bajo outputs, con las reglas de nombres del proyecto. Un error de compilación o serialización no sustituye el FIR válido anterior.

`compile` solo escribe FIR; `run` escribe la salida de EXPORT; `execute --emit-ir` puede escribir ambos. Se impide que FIR y EXPORT sean el mismo archivo o rutas estructuralmente incompatibles. Para archivos existentes también se comprueba identidad, evitando eludir la regla mediante un enlace duro. Al ejecutar FIR se protege específicamente su archivo de entrada.

La CLI permite elegir explícitamente la ruta de lectura del FIR y del HTML local. El contenido del plan no introduce rutas de lectura arbitrarias. Las rutas de escritura permanecen relativas a la raíz autorizada y se resuelven para detectar enlaces/junctions exteriores.

## Errores y observabilidad

Las fases de error son `io`, `lexical`, `syntax`, `semantic`, `ir` y `runtime`. Los errores de FIR son IR01-IR05 y señalan rutas como `plan.fields[0].selector` cuando se dispone de ellas. Las posiciones fuente almacenadas por el compilador se conservan; cero representa los valores predeterminados del modelo, no una línea de código inventada.

Los subcomandos terminan con 0 para éxito, 1 para un fallo de operación y 2 para argumentos incorrectos. Los errores esperados no producen traceback innecesario. `--verbose` en ejecución muestra el plan cargado; no solicita tokens inexistentes. El compilador controla los límites efectivos de recursión de parser/visitas con P02 de fase syntax; esto es distinto del presupuesto explícito de nodos FIR, que usa IR05.

## Orden del runtime

```mermaid
flowchart TD
    A["HTML local o HTTP autorizado"] --> B["EACH y extracción"]
    B --> C["Conversión de EXTRACT"]
    C --> D["DERIVE de izquierda a derecha"]
    D --> E["WHERE con cortocircuito"]
    E --> F["SELECT y alias finales"]
    F --> G["DISTINCT conserva la primera aparición"]
    G --> H["ORDER BY estable con nulos al final"]
    H --> I["OFFSET"]
    I --> J["LIMIT"]
    J --> K["EXPORT atómico con esquema final"]
```

`execution_engine.py` coordina estas etapas. `expression_engine.py` y `functions.py` evalúan los cálculos. `filter_engine.py` interpreta los predicados. `projection_engine.py` construye el esquema de salida y elimina duplicados con claves tipadas. `sort_engine.py` ordena y aplica la ventana. El exportador usa las columnas finales y puede escribir encabezados CSV aunque la ventana esté vacía.

El resultado conserva los conteos históricos y publica los de proyección, deduplicación, OFFSET y LIMIT. Como SELECT proyecta columnas, no altera el número de registros. La cantidad exportada es el total después de DISTINCT menos los registros omitidos y recortados por la ventana.

## Extensibilidad y límites

FIR v2 agrega nodos y propiedades con un esquema propio. FIR v1 conserva su estructura y vocabulario. Los ámbitos de procesamiento y de salida y las firmas escalares permiten incorporar más adelante fuentes nombradas y agregaciones con contratos propios.

FIR es una representación de un DSL ejecutada por Python. La opción académica de generación intermedia requiere consulta con el docente. El cliente HTTP conserva los destinos autorizados.

Se conservan las limitaciones de regex sin timeout individual, plazo HTTP cooperativo, resolución DNS del sistema y concurrencia hostil sobre archivos. Las pruebas ejecutan las dos versiones en procesos sin importar el compilador y comparan archivos y conteos. [Validación de la Fase 2](VALIDACION_HITO3_FASE2.md).
