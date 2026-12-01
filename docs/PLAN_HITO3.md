# Plan de Fetchuccini 1.0 para el Hito 3

## Punto de partida y alcance actual

El trabajo se realiza en el repositorio existente, rama `hito3`, desde `50bd7e9`, donde el Hito 2 está integrado. La base incluye el front-end ANTLR, S01-S08, IR en dataclasses, runtime, exportación JSON/CSV, seguridad HTTP y rutas, agrupación lógica, números negativos y exportación JSON de IR para inspección.

La Fase 1 se integró en `dec1035e`, la Fase 2 en `657bf17` y la Fase 3 en `be92a8a` de `hito3`. `be92a8a` es la base de la Fase 4. [Validación de la Fase 1](VALIDACION_HITO3_FASE1.md) · [Validación de la Fase 2](VALIDACION_HITO3_FASE2.md) · [Validación de la Fase 3](VALIDACION_HITO3_FASE3.md).

## Fases de desarrollo

| Fase | Resultado buscado | Estado en esta entrega |
| --- | --- | --- |
| 1. Consolidación e IR ejecutable | FIR versión 1 serializable/deserializable, validación estricta, CLI validate/compile/run/execute y ejecución independiente. | Integrada en `dec1035e`. |
| 2. Transformaciones y consulta de registros | DERIVE, 14 funciones, proyección, DISTINCT, filtros ampliados, ordenamiento, límites y FIR v2. | Integrada en `657bf17`. |
| 3. Combinación y resumen de datos | Agrupaciones, agregaciones, HAVING, fuentes nombradas, uniones y FIR v3. | Integrada en `be92a8a`. |
| 4. Navegación autorizada | Paginación por fuente, presupuestos compartidos, orígenes de ejecución, robots.txt, manifiestos HTML y FIR v4. | Entrega funcional actual. |
| 5. Validación y cierre | Auditoría integral, instalación desde clon limpio, documentación final, empaquetado y sustentación. | Pendiente. |

No se comprometen fechas o capacidades de fases posteriores como si ya estuvieran aprobadas. Su diseño debe revisarse antes de programarlas.

## Fase 1: entregables y aceptación

La compilación genera un archivo convencional `.fir.json` con el plan completo, sin HTTP ni exportación de datos. La ejecución carga exclusivamente el FIR seleccionado, valida su estructura y reglas semánticas, reconstruye las mismas dataclasses y ejecuta el runtime existente.

Para aceptar esta fase se exige:

1. Mantener las pruebas y comportamientos anteriores, incluido `run_compiler(...)` y `--emit-ir` histórico con `.json`.
2. Completar round-trip del plan, conservando campos, tipos, expresiones, agrupación y posiciones.
3. Rechazar IR inválida mediante IR01-IR05 antes de efectos secundarios.
4. Respetar límites de tamaño, profundidad y nodos, y las protecciones HTTP y de escritura.
5. Proporcionar los cuatro subcomandos con ayuda en español y códigos de salida 0/1/2.
6. Impedir colisiones entre FIR y datos, incluido reemplazar el FIR que está ejecutándose.
7. Probar, en otro proceso, ejecución sin archivo fuente y con imports del compilador/ANTLR bloqueados.
8. Comprobar equivalencia de registros, conteos y archivos entre ejecución directa y FIR usando HTML local.
9. Documentar comandos, resultados y limitaciones reales sin alterar hitos anteriores.

## Fases 3 y 4

La extensión se apoya en `ExecutionPlan` y un conjunto explícito de nodos. Los modelos, la serialización, la reconstrucción, las reglas de dominio y el runtime tienen responsabilidades separadas. Una nueva construcción deberá definir qué nodo agrega, cómo se valida y qué etapa del runtime la ejecuta.

Las funciones de validación compartidas evitan que la fuente y la IR acepten tipos u operadores distintos. El versionado permite estudiar una nueva versión cuando cambie el esquema; no se utilizan propiedades desconocidas como un mecanismo de extensión implícito.

La Fase 2 separa los ámbitos de extracción, procesamiento y salida. Incorpora una etapa de transformaciones escalares antes de WHERE y una etapa de proyección antes de DISTINCT, ordenamiento y ventana. FIR v2 describe esas operaciones y mantiene una ruta de lectura explícita para FIR v1.

La Fase 3 añade ámbitos para fuentes nombradas y columnas agrupadas. Las agregaciones tienen firmas y evaluación distintas de las escalares. El exportador consume el esquema final de columnas.

El motor de fuentes recorre cada secuencia de HTML, extrae por página y acumula antes de JOIN. La Fase 4 incorpora `PAGINATE NEXT ... MAX ...` a las consultas tradicionales y SOURCE. FIR v4 almacena selector, límite y posición. El operador controla la autorización HTTP o suministra las asociaciones URL–HTML mediante las opciones de ejecución. [Paginación de la Fase 4](PAGINACION_HITO3_FASE4.md).

## Requisitos académicos y trabajo documental

La arquitectura FIR con runtime Python permite sustentar una alternativa de generación intermedia acorde con un DSL de datos. **El equipo debe consultar al docente su aceptación formal**.

La Fase 4 cierra las capacidades funcionales previstas. La Fase 5 consolida la gramática, revisa el código y las protecciones, valida FIR v1–v4 desde un clon limpio y prepara el manual, informe y paquete de entrega. [Validación de la Fase 4](VALIDACION_HITO3_FASE4.md) · [Guía de evidencias](ENTREGA_HITO3_FASE4.md).

Los documentos y PDF del Hito 2 se conservan como antecedentes. Sus cifras históricas no se convierten en resultados de la Fase 1: las pruebas se vuelven a ejecutar y se registran con fecha y entorno propios.
