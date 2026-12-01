# Arquitectura del Hito 3, Fase 1

## Dos etapas independientes

La Fase 1 conserva `ExecutionPlan` como modelo central y completa su persistencia mediante FIR versión 1. La compilación y la ejecución tienen entradas diferentes: el compilador consume fuente `.wf`; el runtime puede consumir exclusivamente un plan reconstruido desde FIR.

```mermaid
flowchart LR
    subgraph COMPILE["Proceso de compilación"]
        A["Fuente .wf"] --> B["Lexer y parser ANTLR"]
        B --> C["Semántica y tabla de símbolos"]
        C --> D["ExecutionPlan"]
        D --> E["Validación y serialización"]
        E --> F["Archivo FIR .fir.json"]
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
    G --> H["HTML local explícito o HTTP autorizado"]
    H --> I["Extracción y conversión"]
    I --> J["Filtro con cortocircuito"]
    J --> K["Exportación atómica"]
```

La ruta directa y `run` comparten la ejecución. La CLI y el driver histórico también comparten `src/workflow.py`, evitando dos implementaciones divergentes del pipeline. El driver mantiene sus opciones y la tupla `(éxito, fase_fallida)`.

## Módulos y responsabilidades

| Módulo | Responsabilidad |
| --- | --- |
| `src/compiler.py` | `compile_source` y `compile_file`: lexer, parser, semántica y construcción del plan. |
| `src/generated/` y `grammar/` | Reconocimiento del lenguaje existente con ANTLR 4.13.2. No se añaden construcciones de fases posteriores. |
| `src/semantic/semantic_checker.py` | Visitor, Symbol/SymbolTable y diagnósticos S01-S08 con posición. |
| `src/domain_validation.py` | Reglas estáticas de URL, alias, selectores, regex, extractores, tipos, números, operadores y compatibilidad, sin ANTLR. |
| `src/ir/models.py` | Dataclasses de plan, campos, lógica y operandos. |
| `src/ir/plan_builder.py` | Traducir exclusivamente el parse tree válido a esas dataclasses. |
| `src/ir/serialization.py` | Documento FIR, escritura, lectura y reconstrucción explícita de nodos. |
| `src/ir/validator.py` | Esquema v1, presupuestos de recursos y reglas semánticas de la IR. |
| `src/ir/errors.py` | `IRValidationError`, fase ir, código y ruta estructural. |
| `src/workflow.py` | Compilación diferida, presentación de diagnósticos, ejecución compartida y colisiones entre destinos. |
| `src/cli.py` | Subcomandos validate, compile, run y execute con argparse. |
| `src/driver.py` | Interfaz histórica conservada, delegando operaciones compartidas. |
| `src/output_paths.py` | Confinamiento de escritura bajo outputs y resolución de rutas existentes. |
| `src/runtime/` | HTTP, parseo HTML, extracción, conversión, filtros y exportación. |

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
    G --> H["ir.models"]
    B --> I["runtime"]
    I --> H
    I --> G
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

## Extensibilidad y límites

El formato permanece en versión 1 porque utiliza los mismos modelos y nombres de propiedades. El registro explícito de nodos, el esquema y los validadores deberán cambiar conjuntamente cuando una fase nueva añada capacidades. No se aceptan propiedades desconocidas como un modo implícito de extensión.

FIR es una representación propia de un DSL ejecutada por Python; no es código nativo ni LLVM IR. Su elección técnica necesita la consulta académica indicada por el docente. No se amplían en esta fase la navegación HTTP ni el lenguaje.

Se conservan las limitaciones de regex sin timeout individual, plazo HTTP cooperativo, resolución DNS de sistema y concurrencia hostil sobre archivos. Los presupuestos FIR son defensas concretas de recursos, no una promesa de seguridad frente a cualquier entrada. La evidencia de desacoplamiento y equivalencia se recoge en [VALIDACION_HITO3_FASE1.md](VALIDACION_HITO3_FASE1.md).
