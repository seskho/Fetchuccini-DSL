"""Operaciones compartidas por la CLI y el driver histórico."""

from contextlib import nullcontext
from pathlib import Path

from src.output_paths import check_path_conflict, resolve_output_path
from src.presentation import sanitize_text
from src.runtime.errors import FetchucciniRuntimeError, display_url
from src.runtime.execution_engine import execute_plan
from src.runtime.http_client import validate_allowed_origin
from src.runtime.navigation_budget import MAX_HTTP_REQUESTS, MAX_TOTAL_BYTES, MAX_TOTAL_PAGES
from src.runtime.pages_manifest import load_pages_manifest


def compile_query(file_path, *, tokens=False, verbose=False, presenter=None):
    # Cargar el compilador de ANTLR solo para operaciones sobre código fuente.
    from src.compiler import compile_file
    from src.generated.FetchucciniLexer import FetchucciniLexer

    result = compile_file(file_path)
    if presenter is not None:
        presenter.compilation(
            result, file_path, token_names=FetchucciniLexer.symbolicNames if tokens or verbose else None,
            verbose=verbose, literal_tokens=tokens,
        )
        return result
    if tokens or verbose:
        print("Tokens (línea:columna, tipo, texto):")
        for token in result.tokens:
            name = FetchucciniLexer.symbolicNames[token.type]
            print(f"  {token.line}:{token.column} {name:<15} {token.text!r}")
    if not result.success:
        for diagnostic in result.diagnostics:
            print(sanitize_text(diagnostic))
        return result

    print("[OK] Consulta válida: análisis léxico, sintáctico, semántico y plan intermedio.")
    if verbose:
        print(sanitize_text(f"Campos: {result.symbol_table.names()}"))
        print(sanitize_text(f"Plan: {result.plan!r}"))
    return result


def check_distinct_destinations(plan, fir_path, output_dir=None):
    """Protege el FIR de una colisión con el destino de EXPORT."""
    export = resolve_output_path(plan.export_path, output_dir)
    try:
        check_path_conflict(export, fir_path)
    except ValueError as error:
        raise ValueError(f"El FIR y EXPORT requieren destinos independientes. {error}") from error


def read_execution_inputs(plan, *, html_file=None, source_files=None, pages_manifest=None,
                          allowed_origins=(), output_dir=None, fir_destination=None, input_path=None):
    """Comprueba todas las asociaciones y destinos antes de leer una entrada."""
    local_count = sum(value is not None for value in (html_file, source_files, pages_manifest))
    if local_count > 1 or (local_count and allowed_origins):
        raise FetchucciniRuntimeError("Las modalidades de entrada local y la autorización HTTP son incompatibles.", "R09")
    if (html_file is not None or source_files is not None) and (
        plan.pagination is not None or any(source.pagination is not None for source in plan.sources)
    ):
        raise FetchucciniRuntimeError("PAGINATE requiere --pages-manifest para ejecutar con HTML local.", "R09")
    for origin in allowed_origins:
        validate_allowed_origin(origin)

    try:
        export = resolve_output_path(plan.export_path, output_dir)
        targets = [export, fir_destination] if fir_destination is not None else [export]
        if input_path is not None:
            for target in targets:
                check_path_conflict(target, input_path)
    except (OSError, ValueError, RuntimeError) as error:
        raise FetchucciniRuntimeError(f"Destino FIR o EXPORT inválido: {error}", "R04") from error

    if pages_manifest is not None:
        provider = load_pages_manifest(pages_manifest)
        try:
            for path in provider.input_paths:
                for target in targets:
                    check_path_conflict(target, path)
        except (OSError, ValueError, RuntimeError) as error:
            raise FetchucciniRuntimeError(f"Colisión con un archivo del manifiesto: {error}", "R11") from error
        sources = {source.name: source.source_url for source in plan.sources} if plan.sources else {"FETCH": plan.source_url}
        for name, url in sources.items():
            try:
                provider.validate_initial_urls((url,))
            except FetchucciniRuntimeError as error:
                error.source = name
                error.page = 1
                error.url = url
                raise
        return {"page_provider": provider}

    if html_file and (source_files or plan.sources):
        raise FetchucciniRuntimeError("--html se reserva para consultas tradicionales.", "R07")
    if source_files and not plan.sources:
        raise FetchucciniRuntimeError("--source-html requiere una consulta con SOURCE.", "R07")
    assignments = {}
    if source_files:
        declared = {source.name for source in plan.sources}
        for entry in source_files:
            name, separator, path = entry.partition("=")
            if not separator or not name or not path.strip():
                raise FetchucciniRuntimeError("Se requiere una asociación NOMBRE=ARCHIVO no vacía.", "R07")
            if name not in declared:
                raise FetchucciniRuntimeError(f"La fuente '{name}' no fue declarada.", "R07")
            if name in assignments:
                raise FetchucciniRuntimeError(f"Ya existe una asociación para '{name}'.", "R07")
            assignments[name] = Path(path)
        missing = declared - assignments.keys()
        if missing:
            raise FetchucciniRuntimeError(f"Falta HTML local para: {', '.join(sorted(missing))}.", "R07")
    if not html_file and not assignments:
        return {"allowed_origins": allowed_origins} if allowed_origins else {}

    paths = [Path(html_file)] if html_file else list(assignments.values())
    code = "R07" if assignments else "R_IO"
    try:
        for path in paths:
            local = path.resolve(strict=True)
            for target in targets:
                check_path_conflict(target, local)
            if not local.is_file():
                raise ValueError(f"El HTML local debe ser un archivo regular: {path}")
        def read_html(path):
            limit = 5 * 1024 * 1024
            with path.open("rb") as stream:
                data = stream.read(limit + 1)
            if len(data) > limit:
                raise FetchucciniRuntimeError("El documento supera el límite de 5 MiB.", "R10")
            return data.decode("utf-8")

        if html_file:
            return {"html": read_html(paths[0])}
        return {"source_html": {
            name: read_html(path) for name, path in assignments.items()
        }}
    except (OSError, ValueError, RuntimeError) as error:
        raise FetchucciniRuntimeError(f"No se pudo preparar el HTML local: {error}", code) from error


def execute_query(plan, *, inputs=None, output_dir=None, http_client=None, verbose=False,
                  presenter=None, preview=10):
    """Ejecuta un plan y entradas ya validadas y presenta sus estadísticas."""
    parameters = inputs or {}
    local = any(key in parameters for key in ("html", "source_html", "page_provider"))
    activity = (presenter.activity("Obteniendo documentos y ejecutando la consulta…")
                if presenter is not None and not local else nullcontext())
    try:
        with activity:
            execution = execute_plan(plan, output_dir=output_dir, http_client=http_client, **parameters)
    except FetchucciniRuntimeError as error:
        if presenter is not None:
            presenter.diagnostic(error)
        else:
            print(sanitize_text(error))
        return False, "runtime"

    if presenter is not None:
        presenter.execution(plan, execution, verbose=verbose, preview=preview)
        return True, "none"

    print(f"[OK] Registros encontrados: {execution.found_count}; "
          f"conservados tras WHERE: {execution.filtered_count}; "
          f"descartados: {execution.discarded_count}; "
          f"exportados: {execution.exported_count}.")
    if plan.sources:
        sources = ", ".join(f"{name}: {count}" for name, count in execution.source_counts.items())
        print(f"Fuentes: {sources}. Total extraídos: {execution.total_extracted_count}. "
              f"Base: {execution.base_count}. Tras uniones: {execution.joined_count}.")
        for join in execution.join_counts:
            print(f"{join.join_type} JOIN {join.source_name}: izquierda {join.left_count}, "
                  f"derecha {join.right_count}, coincidencias izquierda {join.matched_left_count}, "
                  f"sin coincidencia {join.unmatched_left_count}, resultado {join.result_count}.")
    if execution.grouped_count is not None:
        print(f"Grupos: {execution.grouped_count}; conservados tras HAVING: {execution.having_count}; "
              f"descartados por HAVING: {execution.having_discarded_count}.")
    for name, summary in execution.source_navigation.items():
        print(f"Páginas procesadas en {name}: {summary.pages_processed}. "
              f"Registros extraídos: {summary.records_extracted}. Finalización: {summary.stop_reason}.")
        for page in execution.page_statistics[name]:
            line = f"  Página {page.page_number}: {page.records_extracted} registros"
            if verbose:
                line += (f", {page.byte_count} bytes, solicitada {display_url(page.requested_url)}, "
                         f"efectiva {display_url(page.final_url)}")
            print(sanitize_text(line) + ".")
    print(f"Total de páginas: {execution.total_pages_processed}. "
          f"Peticiones HTTP: {execution.total_http_requests}. Bytes descargados: {execution.total_downloaded_bytes}.")
    if verbose:
        print(f"Presupuesto por ejecución: {MAX_TOTAL_PAGES} páginas, {MAX_HTTP_REQUESTS} solicitudes, "
              f"{MAX_TOTAL_BYTES} bytes de datos.")
    print(f"Proyectados: {execution.projected_count}; "
          f"conservados tras DISTINCT: {execution.distinct_count}; "
          f"duplicados eliminados: {execution.duplicates_removed}; "
          f"omitidos por OFFSET: {execution.offset_skipped}; "
          f"descartados por LIMIT: {execution.limit_removed}.")
    print(sanitize_text(f"Archivo: {execution.output_path}"))
    return True, "none"

