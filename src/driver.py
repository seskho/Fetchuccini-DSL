"""CLI de Fetchuccini: validación por defecto y ejecución explícita del plan."""

import argparse
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ir.errors import IRValidationError
from src.ir.serialization import export_plan, plan_version
from src.output_paths import check_path_conflict, resolve_output_path
from src.runtime.errors import FetchucciniRuntimeError
from src.workflow import check_distinct_destinations, compile_query, execute_query, read_execution_inputs


def run_compiler(file_path: str, verbose: bool = False, *, execute: bool = False,
                 tokens: bool = False, html_file=None, output_dir=None,
                 http_client=None, emit_ir=None, source_files=None, pages_manifest=None,
                 allowed_origins=()) -> tuple[bool, str]:
    """Conserva (éxito, fase); los argumentos nuevos son opcionales y nombrados."""
    result = compile_query(file_path, tokens=tokens, verbose=verbose)
    if not result.success:
        return False, result.phase

    try:
        destination = None
        if emit_ir is not None:
            destination = resolve_output_path(emit_ir, output_dir)
            check_path_conflict(destination, file_path)
            if execute:
                check_distinct_destinations(result.plan, destination, output_dir)
        inputs = read_execution_inputs(result.plan, html_file=html_file, source_files=source_files,
                                       pages_manifest=pages_manifest, allowed_origins=allowed_origins,
                                       output_dir=output_dir, input_path=file_path,
                                       fir_destination=destination) if execute else {}
    except FetchucciniRuntimeError as error:
        print(error)
        return False, "runtime"
    except (OSError, ValueError, RuntimeError) as error:
        print(f"[IO02] Error io al exportar IR: {error}")
        return False, "io"

    if emit_ir is not None:
        try:
            ir_path = export_plan(result.plan, emit_ir, output_dir)
        except (FetchucciniRuntimeError, IRValidationError) as error:
            print(f"[IO02] Error io al exportar IR: {error.message}")
            return False, "io"
        except (OSError, ValueError, RuntimeError) as error:
            print(f"[IO02] Error io al exportar IR: {error}")
            return False, "io"
        print(f"IR: {ir_path} (FIR v{plan_version(result.plan)})")
    if not execute:
        print("Modo validación: no se ejecutó la consulta.")
        return True, "none"

    return execute_query(result.plan, inputs=inputs, output_dir=output_dir, http_client=http_client, verbose=verbose)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Compilador y runtime de Fetchuccini")
    parser.add_argument("file", help="Consulta .wf en UTF-8")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--validate-only", action="store_true", help="Validar sin ejecutar (predeterminado)")
    mode.add_argument("--execute", action="store_true", help="Ejecutar y exportar en outputs/")
    parser.add_argument("--verbose", action="store_true", help="Mostrar tokens, símbolos y plan")
    parser.add_argument("--tokens", action="store_true", help="Mostrar tokens reconocidos")
    parser.add_argument("--html", metavar="ARCHIVO", help="Ejecutar con HTML local, sin HTTP")
    parser.add_argument("--emit-ir", metavar="ARCHIVO.json",
                        help="Exportar el plan JSON bajo outputs, sin requerir ejecución")
    args = parser.parse_args(argv)
    if args.html and not args.execute:
        parser.error("--html requiere --execute")
    success, _ = run_compiler(args.file, args.verbose, execute=args.execute,
                             tokens=args.tokens, html_file=args.html, emit_ir=args.emit_ir)
    return 0 if success else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
