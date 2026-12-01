"""CLI de compilación y ejecución independiente de FIR."""

import argparse
import os
import sys
from pathlib import Path

from rich.console import Console

from src.ir.errors import IRValidationError
from src.ir.serialization import export_plan, load_plan, plan_version
from src.output_paths import check_path_conflict, resolve_output_path
from src.presentation import TerminalPresenter, sanitize_text
from src.runtime.errors import FetchucciniRuntimeError
from src.workflow import check_distinct_destinations, compile_query, execute_query, read_execution_inputs


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        super().error(sanitize_text(message))


def _preview_count(value):
    try:
        count = int(value)
    except ValueError:
        count = -1
    if not 0 <= count <= 100:
        raise argparse.ArgumentTypeError("--preview exige un entero entre 0 y 100.")
    return count


def _parser():
    parser = _ArgumentParser(
        description="Fetchuccini 1.0 · Hito 3, Fase 4",
        epilog="Ejemplo: python -m src.cli execute examples/books_demo.wf",
    )
    commands = parser.add_subparsers(dest="command", required=True, title="subcomandos")

    validate = commands.add_parser("validate", help="Validar una consulta",
                                   description="Analiza una consulta y construye su plan en memoria.")
    compile_cmd = commands.add_parser("compile", help="Compilar una consulta a FIR",
                                      description="Guarda un FIR v1–v4 según las operaciones de la consulta, sin HTTP.")
    run = commands.add_parser("run", help="Ejecutar un FIR",
                              description="Carga, valida y ejecuta un archivo FIR independiente.")
    execute = commands.add_parser("execute", help="Compilar y ejecutar una consulta",
                                  description="Analiza y ejecuta un archivo fuente en una operación.")

    for command in (validate, compile_cmd, run, execute):
        command.add_argument("--plain", action="store_true", help="Usar la salida de texto histórica")
    for command in (validate, compile_cmd, execute):
        command.add_argument("source", metavar="FUENTE.wf", type=Path,
                             help="Ruta de lectura a una consulta .wf en UTF-8")
        command.add_argument("--tokens", action="store_true", help="Mostrar tokens reconocidos")
        command.add_argument("--verbose", action="store_true", help="Mostrar tokens, símbolos y plan")
    for command in (run, execute):
        command.add_argument("--preview", type=_preview_count, default=10, metavar="N",
                             help="Filas de la vista previa visual (0–100, 10 por defecto, 0 la desactiva)")
        local = command.add_mutually_exclusive_group()
        local.add_argument("--html", metavar="ARCHIVO", type=Path,
                           help="HTML local en UTF-8 para una consulta tradicional")
        local.add_argument("--source-html", action="append", metavar="NOMBRE=ARCHIVO",
                           help="HTML local en UTF-8, una opción por cada SOURCE")
        local.add_argument("--pages-manifest", type=Path, metavar="MANIFIESTO.json",
                           help="Manifiesto v1 de URL a archivos HTML relativos, para ejecutar incluso PAGINATE sin red")
        command.add_argument("--allow-origin", action="append", default=[], metavar="ORIGEN",
                             help="Autorizar otro origen HTTP/HTTPS exacto y público (repetible, solo con red). "
                                  "Por defecto se admite books.toscrape.com. Se comprueban DNS, robots.txt y redirecciones.")
    run.add_argument("--verbose", action="store_true", help="Mostrar el plan FIR y los detalles de navegación")
    run.add_argument("fir", metavar="ENTRADA.fir.json", type=Path,
                     help="Ruta de lectura a un FIR v1–v4 en UTF-8")
    compile_cmd.add_argument("-o", "--output", metavar="RUTA.fir.json",
                             help="Destino relativo a outputs/ (por defecto compiled/NOMBRE.fir.json)")
    execute.add_argument("--emit-ir", metavar="RUTA.fir.json",
                         help="Guardar también el FIR en una ruta relativa a outputs/")
    validate.epilog = "Ejemplo: python -m src.cli validate examples/books_demo.wf --tokens"
    compile_cmd.epilog = "Ejemplo: python -m src.cli compile examples/books_demo.wf"
    run.epilog = "Ejemplo: python -m src.cli run outputs/compiled/books_demo.fir.json"
    execute.epilog = "Ejemplo: python -m src.cli execute examples/books_demo.wf"
    return parser


def _emit_fir(plan, path, *, output_dir, source=None):
    if not path.lower().endswith(".fir.json"):
        raise ValueError("El destino del FIR debe terminar en .fir.json.")
    if source is not None:
        check_path_conflict(resolve_output_path(path, output_dir), source)
    return export_plan(plan, path, output_dir)


def _show_error(error, presenter, *, code=None):
    if presenter is not None:
        presenter.diagnostic(error, code=code, phase="io" if code else None)
    elif code is not None:
        print(sanitize_text(f"[{code}] Error io al exportar IR: {error}"))
    else:
        print(sanitize_text(error))


def _run_fir(args, output_dir, http_client, presenter):
    try:
        plan = load_plan(args.fir)
    except IRValidationError as error:
        _show_error(error, presenter)
        return 1

    try:
        check_distinct_destinations(plan, args.fir, output_dir)
    except (OSError, ValueError, RuntimeError) as error:
        _show_error(IRValidationError("IR04", str(error), "plan.export_path"), presenter)
        return 1

    if presenter is not None:
        presenter.fir_loaded(plan, args.fir, verbose=args.verbose)
    elif args.verbose:
        print(sanitize_text(f"FIR validado: {args.fir} (v{plan_version(plan)})"))
        print(sanitize_text(f"Plan: {plan!r}"))
    try:
        inputs = _read_inputs(args, plan, output_dir, input_path=args.fir)
    except FetchucciniRuntimeError as error:
        _show_error(error, presenter)
        return 1
    success, _ = execute_query(plan, inputs=inputs, output_dir=output_dir, http_client=http_client, verbose=args.verbose,
                               presenter=presenter, preview=args.preview)
    return 0 if success else 1


def _read_inputs(args, plan, output_dir, *, input_path, fir_destination=None):
    return read_execution_inputs(plan, html_file=args.html, source_files=args.source_html,
                                 pages_manifest=args.pages_manifest, allowed_origins=tuple(args.allow_origin),
                                 output_dir=output_dir, input_path=input_path, fir_destination=fir_destination)


def _presentation(args, console):
    if args.plain or (console is None and not sys.stdout.isatty()):
        return None
    if console is None:
        console = Console(color_system=None) if "NO_COLOR" in os.environ else Console()
        if console.is_dumb_terminal:
            return None
    if not console.is_terminal:
        return None
    presenter = TerminalPresenter(console)
    if args.command in {"run", "execute"}:
        local = any((args.html, args.source_html, args.pages_manifest))
        mode = "HTML local" if local else "Web"
    else:
        mode = None
    presenter.header(args.command, args.fir if args.command == "run" else args.source, mode)
    return presenter


def main(argv=None, *, output_dir=None, http_client=None, console=None):
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command in {"run", "execute"} and args.allow_origin and any((args.html, args.source_html, args.pages_manifest)):
        parser.error("--allow-origin requiere ejecución HTTP y no puede combinarse con HTML local.")
    presenter = _presentation(args, console)
    if args.command == "run":
        return _run_fir(args, output_dir, http_client, presenter)

    result = compile_query(args.source, tokens=args.tokens, verbose=args.verbose, presenter=presenter)
    if not result.success:
        return 1
    if args.command == "validate":
        return 0

    if args.command == "compile":
        path = args.output if args.output is not None else f"compiled/{args.source.stem}.fir.json"
        return _try_emit_fir(result.plan, path, output_dir, source=args.source, presenter=presenter,
                             verbose=args.verbose, standalone=True)

    try:
        destination = None
        if args.emit_ir is not None:
            destination = resolve_output_path(args.emit_ir, output_dir)
            check_distinct_destinations(result.plan, destination, output_dir)
        inputs = _read_inputs(args, result.plan, output_dir, input_path=args.source, fir_destination=destination)
    except FetchucciniRuntimeError as error:
        _show_error(error, presenter)
        return 1
    except (OSError, ValueError, RuntimeError) as error:
        _show_error(error, presenter, code="IO02")
        return 1
    if args.emit_ir is not None and _try_emit_fir(result.plan, args.emit_ir, output_dir, presenter=presenter,
                                                 verbose=args.verbose):
        return 1
    success, _ = execute_query(result.plan, inputs=inputs, output_dir=output_dir, http_client=http_client,
                               verbose=args.verbose, presenter=presenter, preview=args.preview)
    return 0 if success else 1


def _try_emit_fir(plan, path, output_dir, *, source=None, presenter=None, verbose=False, standalone=False):
    try:
        written = _emit_fir(plan, path, output_dir=output_dir, source=source)
    except IRValidationError as error:
        _show_error(error, presenter)
        return 1
    except FetchucciniRuntimeError as error:
        _show_error(error.message, presenter, code="IO02")
        return 1
    except (OSError, ValueError, RuntimeError) as error:
        _show_error(error, presenter, code="IO02")
        return 1

    if presenter is not None:
        presenter.fir_written(plan, written, verbose=verbose, standalone=standalone)
    else:
        print(sanitize_text(f"[OK] FIR v{plan_version(plan)}: {written}"))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        if sys.stdout.isatty() or "PYTHONIOENCODING" in os.environ:
            sys.stdout.reconfigure(errors="backslashreplace")
        else:
            sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())

