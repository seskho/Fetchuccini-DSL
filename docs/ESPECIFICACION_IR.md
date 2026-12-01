# FIR — Fetchuccini Intermediate Representation

## Identidad y propósito

FIR es la representación intermedia estructurada de Fetchuccini. Admite **v1**, **v2**, **v3** y **v4** con extensión convencional `.fir.json`. El modelo en memoria usa las dataclasses de `src/ir/models.py`. El lector admite un BOM UTF-8 opcional y la escritura utiliza UTF-8 legible.

El plan guarda la fuente web, los contextos EACH, los campos, la expresión WHERE y el destino de exportación. Es información suficiente para ejecutar una consulta sin leer el `.wf` original ni importar ANTLR. No contiene código Python pendiente de evaluación ni una copia de la fuente que deba recompilarse.

FIR no es código máquina, LLVM IR ni un ejecutable nativo. La adecuación académica de una alternativa sin LLVM debe confirmarse con el docente.

## Envoltorio y esquema histórico de FIR v1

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

El objeto raíz contiene **exactamente** `ir_version` y `plan`. En el esquema histórico mostrado, la versión es el entero 1. Las versiones admitidas son los enteros 1, 2, 3 y 4. Un booleano no es una versión válida. `plan` debe ser un nodo ExecutionPlan. No se admiten propiedades desconocidas ni claves JSON duplicadas.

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

### Nodos operando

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

La validación estructural comprueba propiedades exactas, clases, tipos, posiciones, números y posiciones permitidas de cada nodo. La semántica comprueba alias, fuentes, selectores, patrones, argumentos, tipos, referencias, operadores y EXPORT. FIR v3 aplica las reglas S01-S19 actuales sin invalidar retroactivamente los esquemas y palabras reservadas históricos.

La carga FIR completa su validación antes de leer HTML, realizar HTTP o escribir resultados. La URL válida no autoriza un origen: el cliente HTTP aplica después su política de destinos públicos y orígenes admitidos. Las rutas de HTML local proceden de la CLI/API explícita, no del FIR. Quien construya dataclasses manualmente debe validarlas con `validate_plan` antes de invocar el runtime; ese contrato no equivale a ejecutar datos arbitrarios sin validación.

## Diagnósticos

Todos exponen `phase="ir"`, código, mensaje y `path` estructural cuando está disponible mediante `IRValidationError`.

| Código | Categoría | Ejemplos |
| --- | --- | --- |
| IR01 | Lectura y JSON | Archivo ausente/ilegible, UTF-8 inválido, JSON malformado. |
| IR02 | Versión incompatible | ir_version 99, booleano o valor que no sea uno de los enteros 1, 2, 3 y 4. |
| IR03 | Esquema y valores estructurales | Raíz incorrecta, propiedad ausente/desconocida, claves duplicadas, nodo desconocido, booleano numérico, número no finito o posición inválida. |
| IR04 | Semántica | Alias duplicado, referencia inexistente, CSS/regex inválidos, tipo/operador incompatible o ruta insegura. |
| IR05 | Recursos | Tamaño, profundidad, nodos o recursión excedidos. |

La ausencia de `ir_version` pertenece al esquema incompleto (IR03). Un `ir_version` presente pero no admitido produce IR02. Cuando se conoce una regla S01-S20, el mensaje IR04 conserva ese código como información complementaria.

Un ejemplo de ruta es `plan.filter_expression.operands[1].left`. Los diagnósticos no inventan línea/columna del JSON ni del programa original. Los conflictos entre el FIR y el destino EXPORT se bloquean antes de cualquier ejecución.

## Compatibilidad y política de versión

Los documentos versión 1 exportados por el Hito 2 usan estos mismos nombres de nodos y propiedades. Pueden cargarse aunque su extensión sea `.json`; deben satisfacer las validaciones ahora comprobadas. Que un JSON haya sido escrito por una herramienta no exime a su contenido de validación.

La selección automática usa la versión mínima que representa todas las operaciones. Una consulta que solo usa operaciones históricas genera v1. DERIVE, proyección, nuevos filtros, ordenamiento o límites seleccionan v2. Fuentes nombradas, referencias cualificadas, uniones, agrupación, agregaciones o HAVING requieren v3. Una agregación global tradicional también genera v3. PAGINATE en la consulta tradicional o en cualquiera de sus fuentes selecciona v4.

Al cargar y volver a guardar un documento se conserva su versión mediante un metadato interno que no se añade al nodo JSON. Esa versión se conserva incluso si el plan utiliza solo un subconjunto de operaciones. Un metadato histórico no permite omitir funciones de una versión superior, incluida paginación anidada en SourcePlan. La serialización rechaza ese estado como IR03 en `plan.ir_version`.

Cada versión utiliza sus palabras reservadas. SELECT puede seguir siendo un alias de FIR v1. SOURCE, SUM o GROUP pueden seguir siendo alias en artefactos anteriores donde aún no eran reservados. Al recompilar la fuente rige el léxico actual y esos alias pueden requerir renombramiento. La detección de versión recorre también expresiones anidadas, de modo que una referencia cualificada dentro de una función no pasa inadvertida.

La IR no guarda credenciales, rutas absolutas del equipo ni secretos. EXPORT conserva nombres relativos. Los presupuestos y la reconstrucción explícita no convierten a FIR en un sandbox universal; se mantienen las limitaciones reales de regex, red, CPU y sistema de archivos documentadas en la arquitectura.

## Esquema FIR v2

El envoltorio conserva las claves `ir_version` y `plan`. Con versión 2, `ExecutionPlan` conserva las seis propiedades históricas y exige las seis siguientes. La etiqueta `node` lleva el total a 13 propiedades.

| Propiedad adicional | Tipo y restricciones |
| --- | --- |
| `derived_fields` | Lista ordenada de `DerivedFieldPlan`, vacía si se omite DERIVE. |
| `projection` | `null` o lista no vacía de `ProjectionItem`. |
| `distinct` | Booleano. `true` requiere `projection`. |
| `order_by` | Lista ordenada de `OrderItem`. |
| `limit` | `null` o entero de 0 a 2 147 483 647. |
| `offset` | Entero del mismo rango. Un valor positivo requiere `limit`. |

Los ocho nodos nuevos exigen sus propiedades exactas, además de `node`. Un operando de predicado es un identificador o literal. Una expresión de valor puede ser también una llamada.

| Nodo | Propiedades | Posición admitida |
| --- | --- | --- |
| `FunctionCall` | `name`, `arguments`, `line`, `column` | Expresión DERIVE o argumento de otra llamada. `arguments` contiene expresiones de valor ordenadas. |
| `DerivedFieldPlan` | `alias`, `expression`, `inferred_type`, `line`, `column` | `derived_fields`. El cargador recalcula el tipo. |
| `ProjectionItem` | `source_name`, `output_name`, `line`, `column` | `projection`. El nombre original pertenece a procesamiento. |
| `OrderItem` | `field_name`, `direction`, `line`, `column` | `order_by`. La dirección es ASC o DESC y el nombre pertenece a la salida. |
| `NotExpression` | `operand` | Filtro. Su hijo es otro filtro. |
| `InExpression` | `operand`, `values`, `line`, `column` | Filtro. `values` es una lista no vacía de literales compatibles. |
| `ContainsExpression` | `left`, `right`, `line`, `column` | Filtro con operandos textuales compatibles. |
| `IsNullExpression` | `operand`, `negated`, `line`, `column` | Filtro. `negated` es booleano. |

El registro de nodos admite estos tipos de forma explícita. `ir_version` se conserva como metadato del modelo al cargar. Dentro del documento solo aparece en el envoltorio. Los nodos v2 y las propiedades adicionales se rechazan al declarar versión 1.

### Ejemplo completo de FIR v2

El plan calcula la longitud de títulos presentes, deduplica las longitudes, ordena de mayor a menor, omite la primera y exporta hasta tres. Las posiciones cero representan nodos construidos para este ejemplo de esquema.

```json
{
  "ir_version": 2,
  "plan": {
    "node": "ExecutionPlan",
    "source_url": "https://books.toscrape.com/",
    "each_selector": "article.product_pod",
    "fields": [
      {
        "node": "FieldPlan",
        "alias": "titulo",
        "extractor_type": "text",
        "selector": "h3 a",
        "extractor_argument": null,
        "declared_type": "STRING",
        "line": 0,
        "column": 0
      }
    ],
    "filter_expression": {
      "node": "NotExpression",
      "operand": {
        "node": "IsNullExpression",
        "operand": {
          "node": "Identifier",
          "name": "titulo"
        },
        "negated": false,
        "line": 0,
        "column": 0
      }
    },
    "export_format": "CSV",
    "export_path": "avanzados/ejemplo.csv",
    "derived_fields": [
      {
        "node": "DerivedFieldPlan",
        "alias": "letras",
        "expression": {
          "node": "FunctionCall",
          "name": "LENGTH",
          "arguments": [
            {
              "node": "Identifier",
              "name": "titulo"
            }
          ],
          "line": 0,
          "column": 0
        },
        "inferred_type": "NUMBER",
        "line": 0,
        "column": 0
      }
    ],
    "projection": [
      {
        "node": "ProjectionItem",
        "source_name": "letras",
        "output_name": "longitud",
        "line": 0,
        "column": 0
      }
    ],
    "distinct": true,
    "order_by": [
      {
        "node": "OrderItem",
        "field_name": "longitud",
        "direction": "DESC",
        "line": 0,
        "column": 0
      }
    ],
    "limit": 3,
    "offset": 1
  }
}
```

Para obtener un artefacto real con posiciones del compilador, se puede compilar `examples/advanced_local.wf`. Los límites compartidos son 5 MiB, 128 niveles de nodos y 100 000 nodos. El lector admite como máximo 20 propiedades por objeto conforme al esquema v4 más amplio y después comprueba las propiedades exactas de cada versión. Los esquemas v1 y v2 conservan sus 7 y 13 propiedades de ExecutionPlan. La suite prueba ida y vuelta, falsificación de tipos, nombres reservados históricos y ejecución sin ANTLR. [Pruebas de FIR v2](../tests/test_ir_v2.py).

## Esquema FIR v3

ExecutionPlan v3 contiene las 13 propiedades de v2 más las seis siguientes. En total son **19 propiedades contando `node`**, todas obligatorias. El metadato interno de versión no forma parte del nodo serializado.

| Propiedad adicional | Tipo | Regla |
| --- | --- | --- |
| `sources` | Lista de SourcePlan | Vacía en modalidad tradicional. De 1 a 16 fuentes en modalidad nombrada. |
| `base_source` | Cadena o null | Nombre de la fuente inicial en modalidad SOURCE. Null en la tradicional. |
| `joins` | Lista de JoinPlan | Uniones en orden de incorporación de fuentes. |
| `group_by` | Lista de GroupKeyPlan | Claves de agrupación y nombres resultantes, en orden. |
| `aggregates` | Lista de AggregateFieldPlan | Agregaciones calculadas sobre el ámbito anterior a agrupar. |
| `having_expression` | Filtro o null | Se evalúa sobre claves y alias agregados. Requiere GROUP BY o AGGREGATE. |

### Dos modalidades excluyentes

En una consulta tradicional se mantienen `source_url` como cadena HTTP(S), `each_selector` como selector o null y `fields` como lista no vacía. `sources` y `joins` son listas vacías y `base_source` es null. Esa modalidad puede agrupar o agregar sin declarar fuentes nombradas.

En modalidad SOURCE, todas las definiciones residen en `sources`. Los valores tradicionales son exactamente `source_url: null`, `each_selector: null` y `fields: []`. `base_source` referencia una fuente declarada. Cada fuente participa una sola vez como inicial o como destino de JOIN. Una fuente sin utilizar, una incorporación repetida o un estado que mezcla ambas modalidades produce IR04 con S12.

El esquema v3 permite null en `source_url` únicamente para representar esa modalidad. La validación semántica rechaza los estados incoherentes. Los esquemas históricos v1 y v2 siguen exigiendo una URL textual y no aceptan las seis propiedades nuevas.

### Nodos nuevos

Además de `node`, cada nodo exige exactamente las propiedades indicadas. Todas las posiciones son enteros no negativos, sin confundir booleanos con enteros.

| Nodo | Propiedades y tipos | Restricciones |
| --- | --- | --- |
| `QualifiedIdentifier` | `source`: cadena, `name`: cadena | Dos identificadores simples válidos de v3. No se admite esconder `fuente.campo` dentro de un nodo Identifier simple. |
| `SourcePlan` | `name`: cadena, `source_url`: cadena, `each_selector`: cadena o null, `fields`: lista FieldPlan, `line`, `column` | Nombre único y válido. URL, CSS y extractores se validan por fuente. Cada fuente necesita al menos un campo. |
| `JoinPlan` | `join_type`: cadena, `source_name`: cadena, `left_key`, `right_key`: referencias, `line`, `column`, `operator`: cadena | Tipo INNER o LEFT, operador exactamente `==`. Una clave corresponde al conjunto incorporado y la otra a la fuente nueva. |
| `GroupKeyPlan` | `source_reference`: referencia, `output_name`: cadena, `line`, `column` | Campo disponible antes de agrupar, sin repetir identidad ni nombre de salida. |
| `AggregateCall` | `function_name`: cadena, `argument`: referencia o null, `count_all`: booleano, `line`, `column` | Función COUNT, SUM, AVG, MIN o MAX y configuración de argumento coherente. |
| `AggregateFieldPlan` | `alias`: cadena, `call`: AggregateCall, `inferred_type`: cadena, `line`, `column` | Alias de salida no duplicado. Su tipo se recalcula y se compara con el almacenado. |

Una referencia estructural es Identifier o QualifiedIdentifier. Las claves de JOIN se admiten como referencias en el esquema para informar S14 cuando el nodo es un Identifier sin cualificar. Los literales y las funciones no son claves de JOIN, GROUP BY ni argumentos de agregación y se rechazan en estructura.

`QualifiedIdentifier` también puede aparecer en operandos de WHERE, expresiones DERIVE y argumentos de funciones escalares. Los filtros siguen sin admitir llamadas directas a funciones. Los valores de IN siguen siendo exclusivamente literales STRING o NUMBER.

`ProjectionItem.source_name` y `OrderItem.field_name` conservan el tipo cadena de los modelos existentes. La primera puede representar una referencia como `productos.codigo`. La segunda debe corresponder al esquema final disponible. Esto no autoriza puntos dentro de `Identifier.name`, ni partes compuestas dentro de `QualifiedIdentifier.source` o `.name`.

### Validación de fuentes y ámbitos

Los campos de cada SourcePlan se verifican con S01, S03, S04, S05 y S06. El mismo alias en fuentes diferentes es válido. Dentro de una fuente debe ser único. Los nombres de fuente duplicados producen S11 y sus usos inexistentes, prematuros, repetidos o ausentes producen S12.

Las referencias simples se resuelven contra el conjunto disponible. Si coinciden con varias fuentes producen S13 y deben cualificarse. Las claves de JOIN conservan su identidad de fuente. Cambiar el operador, usar claves sin cualificar, comparar tipos explícitos incompatibles o no incorporar correctamente el lado nuevo produce S14.

GROUP BY y AGGREGATE generan un esquema nuevo. HAVING y SELECT solo pueden usar sus claves y alias agregados. Una columna individual eliminada al agrupar produce S17. ORDER BY sigue validándose sobre la salida y conserva S10.

### Firmas y coherencia de agregación

| Llamada | `argument` | `count_all` | `inferred_type` válido |
| --- | --- | --- | --- |
| COUNT(*) | null | true | NUMBER |
| COUNT(campo) | Referencia disponible | false | NUMBER |
| SUM(campo) | Referencia NUMBER o AUTO | false | NUMBER |
| AVG(campo) | Referencia NUMBER o AUTO | false | NUMBER |
| MIN(campo) | Referencia STRING, NUMBER o AUTO | false | Tipo del argumento |
| MAX(campo) | Referencia STRING, NUMBER o AUTO | false | Tipo del argumento |

`count_all: true` no puede coexistir con un argumento y solo corresponde a COUNT. Una función desconocida, argumento no admitido, referencia a un agregado anterior o tipo inferido falsificado se rechaza con IR04 y S16. Las agregaciones consultan el ámbito previo, no un esquema de símbolos confiado desde el JSON. DERIVE conserva también la comprobación de sus tipos inferidos.

### Límites y ejecución independiente

Los 5 MiB, 128 niveles de nodos y 100 000 nodos no cambian. SourcePlan, QualifiedIdentifier, JoinPlan, GroupKeyPlan, AggregateCall y AggregateFieldPlan cuentan como nodos tipados. Las listas que los contienen no suman niveles. Por ejemplo, ExecutionPlan, SourcePlan y FieldPlan alcanzan niveles 1, 2 y 3.

El recorrido de esquema y la comprobación de referencias son iterativos. El lector mantiene la detección de duplicados, UTF-8 inválido, números no finitos y anidamiento excesivo. El límite de propiedades por objeto se deriva del esquema mayor, sin convertir el lector en permisivo. La reconstrucción solo instancia las clases registradas.

La carga valida FIR v3 antes de HTTP, lectura de HTML explícito o exportación. Ningún SourcePlan contiene rutas locales de HTML ni habilita orígenes HTTP. Las asignaciones de archivos proceden exclusivamente de la CLI o API. Las URL siguen sometidas a la misma política de red al ejecutar cada fuente.

El cargador y las reglas de dominio no importan ANTLR, el compilador, los generados, el Visitor o PlanBuilder. V1, v2 y v3 utilizan el mismo runtime. FIR continúa siendo código intermedio propio, sin equipararse a LLVM IR o código máquina.

### Ejemplos completos generados por la CLI

Los dos documentos siguientes se copiaron de archivos generados realmente con estos comandos desde la raíz del repositorio. Sus posiciones corresponden a los ejemplos versionados y no se inventaron.

```powershell
.\.venv\Scripts\python.exe -m src.cli compile examples/group_local.wf
.\.venv\Scripts\python.exe -m src.cli compile examples/join_local.wf
```

#### Agrupación tradicional

Fuente: [examples/group_local.wf](../examples/group_local.wf). Artefacto: `outputs/compiled/group_local.fir.json`.

```json
{
  "ir_version": 3,
  "plan": {
    "node": "ExecutionPlan",
    "source_url": "https://books.toscrape.com/",
    "each_selector": "article.product_pod",
    "fields": [
      {
        "node": "FieldPlan",
        "alias": "categoria",
        "extractor_type": "text",
        "selector": ".categoria",
        "extractor_argument": null,
        "declared_type": "STRING",
        "line": 4,
        "column": 4
      },
      {
        "node": "FieldPlan",
        "alias": "disponibilidad",
        "extractor_type": "text",
        "selector": ".availability",
        "extractor_argument": null,
        "declared_type": "STRING",
        "line": 5,
        "column": 4
      }
    ],
    "filter_expression": null,
    "export_format": "JSON",
    "export_path": "relacional/grupos.json",
    "derived_fields": [],
    "projection": null,
    "distinct": false,
    "order_by": [],
    "limit": null,
    "offset": 0,
    "sources": [],
    "base_source": null,
    "joins": [],
    "group_by": [
      {
        "node": "GroupKeyPlan",
        "source_reference": {
          "node": "Identifier",
          "name": "categoria"
        },
        "output_name": "seccion",
        "line": 7,
        "column": 9
      },
      {
        "node": "GroupKeyPlan",
        "source_reference": {
          "node": "Identifier",
          "name": "disponibilidad"
        },
        "output_name": "disponibilidad",
        "line": 7,
        "column": 31
      }
    ],
    "aggregates": [],
    "having_expression": null
  }
}
```

#### Fuentes nombradas e INNER JOIN

Fuente: [examples/join_local.wf](../examples/join_local.wf). Artefacto: `outputs/compiled/join_local.fir.json`.

```json
{
  "ir_version": 3,
  "plan": {
    "node": "ExecutionPlan",
    "source_url": null,
    "each_selector": null,
    "fields": [],
    "filter_expression": null,
    "export_format": "JSON",
    "export_path": "relacional/inner.json",
    "derived_fields": [],
    "projection": [
      {
        "node": "ProjectionItem",
        "source_name": "productos.codigo",
        "output_name": "codigo",
        "line": 24,
        "column": 7
      },
      {
        "node": "ProjectionItem",
        "source_name": "nombre",
        "output_name": "nombre",
        "line": 24,
        "column": 25
      },
      {
        "node": "ProjectionItem",
        "source_name": "inventario.stock",
        "output_name": "stock",
        "line": 24,
        "column": 33
      }
    ],
    "distinct": false,
    "order_by": [],
    "limit": null,
    "offset": 0,
    "sources": [
      {
        "node": "SourcePlan",
        "name": "productos",
        "source_url": "https://example.com/productos",
        "each_selector": ".producto",
        "fields": [
          {
            "node": "FieldPlan",
            "alias": "codigo",
            "extractor_type": "text",
            "selector": ".codigo",
            "extractor_argument": null,
            "declared_type": "STRING",
            "line": 5,
            "column": 8
          },
          {
            "node": "FieldPlan",
            "alias": "nombre",
            "extractor_type": "text",
            "selector": ".nombre",
            "extractor_argument": null,
            "declared_type": "STRING",
            "line": 6,
            "column": 8
          },
          {
            "node": "FieldPlan",
            "alias": "categoria",
            "extractor_type": "text",
            "selector": ".categoria",
            "extractor_argument": null,
            "declared_type": "STRING",
            "line": 7,
            "column": 8
          },
          {
            "node": "FieldPlan",
            "alias": "precio",
            "extractor_type": "text",
            "selector": ".precio",
            "extractor_argument": null,
            "declared_type": "NUMBER",
            "line": 8,
            "column": 8
          }
        ],
        "line": 1,
        "column": 7
      },
      {
        "node": "SourcePlan",
        "name": "inventario",
        "source_url": "https://example.com/inventario",
        "each_selector": ".item",
        "fields": [
          {
            "node": "FieldPlan",
            "alias": "codigo",
            "extractor_type": "text",
            "selector": ".codigo",
            "extractor_argument": null,
            "declared_type": "STRING",
            "line": 16,
            "column": 8
          },
          {
            "node": "FieldPlan",
            "alias": "stock",
            "extractor_type": "text",
            "selector": ".stock",
            "extractor_argument": null,
            "declared_type": "NUMBER",
            "line": 17,
            "column": 8
          },
          {
            "node": "FieldPlan",
            "alias": "proveedor",
            "extractor_type": "text",
            "selector": ".proveedor",
            "extractor_argument": null,
            "declared_type": "STRING",
            "line": 18,
            "column": 8
          }
        ],
        "line": 12,
        "column": 7
      }
    ],
    "base_source": "productos",
    "joins": [
      {
        "node": "JoinPlan",
        "join_type": "INNER",
        "source_name": "inventario",
        "left_key": {
          "node": "QualifiedIdentifier",
          "source": "productos",
          "name": "codigo"
        },
        "right_key": {
          "node": "QualifiedIdentifier",
          "source": "inventario",
          "name": "codigo"
        },
        "line": 23,
        "column": 0,
        "operator": "=="
      }
    ],
    "group_by": [],
    "aggregates": [],
    "having_expression": null
  }
}
```

### Reproducción y pruebas

Las muestras JSON de este documento se vuelven a validar con `plan_from_dict` y `plan_to_dict`. La prueba de FIR v3 conserva versiones anteriores, propiedades exactas, posiciones, determinismo, ámbitos y diagnósticos, además de límites de profundidad, nodos y bytes.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_ir_v3.py tests/test_ir_v2.py tests/test_ir_validation.py tests/test_ir_serialization.py -q
```

[Pruebas de FIR v3](../tests/test_ir_v3.py). La ejecución independiente y la equivalencia con la consulta directa se documentan en la validación de la Fase 3, con archivos y conteos reales separados de esta especificación.

## Esquema FIR v4

FIR v4 incorpora paginación y conserva todos los nodos de v3. La selección automática la utiliza únicamente si ExecutionPlan o alguna SourcePlan contiene PaginationPlan. Las consultas sin paginación siguen generando la versión mínima v1, v2 o v3. Un documento cargado conserva su versión al volver a serializarse.

### Propiedades exactas nuevas

| Nodo | Propiedad | Tipo y regla |
| --- | --- | --- |
| ExecutionPlan | `pagination` | PaginationPlan o null. Obligatoria como propiedad de v4. Solo puede contener un nodo en modalidad tradicional. |
| SourcePlan | `pagination` | PaginationPlan o null. Obligatoria en cada fuente v4. Cada fuente configura su navegación de forma independiente. |
| PaginationPlan | `node` | Exactamente `PaginationPlan`. |
| PaginationPlan | `next_selector` | Cadena no vacía y selector CSS válido de NEXT. |
| PaginationPlan | `max_pages` | Entero real entre 1 y 20, incluidos ambos extremos. No admite booleanos ni fracciones. |
| PaginationPlan | `line` | Entero no negativo. Posición disponible de la cláusula o cero. |
| PaginationPlan | `column` | Entero no negativo. Posición disponible o cero. |

ExecutionPlan v4 tiene **20 propiedades contando node**. SourcePlan v4 tiene ocho propiedades contando node y PaginationPlan tiene cinco. No se incluye el metadato interno ir_version dentro de los nodos. Las listas se reconstruyen como tuplas y las posiciones se conservan.

En modalidad tradicional, `ExecutionPlan.pagination` contiene la intención de navegación y `sources` permanece vacío. En modalidad SOURCE, la paginación está en cada fuente y `ExecutionPlan.pagination` debe ser null. La presencia simultánea de ambas configuraciones produce IR04 con S20.

Los esquemas v1, v2 y v3 permanecen exactos. No aceptan una propiedad pagination, aunque su valor sea null, ni un nodo PaginationPlan en otra posición. Marcar un plan paginado en memoria como v3 o anterior no permite descartarlo silenciosamente al serializar. Ese conflicto genera IR03.

### Validación S20 y recursos

El selector se valida con los mismos helpers del compilador. MAX se almacena como int y se comprueba sin convertirlo a float. Un selector inválido o un entero fuera de 1–20 produce IR04 con S20. Una representación JSON de tipo incorrecto, como true o 2.0 en max_pages, produce IR03 antes de la semántica. Las rutas precisas incluyen `plan.pagination.next_selector` o `plan.sources[0].pagination.max_pages`.

Los límites FIR continúan siendo 5 MiB, 128 niveles y 100 000 nodos. PaginationPlan cuenta como nodo tipado. En una consulta tradicional está en nivel 2 y dentro de SourcePlan está en nivel 3. El límite de propiedades por objeto se calcula desde el esquema más amplio, actualmente 20, sin permitir propiedades desconocidas.

Se mantienen el rechazo de duplicados, Unicode inválido, números no finitos y anidamiento excesivo. La exportación sigue siendo determinista, UTF-8 y atómica. El presupuesto de JSON legible se comprueba antes de crear directorios o sustituir un archivo anterior.

### Separación entre intención y ejecución

PaginationPlan contiene únicamente el selector, el máximo y las posiciones. No contiene manifiestos, rutas HTML, proxies, cookies, credenciales, orígenes autorizados ni opciones de seguridad. Agregar cualquiera de esas propiedades al FIR produce IR03. Las entradas locales y autorizaciones pertenecen a la CLI o API.

La carga termina toda la validación antes de HTTP, lectura de HTML externo o escritura de resultados. Una URL y una paginación estáticamente válidas no autorizan un origen. Durante la ejecución se mantienen las restricciones de red y los presupuestos globales. La carga v4 sigue sin importar antlr4, src.compiler, src.generated, src.semantic o src.ir.plan_builder.

El vocabulario se valida por versión. NEXT y PAGINATE pueden seguir siendo alias en FIR v1, v2 y v3, donde no eran palabras reservadas. En v4 están reservadas. Recompilar esas fuentes exige respetar el lexer actual.

### Ejemplo completo compilado

El documento siguiente fue obtenido realmente con `compile_source` sobre esta consulta, sin realizar HTTP. Sus posiciones corresponden exactamente al texto mostrado.

```text
FETCH "https://example.com/catalogo"
PAGINATE NEXT "a.next" MAX 3
EACH "article"
EXTRACT { titulo: text FROM "h1" AS STRING }
EXPORT AS JSON TO "paginacion/titulos.json";
```

```json
{
  "ir_version": 4,
  "plan": {
    "node": "ExecutionPlan",
    "source_url": "https://example.com/catalogo",
    "each_selector": "article",
    "fields": [
      {
        "node": "FieldPlan",
        "alias": "titulo",
        "extractor_type": "text",
        "selector": "h1",
        "extractor_argument": null,
        "declared_type": "STRING",
        "line": 4,
        "column": 10
      }
    ],
    "filter_expression": null,
    "export_format": "JSON",
    "export_path": "paginacion/titulos.json",
    "derived_fields": [],
    "projection": null,
    "distinct": false,
    "order_by": [],
    "limit": null,
    "offset": 0,
    "sources": [],
    "base_source": null,
    "joins": [],
    "group_by": [],
    "aggregates": [],
    "having_expression": null,
    "pagination": {
      "node": "PaginationPlan",
      "next_selector": "a.next",
      "max_pages": 3,
      "line": 2,
      "column": 0
    }
  }
}
```

### Pruebas de la ampliación

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_ir_v4.py tests/test_pagination_frontend.py -q
```

La cobertura comprueba selección mínima, conservación de versiones, paginación anidada, tipos JSON, configuración S20, propiedades exactas, protección de archivos anteriores y carga en un proceso que bloquea las importaciones del compilador. La equivalencia de ejecución y las estadísticas reales se registran en la validación de la Fase 4.
