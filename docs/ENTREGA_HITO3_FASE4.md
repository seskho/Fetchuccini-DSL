# Guía de evidencias del Hito 3, Fase 4

Ejecutar desde la raíz de `webfetch` en PowerShell. Los comandos escriben artefactos bajo `outputs/`. Las integraciones marcadas `integration` requieren conectividad y están sujetas a la política del sitio. Para los resultados observados y sus límites, consultar [Validación de la Fase 4](VALIDACION_HITO3_FASE4.md).

```powershell
$pyFetch = '.\.venv\Scripts\python.exe'
$catalogo = 'tests/fixtures/pagination/manifest.json'
$relacional = 'tests/fixtures/pagination_relational/manifest.json'
```

## Análisis de la consulta

| Evidencia | Abrir | Comando | Esperado | Elemento a capturar y requisito |
| --- | --- | --- | --- | --- |
| 1. Tokens | `examples/books_pagination.wf` | `& $pyFetch -m src.cli validate examples/books_pagination.wf --tokens` | `KW_PAGINATE`, `KW_NEXT`, `KW_MAX` y consulta válida. | Línea de la cláusula y tokens con posición. Análisis léxico y reutilización de MAX. |
| 2. Consulta paginada válida | `examples/books_pagination.wf` | `& $pyFetch -m src.cli validate examples/books_pagination.wf` | `[OK] Consulta válida`, salida 0. | Consulta y mensaje de compilación. Integración sintáctica y semántica. |
| 3. S20 | `tests/invalid/S20_paginacion_invalida.wf` | `& $pyFetch -m src.cli validate tests/invalid/S20_paginacion_invalida.wf` y `$LASTEXITCODE` | S20, ubicación y salida 1. | Diagnóstico y código de salida. Validación estática previa a la navegación. |

## Navegación local y procesamiento acumulado

| Evidencia | Abrir | Comando | Esperado | Elemento a capturar y requisito |
| --- | --- | --- | --- | --- |
| 4. Varias páginas | `examples/pagination_local.wf` | `& $pyFetch -m src.cli execute examples/pagination_local.wf --pages-manifest $catalogo` | 3 páginas, 6 filas extraídas, 3 exportadas. | Resumen y `max_pages_reached`. Lectura y límite secuenciales. |
| 5. Resolución relativa | `tests/fixtures/pagination/page-1.html` | `& $pyFetch -m src.cli execute examples/pagination_local.wf --pages-manifest $catalogo --verbose` | `page-2.html` se resuelve en el mismo directorio de la URL efectiva. | `href` de la primera página, URL efectiva y URL solicitada siguiente. Resolución según el documento. |
| 6. Detección de ciclos | `tests/test_pagination.py` | `& $pyFetch -m pytest -q -v tests/test_pagination.py -k cycle` | Pruebas de ciclo aprobadas y motivo `cycle_detected`. | Enlaces de vuelta y aserción del motivo en la prueba, junto al estado `PASSED`. |
| 7. Estadísticas por página | `examples/pagination_local.wf` | `& $pyFetch -m src.cli execute examples/pagination_local.wf --pages-manifest $catalogo --verbose` | 2 registros en cada página, bytes por documento y 0 intentos HTTP. | Las tres líneas de página y el total. Trazabilidad de obtención y extracción. |
| 8. Agrupaciones entre páginas | `examples/pagination_statistics_local.wf` | `& $pyFetch -m src.cli execute examples/pagination_statistics_local.wf --pages-manifest $catalogo` | Dos grupos con cantidades 3 y sumas 45 y 95. | `outputs/paginacion/estadisticas.json`. Agregación global. |
| 9. Múltiples SOURCE | `examples/pagination_relational.wf` | `& $pyFetch -m src.cli execute examples/pagination_relational.wf --pages-manifest $relacional --verbose` | Dos páginas por cada fuente, 4 productos y 5 entradas de inventario. | Dos bloques de navegación, motivos independientes y 0 HTTP. Ámbito de paginación por fuente. |
| 10. JOIN y AGGREGATE | `examples/pagination_relational.wf` | `& $pyFetch -m src.cli execute examples/pagination_relational.wf --pages-manifest $relacional` | 5 filas de LEFT JOIN, 1 producto sin coincidencia, 2 grupos. | Estadísticas del JOIN y salida JSON. Uniones y agregaciones sobre las filas acumuladas. |

## FIR y archivos

| Evidencia | Abrir | Comando | Esperado | Elemento a capturar y requisito |
| --- | --- | --- | --- | --- |
| 11. FIR v4 | `examples/pagination_relational.wf` | `& $pyFetch -m src.cli compile examples/pagination_relational.wf` | `outputs/compiled/pagination_relational.fir.json`, versión 4. | `ir_version` y `PaginationPlan` en cada `SourcePlan`. Generación de código intermedio. |
| 12. Ejecución independiente | `tests/test_ir_execution.py` | `& $pyFetch -m pytest -v tests/test_ir_execution.py -k fir-v4` | Prueba exitosa en otro proceso sin `.wf`, ANTLR ni red. | La guarda de imports, la retirada del original y el estado `PASSED`. Independencia del runtime. |
| 13. Manifiesto HTML | `tests/fixtures/pagination_relational/manifest.json` | `Get-Content -Encoding UTF8 $relacional` | Versión 1 y cuatro asociaciones con rutas relativas. | El mapa y estructura de carpetas. Proveedor reproducible y externo al FIR. |
| 14. Resultado JSON | `outputs/paginacion/resumen.json` | `& $pyFetch -m src.cli run outputs/compiled/pagination_relational.fir.json --pages-manifest $relacional` y `Get-Content -Encoding UTF8 outputs/paginacion/resumen.json` | Grupo B con 2 filas, stock 5, valor 200. Grupo A con 3 filas, stock 5, valor 50. | Contenido JSON en orden y resumen de `run`. Equivalencia con la ejecución directa. |
| 15. Resultado CSV | `outputs/paginacion/catalogo.csv` | `& $pyFetch -m src.cli execute examples/pagination_local.wf --pages-manifest $catalogo` y `Get-Content -Encoding UTF8 outputs/paginacion/catalogo.csv` | Encabezados `codigo,nombre,precio` y precios 15, 20, 25. | Encabezados y tres filas. Filtrado, orden global y LIMIT. |

## Acceso externo y validación

| Evidencia | Abrir | Comando | Esperado | Elemento a capturar y requisito |
| --- | --- | --- | --- | --- |
| 16. Rechazo por origen | `examples/quotes_pagination.wf` | `& $pyFetch -m src.cli execute examples/quotes_pagination.wf` | R01 antes de peticiones HTTP. | Diagnóstico con el origen y salida 1. Lista de orígenes exactos. |
| 17. Autorización explícita | `examples/quotes_pagination.wf` | `& $pyFetch -m src.cli execute examples/quotes_pagination.wf --allow-origin https://quotes.toscrape.com` | El origen supera la autorización. La consulta queda sujeta a robots, DNS y disponibilidad. | Comando con la opción y resultado real. Separación entre autorización y política de acceso. |
| 18. Books real | `examples/books_pagination.wf` | `& $pyFetch -m src.cli execute examples/books_pagination.wf` | Hasta 3 páginas y hasta 10 filas, si el acceso está disponible. | Estadísticas reales y CSV, o diagnóstico del bloqueo. Navegación responsable y orden global. |
| 19. Quotes real | `examples/quotes_pagination.wf` | `& $pyFetch -m pytest -q -rs -s -m integration --run-live tests/test_pagination_live.py -k quotes` | Prueba de varias páginas y agrupación si el origen es accesible. | Conteos observados y resultado o motivo de bloqueo. Verificación con los HTML observados. |
| 20. Suite automática | `tests/` | `& $pyFetch -m pytest -q` | Suite local sin red y seis integraciones externas excluidas. | Resumen de pytest. Regresión local y nuevas capacidades. |

## Resultados observados el 1 de diciembre de 2026

1. `KW_PAGINATE` en 2:0, `KW_NEXT` en 2:9 y `KW_MAX` en 2:26.
2. Validación de Books paginado aprobada con salida 0.
3. S20 en línea 2, columna 30 y salida 1.
4. Catálogo con tres páginas, seis extraídos, cinco conservados y tres exportados. Motivo `max_pages_reached`.
5. El enlace `page-2.html` de la primera página condujo a `https://example.com/catalogo/page-2.html` desde la URL efectiva `/catalogo/page-1.html`.
6. Cuatro casos seleccionados de ciclo aprobados. Los recorridos terminaron con `cycle_detected` tras procesar solo documentos únicos.
7. Dos registros en cada una de las tres páginas del catálogo. Tamaños de 622, 653 y 633 bytes. Cero intentos HTTP.
8. A produjo 3 registros, suma 45 y promedio 15. B produjo 3 registros, suma 95 y promedio 31.666666666666668.
9. `productos` procesó dos páginas y extrajo cuatro registros. `inventario` procesó dos páginas y extrajo cinco. Motivos `no_next_link` y `max_pages_reached`, respectivamente.
10. `LEFT JOIN` produjo cinco filas con tres productos de izquierda coincidentes y uno sin coincidencia. HAVING conservó los dos grupos.
11. `compile` generó `outputs/compiled/pagination_relational.fir.json` con FIR v4 y la paginación de ambas fuentes.
12. El caso aislado `fir-v4` pasó. El subproceso procesó cuatro páginas y exportó dos filas tras JOIN y agregación con cero intentos HTTP.
13. El manifiesto relacional tiene `manifest_version` 1 y cuatro asociaciones a HTML bajo `productos/` e `inventario/`.
14. `resumen.json` se exportó en orden B, A con cantidades 2, 3, stocks totales 5, 5 y valores totales 200, 50. El SHA-256 coincidió con el camino directo.
15. `catalogo.csv` contiene columnas `codigo,nombre,precio` y filas P05, P02 y P06 en ese orden.
16. Quotes sin autorización devolvió R01 y salida 1. La prueba midió cero intentos HTTP.
17. Quotes con autorización devolvió salida 0 y generó `outputs/paginacion/autores.json`.
18. Books real extrajo 60 registros de tres páginas con cuatro intentos HTTP. Conservó 36 y exportó 10 al CSV.
19. Quotes real extrajo 30 registros de tres páginas con cuatro intentos HTTP. Exportó 20 grupos. La integración comparó el JSON con los autores y longitudes de los HTML recuperados.
20. La suite normal aprobó 1509 casos y excluyó 6 externos. La ejecución externa independiente aprobó sus 6 casos.
