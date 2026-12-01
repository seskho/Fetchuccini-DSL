"""CLI de la Fase 1 con compilación y ejecución independiente de FIR."""

import argparse
import sys
from pathlib import Path

from src.ir.errors import IRValidationError
from src.ir.serialization import export_plan, load_plan, plan_version
from src.output_paths import resolve_output_path
from src.runtime.errors import FetchucciniRuntimeError
from src.workflow import check_distinct_destinations, compile_query, execute_query


def _parser():
    parser = argparse.ArgumentParser(
        description="Fetchuccini 1.0 · Hito 3, Fase 2",
        epilog="Ejemplo: python -m src.cli compile examples/catalogo_local.wf",
    )
    commands = parser.add_subparsers(dest="command", required=True, title="subcomandos")

    validate = commands.add_parser("validate", help="Validar una consulta",
                                   description="Analiza una consulta y construye su plan en memoria.")
    compile_cmd = commands.add_parser("compile", help="Compilar una consulta a FIR",
                                      description="Guarda un FIR v1 o v2 según las operaciones de la consulta.")
    run = commands.add_parser("run", help="Ejecutar un FIR",
                              description="Carga, valida y ejecuta un archivo FIR independiente.")
    execute = commands.add_parser("execute", help="Compilar y ejecutar una consulta",
                                  description="Analiza y ejecuta un archivo fuente en una operación.")

    for command in (validate, compile_cmd, execute):
        command.add_argument("source", metavar="FUENTE.wf", type=Path,
                             help="Ruta de lectura a una consulta .wf en UTF-8")
        command.add_argument("--tokens", action="store_true", help="Mostrar tokens reconocidos")
        command.add_argument("--verbose", action="store_true", help="Mostrar tokens, símbolos y plan")
    for command in (run, execute):
        command.add_argument("--html", metavar="ARCHIVO", type=Path,
                             help="Ruta de lectura a un HTML local en UTF-8")
    run.add_argument("--verbose", action="store_true", help="Mostrar la ruta y el plan FIR validado")
    run.add_argument("fir", metavar="ENTRADA.fir.json", type=Path,
                     help="Ruta de lectura a un FIR v1 o v2 en UTF-8")
    compile_cmd.add_argument("-o", "--output", metavar="RUTA.fir.json",
                             help="Destino relativo a outputs/ (por defecto compiled/NOMBRE.fir.json)")
    execute.add_argument("--emit-ir", metavar="RUTA.fir.json",
                         help="Guardar también el FIR en una ruta relativa a outputs/")
    validate.epilog = "Ejemplo: python -m src.cli validate examples/books_demo.wf --tokens"
    compile_cmd.epilog = "Ejemplo: python -m src.cli compile examples/books_demo.wf"
    run.epilog = "Ejemplo: python -m src.cli run outputs/compiled/books_demo.fir.json"
    execute.epilog = "Ejemplo: python -m src.cli execute examples/books_demo.wf"
    return parser


def _emit_fir(plan, path, *, output_dir, with_execution=False):
    if not path.lower().endswith(".fir.json"):
        raise ValueError("El destino del FIR debe terminar en .fir.json.")
    if with_execution:
        destination = resolve_output_path(path, output_dir)
        check_distinct_destinations(plan, destination, output_dir)
    written = export_plan(plan, path, output_dir)
    print(f"[OK] FIR v{plan_version(plan)}: {written}")


def _run_fir(args, output_dir, http_client):
    try:
        plan = load_plan(args.fir)
    except IRValidationError as error:
        print(error)
        return 1

    try:
        check_distinct_destinations(plan, args.fir, output_dir)
    except (OSError, ValueError, RuntimeError) as error:
        print(IRValidationError("IR04", str(error), "plan.export_path"))
        return 1

    if args.verbose:
        print(f"FIR validado: {args.fir} (v{plan_version(plan)})")
        print(f"Plan: {plan!r}")
    success, _ = execute_query(plan, html_file=args.html, output_dir=output_dir, http_client=http_client)
    return 0 if success else 1


def main(argv=None, *, output_dir=None, http_client=None):
    args = _parser().parse_args(argv)
    if args.command == "run":
        return _run_fir(args, output_dir, http_client)

    result = compile_query(args.source, tokens=args.tokens, verbose=args.verbose)
    if not result.success:
        return 1
    if args.command == "validate":
        return 0

    try:
        if args.command == "compile":
            path = args.output if args.output is not None else f"compiled/{args.source.stem}.fir.json"
            _emit_fir(result.plan, path, output_dir=output_dir)
            return 0
        if args.emit_ir is not None:
            _emit_fir(result.plan, args.emit_ir, output_dir=output_dir, with_execution=True)
    except IRValidationError as error:
        print(error)
        return 1
    except FetchucciniRuntimeError as error:
        print(f"[IO02] Error io al exportar IR: {error.message}")
        return 1
    except (OSError, ValueError, RuntimeError) as error:
        print(f"[IO02] Error io al exportar IR: {error}")
        return 1

    success, _ = execute_query(result.plan, html_file=args.html,
                               output_dir=output_dir, http_client=http_client)
    return 0 if success else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

