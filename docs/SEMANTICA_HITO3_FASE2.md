# Semántica de Fetchuccini en la Fase 2

El compilador conserva S01–S08 y agrega S09, S10, S18 y S19. Un diagnóstico del código fuente incluye fase `semantic`, código, línea y columna. Las reglas se comprueban antes de HTTP o escritura. El cargador de FIR comunica violaciones equivalentes mediante IR04, con la ruta estructural y el código Sxx cuando corresponde.

| Código | Regla | Ejemplo o caso asociado | Resultado esperado |
| --- | --- | --- | --- |
| S01 | Los alias de EXTRACT son únicos. | `tests/invalid/S01_alias_duplicado.wf` repite un campo. | Rechaza la declaración duplicada. |
| S02 | Una referencia debe existir en el ámbito de procesamiento. | `tests/invalid/S02_campo_no_declarado.wf` y `DERIVE { a: futuro, futuro: 1 }`. | Identifica el campo que todavía no existe. Aplica a DERIVE, WHERE y SELECT. |
| S03 | FETCH requiere una URL HTTP/S válida. | `tests/invalid/S03_url_invalida.wf`. | Rechaza la URL en compilación. La autorización de red se comprueba al ejecutar. |
| S04 | EACH y los campos requieren un selector CSS válido. | `tests/invalid/S04_selector_invalido.wf`. | Rechaza el selector. Un CSS válido sin coincidencias produce ausencia. |
| S05 | El patrón regex debe compilar. | `tests/invalid/S05_regex_invalida.wf`. | Rechaza la expresión regular. |
| S06 | El nombre de atributo debe ser no vacío después de quitar espacios externos. | `tests/invalid/S06_atributo_vacio.wf`. | Rechaza `attr("")`. |
| S07 | EXPORT requiere una ruta relativa segura con extensión compatible. | `tests/invalid/S07_extension_incompatible.wf`. | Rechaza el destino y conserva la salida existente. |
| S08 | Los operandos de un predicado deben ser compatibles. | `tests/invalid/S08_tipos_incompatibles.wf` y `WHERE precio CONTAINS "10"` con precio NUMBER. | Rechaza comparación incompatible, CONTAINS numérico o IN con literales heterogéneos. |
| S09 | LIMIT y OFFSET son enteros decimales de 0 a 2 147 483 647. | `tests/invalid/S09_limite_invalido.wf` y `LIMIT 2.0`. | Rechaza el lexema del parámetro. OFFSET pertenece a LIMIT. |
| S10 | ORDER BY utiliza nombres finales, con criterios únicos y dirección válida. | `tests/invalid/S10_ordenamiento_invalido.wf`. | Rechaza una columna excluida, un nombre previo al renombramiento o un criterio repetido. |
| S18 | DERIVE agrega nombres únicos y SELECT genera encabezados únicos. | `tests/invalid/S18_alias_calculado_duplicado.wf` y `SELECT a AS dato, b AS dato`. | Señala el alias que se repite o intenta sobrescribir un campo. |
| S19 | Una función requiere aridad, tipos y argumentos estáticos válidos. | `tests/invalid/S19_funcion_invalida.wf`, `DIV(a, 0)` y `ROUND(a, 1.5)`. | Rechaza la llamada. Un nombre ajeno a la gramática falla en sintaxis. |

## Ámbitos

1. **Extracción** registra los campos EXTRACT con tipo, mecanismo y posición.
2. **Procesamiento** empieza con esos campos. Incorpora las definiciones DERIVE de izquierda a derecha, cada una después de analizar su expresión. Una referencia a sí misma o a una definición futura produce S02. WHERE y SELECT usan este ámbito.
3. **Salida** conserva el orden y los nombres de SELECT. Si se omite SELECT, incluye EXTRACT seguido de DERIVE. ORDER BY consulta este ámbito. Un campo puede proyectarse varias veces cuando sus nombres finales son distintos.

La tabla de símbolos del compilador mantiene los metadatos del campo, incluyendo su origen. El análisis compartido comprueba referencias e inferencia tanto para fuente como para FIR. Un nombre de salida no se vuelve un identificador de DERIVE o de WHERE.

## Tipos y expresiones

- Literal NUMBER y literal STRING conservan sus tipos. Una referencia hereda el tipo declarado o inferido del campo.
- DERIVE infiere cada resultado a partir del registro único de firmas. Por ejemplo, LENGTH devuelve NUMBER y TO_STRING devuelve STRING. COALESCE conserva el tipo explícito cuando todos los argumentos comparten ese tipo. La presencia de AUTO hace indeterminado el tipo final. Una mezcla explícita de STRING y NUMBER produce S19.
- AUTO puede contener texto extraído o un escalar calculado. Una operación numérica puede convertir su texto a un float finito. Una operación textual requiere texto efectivo.
- TO_NUMBER rechaza directamente un literal textual no convertible. DIV rechaza un cero literal. La precisión literal de ROUND debe ser un entero de 0 a 15. Las conversiones y resultados que dependen del registro se comprueban durante la ejecución.

## Filtros, columnas y ventanas

La precedencia es paréntesis, predicados, NOT, AND y OR. Las comparaciones e IN producen falso ante un valor ausente y CONTAINS exige cadenas presentes. IS NULL reconoce solo `None`. La cadena vacía y el cero siguen siendo valores presentes. NOT invierte el booleano producido. Por ejemplo, `NOT (precio > 10)` resulta verdadero para un precio ausente. Para excluirlo, se agrega `precio IS NOT NULL AND NOT (precio > 10)`.

WHERE antecede a SELECT. DISTINCT compara tuplas de columnas proyectadas, distingue NUMBER de STRING y conserva la primera aparición. ORDER BY ordena sobre esa proyección y conserva el orden de los empates. Los valores ausentes quedan al final en ambas direcciones. Una columna AUTO con números y cadenas presentes produce un error de ejecución al ordenar. Después del ordenamiento se omiten hasta OFFSET registros y se conserva un máximo de LIMIT. Un límite cero produce una salida válida vacía.

## Fuente, FIR y ejecución

La validación del esquema precede al análisis semántico de FIR. El cargador recalcula los tipos inferidos de DERIVE y compara cada uno con el tipo guardado. Aplica el vocabulario de identificadores correspondiente a v1 o v2. Toda referencia, función, destino, dirección y ventana debe satisfacer el contrato de su versión.

Un dato HTML no convertible, una precisión dinámica inválida, una división dinámica por cero o un resultado no finito producen un diagnóstico de ejecución. Las transformaciones adjuntan el campo, el índice del registro y la posición disponible. Los resultados se escriben al completar el procesamiento. [Especificación FIR](ESPECIFICACION_IR.md) · [Funciones](FUNCIONES_HITO3_FASE2.md).

