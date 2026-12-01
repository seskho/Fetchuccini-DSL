# Fuentes y uniones: Hito 3, Fase 3

## Modalidades de consulta

Las consultas tradicionales conservan FETCH, EACH opcional y EXTRACT como fuente única. La nueva modalidad declara entre una y dieciséis fuentes SOURCE antes de FROM. No se combinan ambas modalidades en un plan.

```text
SOURCE productos {
    FETCH "https://example.com/productos"
    EACH ".producto"
    EXTRACT {
        codigo: text FROM ".codigo" AS STRING,
        nombre: text FROM ".nombre" AS STRING
    }
}

SOURCE inventario {
    FETCH "https://example.com/inventario"
    EACH ".item"
    EXTRACT {
        codigo: text FROM ".codigo" AS STRING,
        stock: text FROM ".stock" AS NUMBER
    }
}

FROM productos
LEFT JOIN inventario ON productos.codigo == inventario.codigo
SELECT productos.nombre AS nombre, inventario.stock AS stock
EXPORT AS JSON TO "resumen/stock.json";
```

Las URL del ejemplo son ilustrativas. Estos documentos se ejecutan con HTML local; no se autoriza un nuevo origen HTTP mediante SOURCE. Las restricciones de Books to Scrape y del cliente HTTP permanecen vigentes.

Cada fuente tiene sus propios campos y selectores. Sus alias deben ser únicos dentro del bloque, pero otras fuentes pueden utilizar los mismos alias. SOURCE no contiene JOIN, DERIVE, EXPORT ni fuentes anidadas. FROM selecciona una fuente declarada como tabla inicial. Todas las fuentes deben incorporarse exactamente una vez, mediante FROM o como destino de JOIN.

Una fuente es una declaración de extracción, no una URL única. Dos fuentes pueden consultar la misma URL con campos o selectores diferentes; el motor las obtiene y extrae independientemente.

## Referencias y esquema de registros

Los registros de fuentes nombradas utilizan claves canónicas:

```json
{
  "productos.codigo": "P01",
  "productos.nombre": "Libro",
  "inventario.codigo": "P01",
  "inventario.stock": 2.0
}
```

`productos.codigo` se resuelve exclusivamente contra esa fuente. Un nombre simple, como `nombre`, se admite si existe una única coincidencia disponible. `codigo` es ambiguo en este ejemplo y produce S13. No se escoge la primera coincidencia arbitrariamente.

`src/scope_resolution.py` comparte la resolución entre el análisis y el runtime. El esquema de procesamiento conserva primero las columnas de FROM, continúa con las fuentes en orden de JOIN y agrega los campos DERIVE. La resolución usa el ámbito disponible en cada etapa. Una fuente todavía no incorporada no puede utilizarse como lado acumulado de una unión.

DERIVE continúa usando alias simples y definiciones sucesivas. No puede sobrescribir un alias calculado ni coincidir con el nombre simple de un campo de las fuentes disponibles. Puede transformar valores cualificados:

```text
DERIVE {
    stock_final: COALESCE(inventario.stock, 0),
    valor: MUL(productos.precio, stock_final)
}
```

Si SELECT no aparece y tampoco hay agrupación, se exportan los nombres cualificados completos, seguidos de DERIVE. Una referencia cualificada seleccionada sin AS recibe su nombre simple como salida. Si esto produce nombres finales repetidos, se requiere AS y se informa S18.

Después de GROUP BY o AGGREGATE, el esquema contiene únicamente las claves agrupadas y los alias de agregación. Los campos individuales dejan de estar disponibles para HAVING, SELECT y ORDER BY. Los esquemas se calculan desde el plan, incluso cuando no hay filas.

## INNER JOIN y LEFT JOIN

JOIN e INNER JOIN representan la misma unión interna. Se permiten claves cualificadas relacionadas mediante `==`, con una referencia del conjunto acumulado y otra de la fuente nueva. La orientación textual puede invertirse:

```text
JOIN inventario ON productos.codigo == inventario.codigo
JOIN inventario ON inventario.codigo == productos.codigo
```

Los ejemplos son alternativas equivalentes, no dos uniones consecutivas válidas a la misma fuente. No se admiten self-join, referencias a dos fuentes ya incorporadas, desigualdades, literales como claves ni condiciones compuestas. Estas violaciones se detectan mediante S14 cuando la sintaxis permite representarlas.

Una unión interna conserva exclusivamente las coincidencias. LEFT JOIN también conserva las filas izquierdas sin coincidencia y agrega **todos** los campos del esquema derecho con None. El esquema derecho proviene de SourcePlan, sin depender de su primera fila. Por ello, LEFT JOIN funciona si la tabla derecha está vacía.

La igualdad de JOIN es tipada:

| Clave izquierda | Clave derecha | Coincidencia |
| --- | --- | --- |
| STRING `"10"` | STRING `"10"` | Sí |
| NUMBER `10` | NUMBER `10.0` | Sí |
| STRING `"10"` | NUMBER `10` | No |
| Cadena vacía | Cadena vacía | Sí |
| None | None | No |

STRING y NUMBER explícitos incompatibles se rechazan semánticamente mediante S14. AUTO difiere la decisión al valor efectivo, sin convertir cadenas numéricas automáticamente. Esta política difiere de algunas comparaciones WHERE con AUTO. Para unir numéricamente, ambos campos pueden declararse AS NUMBER en EXTRACT.

Los duplicados generan todas las combinaciones. Dos filas izquierdas y tres filas derechas con una misma clave producen seis filas. DISTINCT es una operación posterior e independiente.

## Algoritmo y recursos

`src/runtime/join_engine.py` implementa hash join:

1. Normaliza la orientación de las claves cualificadas.
2. Construye un índice sobre las claves derechas, conservando cada fila y su orden.
3. Recorre las filas izquierdas en su orden original.
4. Recupera el bloque de coincidencias de cada clave.
5. Comprueba el presupuesto de filas antes de materializar ese bloque.
6. Construye todas las combinaciones o la fila LEFT con campos ausentes.

Con anchura de registro fija, el coste esperado es O(n + m + k), donde k es el número de combinaciones generadas. El índice requiere espacio O(m) y el resultado materializado O(k). Copiar filas también depende de su número de columnas. No se afirma tiempo lineal independiente del resultado.

El límite operativo compartido es **100 000 registros intermedios**. La extracción de cada fuente nombrada comprueba el número de contextos antes de construir sus registros, y cada JOIN comprueba el límite de sus entradas y resultado. Un exceso produce R07 y no exporta resultados parciales. Este control limita filas, pero no garantiza por sí solo un consumo de memoria seguro: el DOM, la anchura de registros, las cadenas y otros recursos también consumen memoria.

El orden es determinista: primero se conserva el orden izquierdo y, dentro de cada fila, el orden original de las coincidencias derechas. Las uniones encadenadas se ejecutan en el orden declarado. Sus claves acumuladas pueden pertenecer a cualquier fuente previamente incorporada.

## Motor de fuentes y HTML local

`src/runtime/source_engine.py` separa obtención y extracción del procesamiento posterior. Reutiliza `extract_records` para cada fuente y cualifica las claves al construir sus tablas. El mismo cliente HTTP conserva sus controles de origen, DNS, IP efectiva, redirecciones, tamaño, tiempo y TLS.

La API admite contenido HTML ya leído:

```python
execute_plan(plan, source_html={
    "productos": contenido_productos,
    "inventario": contenido_inventario,
})
```

El mapa debe cubrir exactamente todas las fuentes, aunque una tenga un documento vacío. No se hace una petición de respaldo cuando falta una asociación. El runtime acepta texto o bytes HTML; no interpreta una cadena como una ruta ni abre archivos indicados por el FIR. La CLI lee las rutas expresamente proporcionadas por el usuario.

```powershell
.\.venv\Scripts\python.exe -m src.cli execute examples/join_local.wf `
  --source-html productos=tests/fixtures/productos_join.html `
  --source-html inventario=tests/fixtures/inventario_join.html

.\.venv\Scripts\python.exe -m src.cli execute examples/left_join_local.wf `
  --source-html productos=tests/fixtures/productos_join.html `
  --source-html inventario=tests/fixtures/inventario_join.html
```

`--html` mantiene su uso en consultas tradicionales y no se combina con `--source-html`. La CLI comprueba además las colisiones entre entradas HTML, FIR y EXPORT. Los fallos de asociación o fuente se rechazan antes de HTTP o escritura.

## Estadísticas y errores

ExecutionResult conserva los atributos históricos. `found_count` representa las filas posteriores a JOIN y anteriores a WHERE; en una consulta tradicional mantiene su significado anterior. `source_counts` registra cada fuente; la fuente tradicional se identifica como `FETCH`. `total_extracted_count` suma esas cantidades y `base_count` cuenta la fuente inicial.

Cada elemento de `join_counts` es un JoinStatistics con `source_name`, `join_type`, `left_count`, `right_count`, `matched_left_count`, `unmatched_left_count` y `result_count`. Las coincidencias se cuentan por filas izquierdas, aunque una produzca varias combinaciones. `joined_count` representa el resultado de todas las uniones.

Los descartados por WHERE se calculan como `joined_count - filtered_count`, nunca restando a la suma de fuentes. `grouped_count`, `having_count` y `having_discarded_count` distinguen el procesamiento agrupado. Los conteos de proyección, DISTINCT, ventana y exportación conservan las reglas de la Fase 2.

R07 informa fallos controlados de fuentes, uniones o presupuesto. R08 corresponde a agrupación y agregación. Los errores conservan fuente, campo, función, registro, grupo y posición cuando esa información está disponible. Las conversiones de extracción conservan sus códigos anteriores y añaden el contexto de fuente.

## Validación reproducible

`tests/test_relational_runtime.py` verifica uniones internas y LEFT, orientación inversa, duplicados, nulos, igualdad tipada, presupuesto, tres fuentes, asociaciones locales, esquema vacío, resolución de referencias y el flujo completo hasta JSON/CSV y HAVING. La prueba integral calcula independientemente los grupos A y B del catálogo controlado: A tiene tres filas, cinco unidades y valor 50; B tiene dos filas, cinco unidades y valor 200.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_relational_runtime.py -q
```

Las pruebas no realizan conexiones externas. La ejecución HTTP real se mantiene separada. No se implementan paginación, nuevos orígenes desde CLI ni extensiones de JOIN fuera del alcance de esta fase.
