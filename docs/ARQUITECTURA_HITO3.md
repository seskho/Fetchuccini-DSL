# Arquitectura del Hito 3, Fase 4

## Dos etapas independientes

La Fase 1 hizo persistente `ExecutionPlan` mediante FIR v1. La Fase 2 añadió transformaciones y la Fase 3 incorporó fuentes, uniones y agrupaciones en el commit `be92a8a` de `hito3`. La Fase 4 añade paginación por fuente y FIR v4. El compilador consume fuente `.wf` y la ejecución independiente reconstruye el plan desde FIR v1–v4.

```mermaid
flowchart LR
    subgraph COMPILE["Proceso de compilación"]
        A["Fuente .wf"] --> B["Lexer ANTLR"]
        B --> B2["Parser ANTLR"]
        B2 --> C["Semántica y tabla de símbolos"]
        C --> D["ExecutionPlan"]
        D --> E["Validación y serialización"]
        E --> F["Archivo FIR v1–v4"]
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
| `src/generated/` y `grammar/` | Reconocimiento del lenguaje de la Fase 4 con ANTLR 4.13.2. |
| `src/semantic/semantic_checker.py` | Visitor, ámbitos, inferencia y 20 diagnósticos semánticos con posición. |
| `src/pagination_validation.py` | Validación estática de `NEXT` y `MAX` compartida entre compilación, FIR y runtime. |
| `src/domain_validation.py` | Reglas estáticas de URL, alias, selectores, regex, extractores, tipos, números, operadores y compatibilidad, sin ANTLR. |
| `src/builtins.py` | Firmas de las 14 funciones y conversiones comunes. |
| `src/processing_validation.py` | Referencias, tipos, predicados, proyección, orden y ventanas. Lo utilizan fuente y FIR. |
| `src/relational_validation.py`, `scope_resolution.py` | Validez de uniones, fuentes y firmas de agregación. Definición de ámbitos y nombres canónicos. |
| `src/ir/models.py` | Dataclasses de plan, campos, valores, predicados y salida. |
| `src/ir/plan_builder.py` | Traduce el árbol sintáctico y registra las posiciones para el análisis estático. |
| `src/ir/serialization.py` | Documento FIR, escritura, lectura y reconstrucción explícita de nodos. |
| `src/ir/validator.py` | Esquemas v1–v4, presupuestos de recursos y validación del plan reconstruido. |
| `src/ir/errors.py` | `IRValidationError`, fase ir, código y ruta estructural. |
| `src/workflow.py` | Compilación diferida, presentación de diagnósticos, ejecución compartida y colisiones entre destinos. |
| `src/cli.py` | Subcomandos validate, compile, run y execute con argparse. |
| `src/driver.py` | Interfaz histórica conservada, delegando operaciones compartidas. |
| `src/output_paths.py` | Confinamiento de escritura bajo outputs y resolución de rutas existentes. |
| `src/runtime/http_client.py`, `robots_policy.py` | HTTP con orígenes autorizados, DNS e IP pública, TLS, redirecciones y directivas robots por origen. |
| `src/runtime/navigation_budget.py` | Límites acumulados y pausas entre intentos HTTP. |
| `src/runtime/pages_manifest.py` | Prevalidación de mapas URL–HTML y acceso local confinado. |
| `src/runtime/pagination.py` | Recorre páginas con URL efectiva, `NEXT`, `MAX` y detección de ciclos. |
| `src/runtime/source_engine.py`, `execution_engine.py` | Acumulación por fuente, estadísticas, procesamiento relacional y exportación. |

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

`compile` escribe FIR y `run` escribe datos de EXPORT. `execute --emit-ir` puede escribir ambos. Los destinos se comparan por rutas resueltas, dependencia de rutas e identidad de archivos existentes, incluidos enlaces duros. Se protege la fuente `.wf` o FIR de entrada y cada archivo local que pueda leerse.

La CLI admite `--html`, un mapa completo de `--source-html` o `--pages-manifest`. Comprueba todas las asociaciones del manifiesto antes de emitir un FIR. Si la navegación falla después, el FIR emitido sigue siendo un artefacto válido de compilación y se conserva la exportación de datos anterior. Las autorizaciones y las rutas HTML se proporcionan al runtime por separado.

## Errores y observabilidad

Las fases de error son `io`, `lexical`, `syntax`, `semantic`, `ir` y `runtime`. Los errores de FIR son IR01-IR05 y señalan rutas como `plan.fields[0].selector` cuando se dispone de ellas. Las posiciones fuente almacenadas por el compilador se conservan; cero representa los valores predeterminados del modelo, no una línea de código inventada.

Los subcomandos terminan con 0 para éxito, 1 para un fallo de operación y 2 para argumentos incorrectos. `--verbose` muestra los detalles de navegación y el presupuesto. R09 identifica una configuración o enlace paginado inválido, R10 un presupuesto agotado y R11 un manifiesto inválido o una página local ausente. R01 identifica fallos de transporte y restricciones HTTP. Los errores de navegación incluyen fuente, página y URL cuando están disponibles. Se omiten credenciales, parámetros y fragmentos de la URL de diagnóstico.

## Orden del runtime

```mermaid
flowchart TD
    A["Runtime con ExecutionPlan validado"] --> M{"Modalidad de entrada"}
    M -->|Web| W["HTTP autorizado, robots y pausas"]
    M -->|HTML individual| H["Documento tradicional"]
    M -->|HTML por SOURCE| S["Documento por fuente nombrada"]
    M -->|Manifiesto| L["Mapa local URL a HTML"]
    W --> N["PAGINATE por fuente cuando corresponda"]
    L --> N
    H --> B["EACH, EXTRACT y conversión por documento"]
    S --> B
    N --> B
    B --> F["Extracción acumulada por fuente"]
    F --> C["FROM y JOIN en orden"]
    C --> D["DERIVE"]
    D --> E["WHERE con cortocircuito"]
    E --> G["GROUP BY y AGGREGATE"]
    G --> V["HAVING"]
    V --> P["SELECT y DISTINCT"]
    P --> O["ORDER BY estable con nulos al final"]
    O --> U["OFFSET y LIMIT"]
    U --> J["EXPORT atómico de JSON o CSV"]
```

`source_engine.py` pide un documento, extrae sus filas y después continúa la navegación. Todas las fuentes comparten presupuesto. `execution_engine.py` ejecuta las operaciones globales cuando termina la acumulación. `join_engine.py` indexa el lado derecho con claves tipadas. `aggregation_engine.py` forma grupos y calcula agregaciones sobre sus filas. WHERE y HAVING usan `filter_engine.py` con ámbitos distintos. El exportador puede escribir encabezados aun con cero filas.

`ExecutionResult` publica conteos por fuente, página, unión y agrupación. `found_count` representa las filas tras JOIN y antes de WHERE. Las descartadas por WHERE se calculan sobre esas filas. HAVING tiene sus propios conteos de grupos. Los intentos HTTP incluyen redirecciones y robots. Los manifiestos contabilizan cero intentos y cero bytes descargados, con el tamaño de cada HTML disponible en las estadísticas de página.

## Extensibilidad y límites

FIR v4 representa la navegación mediante `PaginationPlan` en la consulta tradicional o por `SourcePlan`. FIR v1–v3 conservan su estructura y vocabulario. La compilación elige la versión mínima necesaria para la consulta.

FIR es una representación de un DSL ejecutada por Python. La opción académica de generación intermedia requiere consulta con el docente. El cliente HTTP conserva los destinos autorizados.

Se conservan las limitaciones de regex sin timeout individual, plazo HTTP cooperativo, resolución DNS del sistema y concurrencia hostil sobre archivos. Las pruebas ejecutan las cuatro versiones en procesos con imports del compilador y acceso a red bloqueados. [Validación de la Fase 4](VALIDACION_HITO3_FASE4.md) · [Seguridad HTTP](SEGURIDAD_HTTP_HITO3_FASE4.md).
