# FIR — Fetchuccini Intermediate Representation

## Identidad y propósito

FIR es la representación intermedia estructurada de Fetchuccini. La versión de esta fase es **1** y la extensión convencional es **`.fir.json`**. Su codificación es JSON UTF-8 y su modelo en memoria continúa siendo el conjunto de dataclasses de `src/ir/models.py`. El lector admite BOM UTF-8 opcional; la escritura conserva una representación UTF-8 legible.

El plan guarda la fuente web, los contextos EACH, los campos, la expresión WHERE y el destino de exportación. Es información suficiente para ejecutar una consulta sin leer el `.wf` original ni importar ANTLR. No contiene código Python pendiente de evaluación ni una copia de la fuente que deba recompilarse.

FIR no es código máquina, LLVM IR ni un ejecutable nativo. La adecuación académica de una alternativa sin LLVM debe confirmarse con el docente.

## Envoltorio

```json
{
  "ir_version": 1,
  "plan": {
    "node": "ExecutionPlan",
    "source_url": "https://example.com/",
    "each_selector": null,
    "fields": [
      {
        "node": "FieldPlan",
        "alias": "titulo",
        "extractor_type": "text",
        "selector": "h1",
        "extractor_argument": null,
        "declared_type": "AUTO",
        "line": 0,
        "column": 0
      }
    ],
    "filter_expression": null,
    "export_format": "JSON",
    "export_path": "datos.json"
  }
}
```

Este es un documento completo de ejemplo de esquema, no una captura ni un resultado inventado de compilación. Las posiciones cero son los valores predeterminados permitidos por los modelos. Una compilación real conserva sus propias líneas y columnas.

El objeto raíz contiene **exactamente** `ir_version` y `plan`. La versión debe ser el entero 1; `true` no es un entero válido para esta regla. `plan` debe ser un nodo ExecutionPlan. No se admiten propiedades desconocidas ni claves JSON duplicadas.

## Tipos y convenciones

| Tipo del esquema | Representación JSON / memoria | Regla |
| --- | --- | --- |
| Cadena | `string` / `str` | Debe poder representarse en UTF-8. |
| Cadena opcional | `string` o `null` | Solo para propiedades que lo permiten. |
| Número | `number` / `int` o `float` | Finito; no admite booleanos, NaN o Infinity. |
| Posición | Entero / `int` | No negativo, incluyendo cero; los booleanos no cuentan como enteros. |
| Secuencia | Lista JSON / tupla | La reconstrucción conserva orden y tipos de los nodos. |
| Campo ausente de datos | `None` durante ejecución | No es un literal FIR nuevo; procede de la extracción. |

Todas las propiedades de los nodos que se enumeran a continuación son obligatorias, incluidas las que admiten `null` y las posiciones `line`/`column`. Los nombres distinguen mayúsculas y minúsculas.

## Esquema de nodos

### ExecutionPlan

| Propiedad | Tipo | Restricción |
| --- | --- | --- |
| `node` | Cadena | Exactamente `ExecutionPlan`. |
| `source_url` | Cadena | URL HTTP(S) válida conforme a FETCH. |
| `each_selector` | Cadena opcional | Selector CSS válido o null para contexto único. |
| `fields` | Lista de FieldPlan | Al menos un campo, orden de declaración y alias únicos. |
| `filter_expression` | Filtro o null | Comparison, AndExpression u OrExpression, o null sin WHERE. |
| `export_format` | Cadena | JSON o CSV. |
| `export_path` | Cadena | Nombre relativo seguro y extensión correspondiente. |

### FieldPlan

| Propiedad | Tipo | Restricción |
| --- | --- | --- |
| `node` | Cadena | Exactamente `FieldPlan`. |
| `alias` | Cadena | Formato ID del lexer, sin palabra reservada exacta y sin duplicados. |
| `extractor_type` | Cadena | text, attr o regex. |
| `selector` | Cadena | Selector CSS validado con Soup Sieve. |
| `extractor_argument` | Cadena opcional | null para text; atributo no vacío para attr; patrón válido para regex. |
| `declared_type` | Cadena | AUTO, STRING o NUMBER. |
| `line` | Posición | Línea de declaración disponible, o valor predeterminado cero. |
| `column` | Posición | Columna disponible, o valor predeterminado cero. |

La forma de un alias es `[a-zA-Z_][a-zA-Z0-9_]*`. Se rechazan los mismos literales reservados que reconoce el lexer: FETCH, EACH, EXTRACT, FROM, WHERE, EXPORT, AS, TO, JSON, CSV, text, attr, regex, NUMBER, STRING, AND y OR. La comparación es sensible a mayúsculas: `fetch` puede ser ID, `FETCH` no.

### Comparison

| Propiedad | Tipo | Restricción |
| --- | --- | --- |
| `node` | Cadena | Exactamente `Comparison`. |
| `left` | Operando | Identifier, StringLiteral o NumberLiteral. |
| `operator` | Cadena | `==`, `!=`, `<`, `<=`, `>` o `>=`. |
| `right` | Operando | Identifier, StringLiteral o NumberLiteral. |
| `line` | Posición | Posición conservada de la comparación, con cero permitido. |
| `column` | Posición | Posición conservada, con cero permitido. |

Los tipos se validan con las mismas reglas que el Visitor semántico. Un identificador debe existir en fields. Un campo explícitamente STRING no puede usarse en comparaciones de orden. Los literales STRING convertibles a número finito sí se admiten en ordenamientos. AUTO conserva la flexibilidad anterior; las incompatibilidades dependientes de datos continúan siendo errores del runtime.

### AndExpression y OrExpression

| Propiedad | Tipo | Restricción |
| --- | --- | --- |
| `node` | Cadena | AndExpression u OrExpression. |
| `operands` | Lista de filtros | Al menos dos elementos; cada uno Comparison, AndExpression u OrExpression. |

El árbol define la precedencia y agrupación; no hace falta almacenar paréntesis como nodos separados. El runtime evalúa de izquierda a derecha con cortocircuito. Una comparación única se representa como Comparison, no mediante un AND/OR con un único hijo.

### Operand nodes

| Nodo | Propiedades exactas | Regla |
| --- | --- | --- |
| Identifier | `node`, `name` | `node="Identifier"`; name referencia un alias declarado. |
| StringLiteral | `node`, `value` | `node="StringLiteral"`; value es una cadena UTF-8 válida. |
| NumberLiteral | `node`, `value` | `node="NumberLiteral"`; value es un número finito y puede ser negativo. |

No hay nodos booleanos, null, funciones, transformaciones o instrucciones de importación en FIR v1. Un StringLiteral con texto `"null"` sigue siendo una cadena; no introduce el literal NULL del lenguaje.

## Ejemplo completo con lógica y número negativo

```json
{
  "ir_version": 1,
  "plan": {
    "node": "ExecutionPlan",
    "source_url": "https://books.toscrape.com/",
    "each_selector": "article.product_pod",
    "fields": [
      {
        "node": "FieldPlan",
        "alias": "titulo",
        "extractor_type": "attr",
        "selector": "h3 a",
        "extractor_argument": "title",
        "declared_type": "STRING",
        "line": 0,
        "column": 0
      },
      {
        "node": "FieldPlan",
        "alias": "precio",
        "extractor_type": "regex",
        "selector": "p.price_color",
        "extractor_argument": "[0-9.]+",
        "declared_type": "NUMBER",
        "line": 0,
        "column": 0
      }
    ],
    "filter_expression": {
      "node": "OrExpression",
      "operands": [
        {
          "node": "Comparison",
          "left": {"node": "Identifier", "name": "titulo"},
          "operator": "==",
          "right": {"node": "StringLiteral", "value": "Guía del Perú"},
          "line": 0,
          "column": 0
        },
        {
          "node": "AndExpression",
          "operands": [
            {
              "node": "Comparison",
              "left": {"node": "Identifier", "name": "precio"},
              "operator": ">=",
              "right": {"node": "NumberLiteral", "value": -10.0},
              "line": 0,
              "column": 0
            },
            {
              "node": "Comparison",
              "left": {"node": "Identifier", "name": "precio"},
              "operator": "<",
              "right": {"node": "NumberLiteral", "value": 25.0},
              "line": 0,
              "column": 0
            }
          ]
        }
      ]
    },
    "export_format": "JSON",
    "export_path": "catalogo/precios.json"
  }
}
```

Este segundo documento también es un ejemplo de especificación. Un FIR generado desde los ejemplos del repositorio se obtiene con `python -m src.cli compile examples/books_demo.wf`; sus metadatos deben corresponder a ese archivo concreto.

## API y round-trip

```python
from src.ir.serialization import plan_to_dict, plan_from_dict, export_plan, load_plan

document = plan_to_dict(original_plan)
restored_plan = plan_from_dict(document)
assert restored_plan == original_plan
assert plan_to_dict(restored_plan) == document

path = export_plan(original_plan, "compiled/consulta.fir.json")
assert load_plan(path) == original_plan
```

`plan_from_dict` recibe el documento completo, no solo el objeto plan. La reconstrucción utiliza funciones y clases explícitas; no resuelve dinámicamente el contenido de `node`. Los arrays vuelven a ser tuplas de los modelos y las posiciones se conservan.

`plan_to_dict` produce el mismo documento para el mismo plan. La escritura es legible y determinista para ese plan; no serializa NaN o Infinity. La API conserva los nombres públicos anteriores y añade las funciones de carga. `export_plan` sigue aceptando una ruta `.json` histórica; la CLI canónica exige `.fir.json` al generar FIR.

## Validación y límites

| Límite | Valor y forma de contar |
| --- | --- |
| Tamaño de archivo | 5 MiB, es decir 5 × 1024 × 1024 bytes de FIR. |
| Profundidad | 128 niveles de nodos tipados; ExecutionPlan es nivel 1. |
| Cantidad de nodos | 100 000 nodos tipados, incluidos FieldPlan, comparaciones, lógica y operandos. |

El envoltorio JSON, los objetos auxiliares y las listas no añaden niveles de nodo. Los FieldPlan y el filtro, cuando existe, son hijos del ExecutionPlan en nivel 2. La cantidad cuenta apariciones de nodos. Para documentos recibidos como diccionario por API se comprueba el tamaño de su JSON compacto; la escritura comprueba los bytes de su JSON legible, incluido el salto final. Un plan cercano al máximo compacto puede exceder el tamaño de exportación al agregar sangría. El archivo se lee con un máximo de 5 MiB más un byte para detectar exceso; los espacios del propio archivo también cuentan.

Un límite excedido se reporta de forma controlada. Hay además una comprobación previa de contenedores JSON, coherente con la profundidad de nodos, antes del lector recursivo. La lectura y reconstrucción traducen límites de recursión a diagnóstico, sin traceback esperado para el usuario.

La validación estructural comprueba propiedades exactas, clases/tipos, posiciones, números y posiciones permitidas de cada nodo. La semántica comprueba alias, fuentes, selectores, patrones, argumentos, tipos, referencias, operadores y EXPORT. Un documento manual no puede eludir S01-S08.

La carga FIR completa su validación antes de leer HTML, realizar HTTP o escribir resultados. La URL válida no autoriza un origen: el cliente HTTP aplica después su política de destinos públicos y orígenes admitidos. Las rutas de HTML local proceden de la CLI/API explícita, no del FIR. Quien construya dataclasses manualmente debe validarlas con `validate_plan` antes de invocar el runtime; ese contrato no equivale a ejecutar datos arbitrarios sin validación.

## Diagnósticos

Todos exponen `phase="ir"`, código, mensaje y `path` estructural cuando está disponible mediante `IRValidationError`.

| Código | Categoría | Ejemplos |
| --- | --- | --- |
| IR01 | Lectura y JSON | Archivo ausente/ilegible, UTF-8 inválido, JSON malformado. |
| IR02 | Versión incompatible | ir_version 99 o un valor que no sea el entero 1. |
| IR03 | Esquema y valores estructurales | Raíz incorrecta, propiedad ausente/desconocida, claves duplicadas, nodo desconocido, booleano numérico, número no finito o posición inválida. |
| IR04 | Semántica | Alias duplicado, referencia inexistente, CSS/regex inválidos, tipo/operador incompatible o ruta insegura. |
| IR05 | Recursos | Tamaño, profundidad, nodos o recursión excedidos. |

La ausencia de `ir_version` pertenece al esquema incompleto (IR03); un `ir_version` presente pero no admitido produce IR02. Cuando se conoce una regla S01-S08, el mensaje IR04 puede conservarla como información complementaria sin modificar ese código histórico.

Un ejemplo de ruta es `plan.filter_expression.operands[1].left`. Los diagnósticos no inventan línea/columna del JSON ni del programa original. Los conflictos entre el FIR y el destino EXPORT se bloquean antes de cualquier ejecución.

## Compatibilidad y política de versión

Los documentos versión 1 exportados por el Hito 2 usan estos mismos nombres de nodos y propiedades. Pueden cargarse aunque su extensión sea `.json`; deben satisfacer las validaciones ahora comprobadas. Que un JSON haya sido escrito por una herramienta no exime a su contenido de validación.

No se incrementa la versión por añadir el lector y validador. Al introducir nuevos nodos o cambiar semántica/esquema en fases posteriores se deberá decidir una nueva versión, documentar compatibilidad o migración y añadir pruebas. FIR v1 no ignora silenciosamente nodos ni propiedades futuras.

La IR no guarda credenciales, rutas absolutas del equipo ni secretos. EXPORT conserva nombres relativos. Los presupuestos y la reconstrucción explícita no convierten a FIR en un sandbox universal; se mantienen las limitaciones reales de regex, red, CPU y sistema de archivos documentadas en la arquitectura.
