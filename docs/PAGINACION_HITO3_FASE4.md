# Paginación y páginas locales — Hito 3, Fase 4

## Construcción y alcance

```text
FETCH "https://example.com/catalogo/page-1.html"
PAGINATE NEXT ".next a" MAX 3
EACH ".producto"
EXTRACT {
    codigo: text FROM ".codigo" AS STRING,
    precio: text FROM ".precio" AS NUMBER
}
EXPORT AS JSON TO "paginacion/datos.json";
```

PAGINATE aparece inmediatamente después de FETCH y antes de EACH o EXTRACT. Es opcional y solo puede aparecer una vez por fuente. Dentro de SOURCE, cada bloque puede definir su propia paginación. La ausencia de la cláusula conserva la obtención de un documento por fuente.

MAX incluye la página inicial. Debe escribirse como entero decimal positivo entre 1 y 20. No se admiten 0, negativos, decimales como 2.0 ni booleanos en FIR. NEXT exige un selector CSS válido y no vacío. La configuración inválida produce S20 antes de ejecutar. Los selectores EACH y EXTRACT conservan S04.

La construcción se representa mediante PaginationPlan con `next_selector`, `max_pages`, `line` y `column`. La consulta tradicional guarda su configuración en ExecutionPlan. En modalidad SOURCE, cada SourcePlan guarda la suya y la raíz no define paginación tradicional simultánea. El uso de PAGINATE requiere FIR v4. Las consultas anteriores conservan sus versiones mínimas y sus esquemas históricos.

El alcance es navegación secuencial sobre HTML estático mediante enlaces. No se implementan patrones numéricos de URL, formularios, JavaScript, scroll infinito ni rastreo general de enlaces.

## Recorrido de documentos

`src/runtime/pagination.py` expone PaginationTraversal. Recibe URL inicial, PaginationPlan o None, proveedor, presupuesto compartido y nombre de fuente. Produce PageDocument uno a uno y conserva `pages_processed`, `stop_reason`, `requested_urls` y `processed_urls`.

El recorrido aplica este orden:

1. Validar la configuración y la identidad de la URL inicial.
2. Comprobar presupuesto antes de solicitar un destino nuevo.
3. Obtener PageDocument y validar su URL efectiva.
4. Fijar el origen efectivo de la primera página paginada.
5. Detectar si la URL efectiva ya fue procesada.
6. Contabilizar y entregar el documento único al motor de fuentes.
7. Finalizar si se alcanzó MAX.
8. Buscar el primer NEXT en el HTML completo.
9. Resolver el destino y repetir, o finalizar según el motivo correspondiente.

No se solicita una página adicional después de MAX. Con MAX 1 no se inspecciona NEXT para decidir si existen más páginas. Cada objeto de recorrido se usa una sola vez, evitando reiniciar accidentalmente una navegación y repetir solicitudes.

### Motivos de finalización normal

| Código | Significado |
| --- | --- |
| `single_page` | La fuente no declara PAGINATE. |
| `max_pages_reached` | Se procesó el máximo declarado, incluida la primera página. |
| `no_next_link` | El selector válido no encuentra otra coincidencia. |
| `cycle_detected` | Un destino o página efectiva ya había sido visitado. |

Un error no se presenta como un motivo de finalización normal. Alcanzar MAX no significa haber recorrido todo el sitio.

### Interpretación de NEXT

El selector se evalúa contra todo el documento y no solo dentro de EACH. Si hay varias coincidencias se utiliza la primera en orden documental. Esa coincidencia debe contener un href textual, no vacío y sin espacios o controles sin escapar.

La ausencia de coincidencia termina normalmente. Una coincidencia sin href, con href vacío o con un destino inválido produce R09. No se interpreta onclick ni se sustituye href por data-url. Una segunda coincidencia válida no compensa una primera coincidencia inválida.

Una página con cero registros puede contener NEXT y debe seguir navegándose. El recorrido no deduplica registros ni compara contenido HTML para decidir identidad. DISTINCT conserva esa responsabilidad después del procesamiento global.

## Resolución de URL y origen

Los enlaces relativos se resuelven con la URL efectiva, después de las redirecciones. Se admiten rutas relativas, rutas de directorio padre, rutas absolutas dentro del origen y cambios de consulta. No se interpreta base href.

Por ejemplo, si la petición inicial llega finalmente a `https://example.com/catalogo/index.html`, un enlace `page-2.html` apunta a `https://example.com/catalogo/page-2.html`, aunque la URL solicitada originalmente tuviera otra ruta.

La identidad usa las mismas reglas que el transporte de Requests. Normaliza esquema, hostname, puerto predeterminado y ruta vacía. Elimina fragmentos y conserva el orden de los parámetros de consulta. No elimina parámetros arbitrarios ni equipara documentos únicamente porque su contenido sea igual.

La primera descarga puede seguir redirecciones autorizadas. En navegación paginada no se admite degradar HTTPS a HTTP. A partir de la primera URL efectiva se fija un origen compuesto por esquema, hostname y puerto efectivo. Los NEXT y las redirecciones posteriores deben permanecer en ese origen, aunque otro origen esté autorizado para otra fuente.

El proveedor HTTP recibe `required_origin` y `forbid_downgrade` antes de realizar cada solicitud. Sus guardas se aplican también antes de seguir redirecciones. Las comprobaciones posteriores del recorrido verifican adicionalmente el contrato de los proveedores simulados. Un simulador que solo implemente fetch_document recibe una llamada posicional y debe proporcionar metadatos reales de la simulación. No se inventa la URL efectiva a partir de un cliente que solo devuelve una cadena HTML.

## Ciclos

Se mantienen identidades de destinos solicitados y de páginas efectivas procesadas. Un enlace hacia sí mismo, hacia una página anterior o hacia una variante equivalente por fragmento o puerto predeterminado termina sin repetir la solicitud conocida.

Una URL nueva puede redirigir a una página efectiva ya procesada. Esa descarga puede consumir peticiones y bytes, pero su HTML no se vuelve a extraer ni se contabiliza como otra página de datos. Un ciclo o exceso de redirecciones dentro del transporte sigue siendo un error de transporte, no `cycle_detected` del motor de páginas.

## Proveedores y contrato de PageDocument

PageDocument conserva URL solicitada, URL efectiva, HTML, bytes del cuerpo y cantidad de peticiones. El transporte mantiene compatibilidad con fetch(url), pero la navegación paginada requiere metadatos suficientes.

| Proveedor | Interfaz | Responsabilidad |
| --- | --- | --- |
| WebPageProvider | `fetch_page(url, required_origin=..., forbid_downgrade=...)` | Transporte seguro, robots, guardas previas y consumo HTTP/bytes. |
| ManifestPageProvider | La misma interfaz y alias fetch_document | Resolver exclusivamente archivos registrados y devolver cero peticiones HTTP. |
| Simulado explícito | fetch_page o fetch_document | Proporcionar PageDocument con URL efectiva y contadores válidos. |

El recorrido rechaza metadatos inválidos, booleanos usados como contadores, cifras negativas o documentos mayores de 5 MiB. También comprueba el tamaño efectivo del HTML UTF-8 de proveedores simulados para evitar que un contador falso eluda ese límite. La descarga web mantiene su límite de bytes reales y su detección de codificación.

## Manifiesto de páginas locales

`src/runtime/pages_manifest.py` expone `load_pages_manifest(path)`, que devuelve ManifestPageProvider. El formato exacto es:

```json
{
  "manifest_version": 1,
  "pages": {
    "https://example.com/catalogo/page-1.html": "page-1.html",
    "https://example.com/catalogo/page-2.html": "page-2.html"
  }
}
```

Las rutas son relativas al directorio resuelto del manifiesto. La estructura admite URL de varias fuentes. Puede contener fuentes paginadas y no paginadas, pero cada URL inicial necesaria debe estar registrada.

La carga comprueba el documento y todas sus asociaciones antes de ejecutar o emitir FIR mediante execute. `validate_initial_urls(urls)` verifica la cobertura de las fuentes requeridas. El proveedor expone `manifest_path`, `paths` para todos los HTML e `input_paths` para el conjunto de entradas. El workflow y la API utilizan esas rutas para impedir que FIR o EXPORT reemplacen un archivo de entrada.

En modo local no se realizan HTTP, DNS ni solicitudes robots. Una página ausente produce R11 y nunca activa una conexión como alternativa. El proveedor usa la identidad solicitada como URL efectiva, ya que el manifiesto no modela redirecciones. Las pruebas de redirección utilizan proveedores simulados adicionales.

### Validación y límites del manifiesto

| Elemento | Restricción |
| --- | --- |
| Archivo manifiesto | JSON UTF-8, con BOM opcional, hasta 1 MiB. |
| Envoltorio | Exactamente manifest_version y pages. Versión entera 1, sin booleanos. |
| Asociaciones | De 1 a 100 URL/HTML. |
| Identidades | URL HTTP(S) válidas y sin equivalencias normalizadas repetidas. |
| Archivos HTML | Regulares, UTF-8, hasta 5 MiB cada uno y dentro del directorio autorizado. |
| Rutas | Relativas, sin traversal, unidades, UNC, segmentos vacíos, controles ni nombres reservados. |
| JSON | Sin claves duplicadas, propiedades adicionales o constantes no admitidas. |

Se detectan enlaces simbólicos y junctions que salgan del directorio autorizado. Las rutas e identidades de archivos se exponen para comprobar también colisiones por enlaces duros. La lectura comprueba el tamaño declarado y limita los bytes efectivamente leídos si un archivo crece. El proveedor vuelve a resolver y validar el HTML al obtener cada página.

La verificación completa lee los HTML de forma secuencial, sin conservar de antemano todo su contenido en memoria. Las rutas con espacios internos y caracteres Unicode son válidas. Las comprobaciones de rutas no ofrecen una garantía absoluta frente a otro proceso que modifique hostilmente el sistema de archivos al mismo tiempo.

## Opciones CLI

Desde la raíz del repositorio:

```powershell
$pyFetch = ".\.venv\Scripts\python.exe"

& $pyFetch -m src.cli validate examples/pagination_local.wf
& $pyFetch -m src.cli compile examples/pagination_local.wf

& $pyFetch -m src.cli execute examples/pagination_local.wf `
  --pages-manifest tests/fixtures/pagination/manifest.json

& $pyFetch -m src.cli run outputs/compiled/pagination_local.fir.json `
  --pages-manifest tests/fixtures/pagination/manifest.json

& $pyFetch -m src.cli execute examples/pagination_statistics_local.wf `
  --pages-manifest tests/fixtures/pagination/manifest.json
```

--html, --source-html y --pages-manifest son mutuamente excluyentes. Las opciones históricas de un documento se conservan para consultas no paginadas. Una consulta con PAGINATE utiliza un manifiesto para ejecutarse completamente en local. No se mezclan implícitamente fuentes locales y remotas.

Los nuevos orígenes se autorizan explícitamente con --allow-origin en ejecución HTTP. Esa autorización no se almacena en FIR y se rechaza al combinarla con entradas exclusivamente locales. Los permisos nunca desactivan restricciones de puerto, DNS/IP efectiva, TLS o redirecciones.

## Presupuestos compartidos

NavigationBudget se comparte entre todas las fuentes de una ejecución. No se reinicia al cambiar de SOURCE.

| Recurso | Límite |
| --- | --- |
| Páginas por fuente | MAX declarado, entre 1 y 20. |
| Páginas HTML procesadas | 50 en toda la ejecución. |
| Intentos HTTP reales | 100, incluidos robots, redirecciones y fallos. |
| Cuerpo por documento | 5 MiB. |
| Datos acumulados | 50 MiB. Los datos locales también consumen este presupuesto. |
| Filas acumuladas | 100 000, además de la protección existente de JOIN. |
| Plazo web global | 120 segundos cooperativos. |

El proveedor web contabiliza cada intento y los bytes recibidos. El recorrido comprueba disponibilidad de página antes de obtener un destino nuevo y contabiliza la página solo si su identidad efectiva es única. El proveedor local devuelve cero peticiones HTTP y el recorrido registra sus bytes mediante consume_local_bytes.

`total_downloaded_bytes` informa exclusivamente cuerpos HTTP. `total_local_bytes` registra los locales y `total_data_bytes` permite comprobar el presupuesto conjunto. Los registros extraídos consumen el presupuesto de filas en source_engine, después de extraer cada página con el límite restante.

Una petición nueva no comienza después de agotar el presupuesto de páginas. El límite de MAX es una finalización normal y un límite operativo global excedido produce R10. Los timeouts individuales se mantienen junto con el plazo global. Ese plazo no interrumpe necesariamente una resolución DNS u otra operación de sistema bloqueante.

Las solicitudes web son secuenciales y mantienen al menos un segundo entre peticiones al mismo origen, además de restricciones reconocidas de robots. Reloj y espera son inyectables para las pruebas y no se introducen pausas reales en la suite local.

## Integración con el procesamiento

Todas las páginas se extraen en orden antes de JOIN, DERIVE, WHERE, GROUP BY, AGGREGATE, HAVING, SELECT, DISTINCT, ORDER BY, OFFSET y LIMIT. Las filas de una fuente conservan su identidad cualificada al acumularse.

No se filtra, limita, agrupa o une cada página como si fuera una consulta independiente. Dos páginas con la misma categoría deben contribuir al mismo grupo. Un JOIN debe encontrar también coincidencias entre registros de páginas diferentes.

Si falla una página posterior, el runtime aborta antes de exportar datos parciales o reemplazar resultados válidos anteriores. Un FIR emitido explícitamente puede seguir existiendo porque compilar correctamente no garantiza que una ejecución web posterior termine con éxito.

## Errores y estadísticas

| Código | Responsabilidad |
| --- | --- |
| R01 | Transporte, autorización y restricciones HTTP. |
| R09 | Configuración o navegación paginada incorrecta. |
| R10 | Presupuesto global excedido. |
| R11 | Manifiesto inválido, archivo local incorrecto o URL no registrada. |

Los errores añaden fuente, página, URL segura y posición de PAGINATE cuando están disponibles. La representación visible elimina credenciales, parámetros y fragmentos de URL. Los errores no se convierten en motivos normales de finalización ni provocan reintentos ilimitados.

Las estadísticas distinguen páginas y registros. Informan páginas por fuente, páginas únicas procesadas, registros por documento, motivo de cierre, intentos HTTP y bytes. Los conteos de filas de las fases anteriores conservan su significado.

La evidencia de ejecución y las cantidades observadas se registran en la [entrega de la Fase 4](ENTREGA_HITO3_FASE4.md). Los ejemplos y fixtures locales permiten reproducir las comprobaciones sin depender de la disponibilidad de un sitio.

## Pruebas enfocadas

```powershell
& $pyFetch -m pytest tests/test_pages_manifest.py tests/test_pagination.py -q
```

Estas pruebas cubren esquema y límites del manifiesto, Unicode, rutas, junctions, enlaces duros expuestos para protección, tamaño efectivo, ausencia de red, URL efectiva, origen, ciclos, NEXT inválido, MAX sin solicitud adicional, presupuestos compartidos y proveedores simulados. Las pruebas del transporte, robots e integración completan la evidencia del sistema.
