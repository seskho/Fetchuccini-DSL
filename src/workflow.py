"""Operaciones compartidas por la CLI y el driver histórico."""

from pathlib import Path

from src.output_paths import resolve_output_path
from src.runtime.errors import FetchucciniRuntimeError
from src.runtime.execution_engine import execute_plan


def compile_query(file_path, *, tokens=False, verbose=False):
    # Cargar el compilador de ANTLR solo para operaciones sobre código fuente.
    from src.compiler import compile_file
    from src.generated.FetchucciniLexer import FetchucciniLexer

    result = compile_file(file_path)
    if tokens or verbose:
        print("Tokens (línea:columna, tipo, texto):")
        for token in result.tokens:
            name = FetchucciniLexer.symbolicNames[token.type]
            print(f"  {token.line}:{token.column} {name:<15} {token.text!r}")
    if not result.success:
        for diagnostic in result.diagnostics:
            print(diagnostic)
        return result

    print("[OK] Consulta válida: análisis léxico, sintáctico, semántico y plan intermedio.")
    if verbose:
        print(f"Campos: {result.symbol_table.names()}")
        print(f"Plan: {result.plan!r}")
    return result


def check_distinct_destinations(plan, fir_path, output_dir=None):
    """Protege el FIR de una colisión con el destino de EXPORT."""
    export = resolve_output_path(plan.export_path, output_dir)
    fir = Path(fir_path).resolve()
    if export.is_relative_to(fir) or fir.is_relative_to(export):
        raise ValueError("El FIR y EXPORT requieren destinos independientes.")
    if _same_file(export, fir):
        raise ValueError("El FIR y EXPORT apuntan al mismo archivo existente.")


def _same_file(first, second):
    if first == second:
        return True
    try:
        return first.samefile(second)
    except (FileNotFoundError, NotADirectoryError):
        return False


def read_execution_inputs(plan, *, html_file=None, source_files=None, output_dir=None, fir_destination=None):
    """Comprueba todas las asociaciones y destinos antes de leer una entrada."""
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
        return {}

    paths = [Path(html_file)] if html_file else list(assignments.values())
    code = "R07" if assignments else "R_IO"
    try:
        export = resolve_output_path(plan.export_path, output_dir)
        targets = [export, fir_destination] if fir_destination is not None else [export]
        for path in paths:
            local = path.resolve(strict=True)
            if any(_same_file(local, target) for target in targets):
                raise ValueError(f"El destino FIR o EXPORT coincide con el HTML de entrada: {path}")
        if html_file:
            return {"html": paths[0].read_text(encoding="utf-8")}
        return {"source_html": {
            name: path.read_text(encoding="utf-8") for name, path in assignments.items()
        }}
    except (OSError, ValueError, RuntimeError) as error:
        raise FetchucciniRuntimeError(f"No se pudo preparar el HTML local: {error}", code) from error


def execute_query(plan, *, inputs=None, output_dir=None, http_client=None):
    """Ejecuta un plan y entradas ya validadas y presenta sus estadísticas."""
    try:
        execution = execute_plan(plan, output_dir=output_dir, http_client=http_client, **(inputs or {}))
    except FetchucciniRuntimeError as error:
        print(error)
        return False, "runtime"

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
    print(f"Proyectados: {execution.projected_count}; "
          f"conservados tras DISTINCT: {execution.distinct_count}; "
          f"duplicados eliminados: {execution.duplicates_removed}; "
          f"omitidos por OFFSET: {execution.offset_skipped}; "
          f"descartados por LIMIT: {execution.limit_removed}.")
    print(f"Archivo: {execution.output_path}")
    return True, "none"

