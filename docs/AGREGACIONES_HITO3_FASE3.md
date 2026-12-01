# Agrupación y agregaciones de Fetchuccini

GROUP BY forma grupos usando los campos que quedaron disponibles tras DERIVE y WHERE. Puede incluir varias claves, referencias cualificadas y nombres finales con AS. Cada referencia resuelta y cada nombre final deben ser únicos. Las claves comparan la tupla completa de valores tipados. El texto `"10"` y el número `10` son claves distintas, `10` y `10.0` son equivalentes y `None` es una clave válida. El orden inicial de los grupos es el de su primera aparición.

Las funciones escalares de DERIVE calculan un valor por fila. Las agregaciones reducen las filas de un grupo a un valor. Se declaran en AGGREGATE y reciben un campo del ámbito previo o el asterisco de COUNT. Si el argumento requiere una transformación, se declara primero un campo con DERIVE.

| Firma | Entrada | Retorno | Política de ausencia y errores |
| --- | --- | --- | --- |
| `COUNT(*)` | Filas completas | NUMBER, como entero | Incluye todas las filas y devuelve cero sobre entrada vacía. El asterisco se reserva a COUNT. |
| `COUNT(campo)` | Cualquier campo | NUMBER, como entero | Cuenta valores presentes, incluidos el cero y la cadena vacía. |
| `SUM(campo)` | NUMBER o AUTO convertible | NUMBER | Ignora ausencias. Devuelve `None` si no quedan valores. Rechaza STRING explícito, datos no convertibles y resultados no finitos. |
| `AVG(campo)` | NUMBER o AUTO convertible | NUMBER | Divide por el número de presentes. Devuelve `None` si no quedan valores. Aplica las mismas restricciones que SUM. |
| `MIN(campo)` | NUMBER, STRING o AUTO | Tipo del campo | Menor valor presente. Rechaza mezclas de tipos efectivos en AUTO. |
| `MAX(campo)` | NUMBER, STRING o AUTO | Tipo del campo | Mayor valor presente. Rechaza mezclas de tipos efectivos en AUTO. |

```text
GROUP BY productos.categoria AS categoria
AGGREGATE {
    filas: COUNT(*),
    con_stock: COUNT(inventario.stock),
    total: SUM(stock_final),
    medio: AVG(stock_final),
    primero: MIN(productos.nombre),
    ultimo: MAX(productos.nombre)
}
HAVING filas >= 2
```

Los alias de agregación deben ser únicos y diferentes a los nombres finales de las claves. Las agregaciones solo pueden consultar el esquema anterior al agrupamiento. Luego, HAVING y SELECT ven únicamente las claves agrupadas y los alias calculados. ORDER BY consulta los nombres finales de SELECT o el esquema agrupado si no se proyecta.

## Grupos sin filas y valores ausentes

- GROUP BY sobre una entrada vacía produce cero grupos. Sin AGGREGATE, cada grupo conserva únicamente sus claves.
- AGGREGATE sin GROUP BY produce un grupo global, aun con cero registros. En ese caso COUNT devuelve `0` y SUM, AVG, MIN y MAX devuelven `None`.
- En un grupo con todos los valores ausentes para cierto campo, COUNT del campo devuelve cero y COUNT de todas las filas conserva la cardinalidad.
- HAVING se ejecuta después del cálculo. El mismo motor de predicados de WHERE comprueba `None` y aplica cortocircuito con el esquema agrupado.

SUM usa `math.fsum` sobre números finitos. AVG intenta sumar para dividir por la cantidad de presentes y puede normalizar los operandos antes de sumar si se desborda el total intermedio. Las operaciones usan float y están sujetas a representación binaria. MIN y MAX usan orden numérico o lexicográfico según el tipo y no convierten texto numérico. Los errores dependientes de los datos usan R08 e incluyen función, grupo, campo y posición cuando están disponibles.

[Ejemplo global](../examples/aggregate_global.wf) · [Ejemplo con HAVING](../examples/having_local.wf) · [Pruebas del motor relacional](../tests/test_relational_runtime.py).

