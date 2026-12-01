# Seguridad HTTP y acceso a páginas en la Fase 4

## Origen y destino

La sintaxis de FETCH comprueba que la URL sea HTTP/HTTPS. El runtime autoriza por defecto `http://books.toscrape.com:80` y `https://books.toscrape.com:443`. Un origen se identifica por esquema, hostname normalizado y puerto efectivo. La opción repetible `--allow-origin` agrega orígenes exactos a `run` o `execute` web. Su argumento admite la raíz `/` opcional. Se rechazan rutas adicionales, credenciales, consultas, fragmentos, comodines, puertos distintos de 80 y 443, nombres locales e IP literales que no sean públicas.

```powershell
$pyFetch = '.\.venv\Scripts\python.exe'
& $pyFetch -m src.cli execute examples/quotes_pagination.wf --allow-origin https://quotes.toscrape.com
```

La autorización local habilita las comprobaciones de red para ese origen. El operador debe verificar las condiciones de acceso, permisos y obligaciones aplicables. El FIR guarda la URL de FETCH y el plan de paginación. La lista de autorizaciones llega al runtime en cada ejecución.

## Conexión y redirecciones

1. El cliente valida sintaxis, origen permitido y restricciones de paginación antes de hacer DNS o iniciar la petición. Normaliza el esquema y el hostname (incluido IDNA), el puerto predeterminado y la ruta vacía. Omite fragmentos y conserva el orden de los parámetros y los escapes de ruta significativos.
2. El adaptador de Requests/urllib3 resuelve una vez por conexión. Si la resolución incluye una IP no pública, se rechaza el conjunto completo. Abre el socket sobre un `sockaddr` numérico validado, comprueba la IP efectiva del peer y preserva el hostname para Host, SNI y validación TLS.
3. Se desactivan proxies del entorno, `.netrc` y reintentos automáticos. El transporte utiliza un User-Agent estable, `Fetchuccini/1.0 (UPC; academic static HTML DSL)`. Las cookies se descartan entre saltos y las descargas utilizan sesiones independientes.
4. Se siguen manualmente hasta tres redirecciones por descarga, con comprobación de Location antes del siguiente intento. Los cuerpos se leen en streaming bajo presupuesto. Una descarga paginada puede fijar el origen efectivo inicial tras una redirección permitida. Los saltos siguientes conservan ese origen y las descargas paginadas rechazan degradar HTTPS a HTTP.

## Robots y pausas

El runtime obtiene `/robots.txt` por el mismo transporte antes del primer GET de datos de cada origen. Usa el token `Fetchuccini` o el grupo `*`, admite Allow y Disallow, comodín `*` y ancla final `$`. La regla más específica gana y un empate favorece Allow. Se combinan grupos aplicables y se respetan las pausas reconocidas de `Crawl-delay` y `Request-rate` cuando superan el mínimo de un segundo entre intentos al mismo origen. El parser implementa este subconjunto conservador y omite instrucciones de rastreo como `Sitemap`.

La respuesta 404 o 410 representa una política ausente. Otras respuestas fallidas, como 401, 403, 429 y 5xx, una descarga fallida o contenido que el parser no puede interpretar de forma fiable, producen R01. Se admite un máximo de 512 KiB en UTF-8 para robots. Sus redirecciones conservan su origen y se sujetan a los mismos límites. El caché por ejecución evita volver a descargar robots al avanzar de página y se evalúa el permiso del path de cada destino, incluidas redirecciones de datos.

## Presupuestos y contenido

| Límite | Alcance |
| --- | --- |
| 16 fuentes y 20 páginas por fuente | La página inicial cuenta en MAX. |
| 50 documentos procesados | Únicos dentro de cada recorrido. Robots y redirecciones intermedias quedan fuera del conteo de páginas. |
| 100 intentos HTTP | Incluye redirecciones, robots e intentos fallidos. |
| 5 MiB por documento HTML, 50 MiB acumulados | Los cuerpos leídos cuentan por bytes procesados. En local se contabiliza el tamaño de los HTML sin sumar bytes HTTP. |
| 100 000 filas intermedias | Acumulación de extracción compartida y límite de cada JOIN. |
| 120 s globales y 30 s por descarga | Plazos cooperativos de la navegación web. Conexión de 5 s y lectura de 10 s por defecto. |

El transporte admite `text/html` y `application/xhtml+xml`. Si el servidor omite Content-Type, examina el cuerpo y rechaza formatos claramente incompatibles. Usar selectores de Beautiful Soup presupone HTML estático. Los documentos pueden declarar su codificación en la cabecera o en el HTML. El motor no ejecuta JavaScript, no autentica sesiones privadas y no obtiene recursos secundarios como imágenes, CSS o scripts.

## Archivos y alcance de las garantías

El manifiesto permite reproducir la navegación con HTML UTF-8 y cero conexiones. Valida archivos regulares, tamaños y rutas confinadas a su directorio. Los destinos FIR y EXPORT se comprueban con rutas resueltas e identidad de archivo, incluidos los HTML y el manifiesto aunque queden sin visitar. El exportador escribe atómicamente al terminar el procesamiento.

Los timeouts no interrumpen necesariamente una llamada bloqueante del sistema como DNS. El costo de parsear HTML, selectores y expresiones regulares varía con los datos. El sistema de archivos puede cambiar entre comprobaciones si interviene otro proceso. Las protecciones y límites reducen riesgos dentro del alcance del DSL. Los ensayos de seguridad muestran los comportamientos verificados en [Validación de la Fase 4](VALIDACION_HITO3_FASE4.md).
