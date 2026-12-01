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
    try:
        same_file = export.samefile(fir)
    except (FileNotFoundError, NotADirectoryError):
        return
    if same_file:
        raise ValueError("El FIR y EXPORT apuntan al mismo archivo existente.")


def execute_query(plan, *, html_file=None, output_dir=None, http_client=None):
    """Ejecuta un plan ya validado y conserva los conteos del runtime."""
    try:
        html = Path(html_file).read_text(encoding="utf-8") if html_file else None
    except (OSError, ValueError) as error:
        print(f"[R_IO] Error runtime al leer HTML local: {error}")
        return False, "runtime"

    try:
        execution = execute_plan(plan, output_dir=output_dir, http_client=http_client, html=html)
    except FetchucciniRuntimeError as error:
        print(error)
        return False, "runtime"

    print(f"[OK] Registros encontrados: {execution.found_count}; "
          f"conservados tras WHERE: {execution.filtered_count}; "
          f"descartados: {execution.discarded_count}; "
          f"exportados: {execution.exported_count}.")
    print(f"Proyectados: {execution.projected_count}; "
          f"conservados tras DISTINCT: {execution.distinct_count}; "
          f"duplicados eliminados: {execution.duplicates_removed}; "
          f"omitidos por OFFSET: {execution.offset_skipped}; "
          f"descartados por LIMIT: {execution.limit_removed}.")
    print(f"Archivo: {execution.output_path}")
    return True, "none"

