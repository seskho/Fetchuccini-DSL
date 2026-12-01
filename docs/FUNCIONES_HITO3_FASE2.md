# Funciones escalares de Fetchuccini: Hito 3, Fase 2

Las catorce funciones se utilizan en expresiones DERIVE, con llamadas anidadas. Los predicados WHERE consultan campos ya extraídos o calculados; no necesitan llamadas directas a funciones. No se añaden funciones de usuario, agregaciones ni aritmética infija.

## Catálogo y tipos

`src/builtins.py` define una sola tabla de firmas (`BUILTIN_FUNCTIONS`) con cantidad de argumentos, tipo requerido y retorno. El análisis estático y el runtime consultan esa tabla. Las implementaciones concretas están en `src/runtime/functions.py`; `src/runtime/expression_engine.py` resuelve identificadores, literales y llamadas. Los tipos admitidos son STRING, NUMBER y AUTO. No existe un tipo de campo BOOLEAN.

En la tabla, **T** significa STRING o AUTO cuyo valor efectivo sea textual. **N** significa NUMBER o AUTO convertible a número finito. Un STRING explícito requiere TO_NUMBER para usarse donde se pide N. **V** admite STRING, NUMBER o AUTO. Las firmas y reglas siguientes están implementadas y probadas en el runtime.

| Función | Sintaxis y argumentos | Cantidad | Tipos admitidos | Retorno | Ausencia | Errores posibles | Ejemplo válido |
| --- | --- | --- | --- | --- | --- | --- | --- |
| UPPER | `UPPER(texto)` | 1 | T | STRING | Propaga None | Aridad o valor no textual | `UPPER(titulo)` |
| LOWER | `LOWER(texto)` | 1 | T | STRING | Propaga None | Aridad o valor no textual | `LOWER(categoria)` |
| TRIM | `TRIM(texto)` | 1 | T | STRING | Propaga None | Aridad o valor no textual | `TRIM(nombre)` |
| LENGTH | `LENGTH(texto)` | 1 | T | NUMBER | Propaga None | Aridad o valor no textual | `LENGTH(titulo)` |
| REPLACE | `REPLACE(texto, búsqueda, reemplazo)` | 3 | T en todos | STRING | Propaga None | Aridad o valor no textual | `REPLACE(precio_textual, "£", "")` |
| CONCAT | `CONCAT(texto1, texto2, ...)` | 2 o más | T en todos | STRING | Propaga None | Aridad o valor no textual | `CONCAT(titulo, " - ", categoria)` |
| TO_NUMBER | `TO_NUMBER(valor)` | 1 | V convertible | NUMBER | Propaga None | Conversión inválida o no finita | `TO_NUMBER(REPLACE(precio_textual, "£", ""))` |
| TO_STRING | `TO_STRING(valor)` | 1 | V | STRING | Propaga None | Aridad o escalar no admitido | `TO_STRING(precio)` |
| ADD | `ADD(izquierdo, derecho)` | 2 | N en ambos | NUMBER | Propaga None | Tipo, conversión o resultado no finito | `ADD(precio, 10)` |
| SUB | `SUB(izquierdo, derecho)` | 2 | N en ambos | NUMBER | Propaga None | Tipo, conversión o resultado no finito | `SUB(precio, 5)` |
| MUL | `MUL(izquierdo, derecho)` | 2 | N en ambos | NUMBER | Propaga None | Tipo, conversión o resultado no finito | `MUL(precio, 0.90)` |
| DIV | `DIV(dividendo, divisor)` | 2 | N en ambos | NUMBER | Propaga None | Tipo, conversión, cero o resultado no finito | `DIV(precio, 2)` |
| ROUND | `ROUND(número[, precisión])` | 1 o 2 | N; precisión entera de 0 a 15 | NUMBER | Propaga None | Tipo, conversión o precisión inválida | `ROUND(MUL(precio, 0.90), 2)` |
| COALESCE | `COALESCE(valor1, valor2, ...)` | 2 o más | V con tipos conocidos compatibles | Tipo común conocido o AUTO | Primer valor distinto de None | Aridad o mezcla explícita STRING/NUMBER | `COALESCE(enlace, "Sin enlace")` |

La cantidad de argumentos y los tipos conocidos se comprueban antes de ejecutar HTTP. Una función desconocida en el FIR se rechaza durante su validación. Un nombre desconocido en el código fuente puede rechazarse por sintaxis.

## Texto y Unicode

UPPER y LOWER aplican la conversión Unicode de Python; distinguen letras con tilde y otros alfabetos, sin depender de la configuración regional del equipo. TRIM elimina los espacios externos reconocidos por `str.strip`, conservando los espacios internos. LENGTH devuelve el número de puntos de código Unicode (`len` de Python), convertido a float: no cuenta bytes ni pretende contar grupos visuales de caracteres.

REPLACE usa sustitución literal (`str.replace`), sin regex. CONCAT conserva el orden de sus argumentos y no añade separadores. No convierte números implícitamente:

```text
DERIVE {
    titulo_normalizado: UPPER(TRIM(titulo)),
    etiqueta: CONCAT("Precio: ", TO_STRING(precio))
}
```

Un valor AUTO efectivo de tipo numérico no se admite directamente en una función textual. Debe convertirse mediante TO_STRING. La cadena vacía sigue siendo un valor válido: `LENGTH("")` devuelve `0.0` y `CONCAT("", "")` devuelve `""`.

## Conversión numérica y textual

TO_NUMBER y las operaciones numéricas reutilizan `finite_number` mediante el adaptador de errores `runtime.type_conversion.to_number`. La representación NUMBER es float finito; se rechazan NaN, Infinity y desbordamientos. Se utiliza la conversión de Python, sin interpretar signos monetarios ni separadores regionales de miles. Por ejemplo, `" 12.50 "` es convertible, mientras que `"£12.50"` requiere limpiar primero el símbolo y `"12,50"` no se interpreta como un decimal local.

AUTO conserva su comportamiento previo: un dato extraído sin anotación permanece textual hasta que una operación requiera convertirlo. La conversión para una función no modifica el campo original. Un AUTO calculado por COALESCE puede contener un número real o una cadena, según el argumento seleccionado. Esto puede exigir una conversión explícita posterior; ORDER BY rechaza una columna AUTO con tipos efectivos incompatibles.

TO_STRING utiliza `str` sobre el escalar admitido, con una representación independiente de la configuración regional. Un float `10.0` se convierte en `"10.0"`; un número grande puede usar notación exponencial. None se conserva como ausencia, sin producir la cadena `"None"`.

## Aritmética y redondeo

ADD, SUB, MUL y DIV convierten los argumentos numéricos admitidos y comprueban que el resultado sea finito. DIV rechaza divisor cero, incluido `-0.0`. Un divisor literal cero produce S19 durante la validación estática; si proviene de HTML, se genera un error controlado de ejecución con el campo, índice de registro y posición disponibles.

ROUND usa `round` de Python. La precisión predeterminada es cero y, si se indica, debe convertirse a un entero entre 0 y 15. Puede provenir de un campo o de una expresión numérica. Los casos conocidos por un literal directo se comprueban estáticamente; los casos dependientes de los datos se comprueban durante ejecución. No se promete plegado general de expresiones constantes.

La política de redondeo de Python usa el valor representable más cercano y resuelve empates hacia el par. Los floats tienen representación binaria, de modo que `ROUND(2.5)` devuelve `2.0` y `ROUND(2.675, 2)` devuelve `2.67`. No se ofrece precisión decimal financiera exacta.

## Ausencia y orden de evaluación

Las funciones ordinarias evalúan **todos sus argumentos de izquierda a derecha** y después propagan None si alguno está ausente. Una conversión o función anidada posterior todavía puede fallar aunque un argumento anterior sea None. La ausencia tampoco oculta una incompatibilidad de tipos conocida por el compilador.

COALESCE es la única función con evaluación diferida: recorre los argumentos de izquierda a derecha y se detiene en el primer valor distinto de None. No evalúa los argumentos posteriores. Cero y cadena vacía detienen la evaluación; si todos los argumentos están ausentes, devuelve None.

```text
DERIVE {
    enlace_final: COALESCE(enlace, "Sin enlace"),
    precio_final: COALESCE(precio, 0)
}
```

No se mezclan STRING y NUMBER explícitos en COALESCE. Si todos los tipos son conocidos y compatibles, conserva su tipo común. Si interviene AUTO y no se conoce el tipo final, se infiere AUTO. COALESCE selecciona valores sin convertir entre cadenas y números.

Las referencias internas a None de este documento describen valores de ejecución. No existe un literal None o NULL utilizable como argumento general del lenguaje; NULL pertenece a los predicados IS NULL e IS NOT NULL.

## Diagnósticos y comprobación

Los errores estáticos de funciones utilizan S19; las referencias no disponibles utilizan S02. El validador FIR informa IR04 con la regla semántica correspondiente. El runtime utiliza R02 para conversiones o resultados numéricos inválidos y R05 para errores de funciones o DERIVE, conservando función/campo, registro y posición disponibles. Los índices de registros comienzan en uno. Un fallo durante DERIVE impide exportar y conserva un archivo anterior válido.

Las pruebas de `tests/test_functions.py` verifican las catorce funciones, aridad, tipos, Unicode, vacíos, None, cero, conversión dinámica, desbordamiento, precisión dinámica, funciones anidadas, COALESCE diferido y evaluación ordinaria completa. `tests/test_processing_runtime.py` comprueba su integración con WHERE, proyección, DISTINCT, ordenamiento y límites.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_functions.py tests/test_processing_runtime.py -q
```

No se implementan funciones de agregación ni extensiones previstas para las fases siguientes.
