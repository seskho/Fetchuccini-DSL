"""Presentación de terminal: consume resultados existentes sin alterar el pipeline.

Los datos externos siempre son Text literales. El módulo no importa ANTLR y
su uso es opcional desde workflow, de modo que el driver conserva su salida.
"""

from contextlib import nullcontext
import json
import math
import os
from pathlib import Path
import re
import unicodedata

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.rule import Rule
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from src.ir.errors import IRValidationError
from src.ir.serialization import plan_to_dict, plan_version
from src.runtime.errors import FetchucciniRuntimeError, display_url
from src.runtime.navigation_budget import MAX_HTTP_REQUESTS, MAX_TOTAL_BYTES, MAX_TOTAL_PAGES
from src.runtime.projection_engine import output_columns, output_types


PROJECT_ROOT = Path(__file__).resolve().parents[1]
_URL = re.compile(r"https?://[^\s\"'<>]+")
_BIDI_CONTROLS = frozenset("\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
_PHASES = {
    "lexical": "análisis léxico", "syntax": "análisis sintáctico",
    "semantic": "análisis semántico", "ir": "código intermedio",
    "runtime": "ejecución", "io": "entrada/salida",
}
_STOP_REASONS = {
    "single_page": "Página única",
    "max_pages_reached": "Máximo de páginas alcanzado",
    "no_next_link": "Sin enlace a la siguiente página",
    "cycle_detected": "Ciclo de navegación detectado",
}


def sanitize_text(value, *, preserve_newlines=False):
    """Hace visibles los controles sin interpretar ANSI, OSC, markup ni bidi.

    Las nuevas líneas solo se conservan cuando las construye deliberadamente
    la aplicación. Los datos originales y los archivos exportados no cambian.
    """
    result = []
    for character in str(value):
        if character == "\n" and preserve_newlines:
            result.append(character)
        elif character in {"\n", "\r", "\t", "\b", "\f"}:
            result.append({"\n": "\\n", "\r": "\\r", "\t": "\\t", "\b": "\\b", "\f": "\\f"}[character])
        elif unicodedata.category(character) in {"Cc", "Cs"} or character in _BIDI_CONTROLS:
            number = ord(character)
            result.append(f"\\x{number:02x}" if number <= 255 else f"\\u{number:04x}")
        else:
            result.append(character)
    return "".join(result)


def _redact_urls(value):
    return _URL.sub(lambda match: display_url(match.group(0)), str(value))


def format_value(value):
    """Formato exclusivamente visual: null, cadenas vacías y hasta cuatro decimales."""
    if value is None:
        return "null"
    if type(value) is str:
        return '\"\"' if value == "" else ('\"null\"' if value == "null" else value)
    if type(value) is float and math.isfinite(value):
        if value and (abs(value) >= 1e12 or abs(value) < 0.0001):
            return f"{value:.4e}"
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


class TerminalPresenter:
    """Vista Rich con Console inyectable y sin operaciones de compilación o red."""

    def __init__(self, console=None, *, project_root=None):
        self.console = console if console is not None else Console(markup=False, highlight=False, emoji=False)
        if "NO_COLOR" in os.environ:
            self.console.no_color = True
        self.project_root = Path(project_root) if project_root is not None else PROJECT_ROOT
        self.mode = None
        self.encoding = self.console.encoding or "utf-8"
        try:
            "─│╭╰".encode(self.encoding)
            self.ascii = bool(self.console.legacy_windows)
        except (LookupError, UnicodeError):
            self.ascii = True
        self.table_box = box.ASCII if self.ascii else box.SIMPLE_HEAD
        self.panel_box = box.ASCII if self.ascii else box.ROUNDED

    def _text(self, value, style="", *, multiline=False):
        text = sanitize_text(value, preserve_newlines=multiline)
        # Rich respeta la codificación de Console, incluidos streams ASCII estrictos.
        try:
            text = text.encode(self.encoding, errors="backslashreplace").decode(self.encoding)
        except LookupError:
            pass
        return Text(text, style=style)

    def _print(self, renderable):
        self.console.print(renderable, markup=False, highlight=False)

    def _truncate(self, text, width):
        if text.cell_len <= width:
            return
        if self.ascii:
            text.truncate(max(0, width - 3), overflow="crop")
            text.append("...")
        else:
            text.truncate(width, overflow="ellipsis")

    def _section(self, title):
        self._print(Rule(self._text(title, "bold cyan"), style="dim cyan", characters="-" if self.ascii else "─", align="left"))

    def _table(self, *columns, title=None):
        table = Table(box=self.table_box, header_style="bold cyan", border_style="dim", padding=(0, 1),
                      expand=False, title=self._text(title) if title else None, title_justify="left")
        for column in columns:
            table.add_column(self._text(column), overflow="fold")
        return table

    def _path(self, value, *, absolute=False):
        try:
            path = Path(value).resolve()
            if absolute:
                return str(path)
            try:
                return path.relative_to(self.project_root.resolve()).as_posix()
            except ValueError:
                return path.name
        except (OSError, RuntimeError, TypeError, ValueError):
            return str(value)

    @staticmethod
    def _version(plan):
        try:
            return plan_version(plan)
        except (IRValidationError, AttributeError, TypeError, ValueError):
            return None

    def header(self, command, path, mode):
        self.mode = mode
        operation = {
            "validate": "Validar consulta", "compile": "Compilar a FIR",
            "execute": "Compilar y ejecutar", "run": "Ejecutar FIR",
        }.get(command, command)
        self._print(self._text("FETCHUCCINI 1.0", "bold cyan"))
        self._print(self._text("WebFetch · Compilador declarativo para información web", "dim"))
        self._print(self._text(f"Archivo: {self._path(path)}"))
        self._print(self._text(f"Operación: {operation}", "dim"))
        if mode:
            self._print(self._text(f"Modo: {mode}", "dim"))
        self.console.print()

    def compilation(self, result, source_path, *, token_names=None, verbose=False, literal_tokens=True):
        self._section("01 — Compilación")
        table = self._table("Etapa", "Estado")
        stages = [("lexical", "Análisis léxico"), ("syntax", "Análisis sintáctico"),
                  ("semantic", "Análisis semántico"), ("plan", "Generación del plan intermedio")]
        failed = result.phase if not result.success else None
        failed_index = next((index for index, (phase, _) in enumerate(stages) if phase == failed), -1)
        for index, (_, label) in enumerate(stages):
            if result.success or 0 <= index < failed_index:
                status = self._text("OK", "green")
            elif index == failed_index:
                status = self._text("Error", "red")
            else:
                status = self._text("Sin ejecutar", "dim")
            if index == 3 and result.success:
                version = self._version(result.plan)
                status = self._text(f"En memoria · FIR v{version}" if version else "Generado en memoria", "green")
            table.add_row(self._text(label), status)
        self._print(table)
        if token_names is not None:
            self.tokens(result.tokens, token_names, literal_tokens=literal_tokens)
        if not result.success:
            for error in result.diagnostics:
                self.diagnostic(error, source_path=source_path)
            return
        if verbose:
            self.symbols(result.symbol_table)
            self.plan_details(result.plan)

    def tokens(self, tokens, token_names, *, literal_tokens=True):
        self._print(self._text("Tokens reconocidos", "bold cyan"))
        table = self._table("#", "Línea", "Columna", "Tipo", "Lexema")
        for column in table.columns[:3]:
            column.justify = "right"
            column.no_wrap = True
        for index, token in enumerate(tokens, 1):
            try:
                name = token_names[token.type]
            except (IndexError, KeyError, TypeError):
                name = str(token.type)
            lexeme = token.text if literal_tokens else _redact_urls(token.text)
            table.add_row(self._text(index), self._text(token.line), self._text(token.column),
                          self._text(name), self._text(lexeme))
        self._print(table)

    def symbols(self, symbol_table):
        if symbol_table is None:
            return
        values = getattr(symbol_table, "symbols", {})
        if not values:
            return
        self._print(self._text("Tabla de símbolos", "bold cyan"))
        table = self._table("Identificador", "Fuente", "Tipo", "Origen", "Línea", "Columna")
        for name, symbol in values.items():
            table.add_row(self._text(name), self._text(getattr(symbol, "source", None) or getattr(symbol, "source_name", None) or ""),
                          self._text(getattr(symbol, "declared_type", "")), self._text(getattr(symbol, "origin", "")),
                          self._text(getattr(symbol, "line", "")), self._text(getattr(symbol, "column", "")))
        self._print(table)

    def plan_details(self, plan):
        self._print(self._text("Plan intermedio", "bold cyan"))
        try:
            document = plan_to_dict(plan)
        except (IRValidationError, AttributeError, TypeError, ValueError, RecursionError) as error:
            self._print(self._text(f"No se pudo mostrar el plan como FIR: {error}", "yellow"))
            return

        def redact(value):
            if isinstance(value, dict):
                return {key: (display_url(item) if key == "source_url" and isinstance(item, str) else redact(item))
                        for key, item in value.items()}
            if isinstance(value, list):
                return [redact(item) for item in value]
            return value

        text = self._text(json.dumps(redact(document), ensure_ascii=False, indent=2), multiline=True).plain
        self._print(Syntax(text, "json", theme="ansi_light" if self.console.color_system is None else "ansi_dark",
                           background_color="default", word_wrap=True))

    def fir_loaded(self, plan, path, *, verbose=False):
        self._section("01 — Plan intermedio")
        version = self._version(plan)
        self._print(self._text(f"FIR v{version} validado: {self._path(path)}" if version else f"FIR validado: {self._path(path)}", "green"))
        if verbose:
            self.plan_details(plan)

    def fir_written(self, plan, path, *, verbose=False, standalone=False):
        version = self._version(plan)
        rows = [self._text(f"Versión: FIR v{version}" if version else "Plan intermedio exportado"),
                self._text(f"Archivo: {self._path(path)}")]
        if verbose:
            rows.append(self._text(f"Ruta absoluta: {self._path(path, absolute=True)}", "dim"))
        self._print(Panel(Group(*rows), title=self._text("COMPILACIÓN COMPLETADA" if standalone else "FIR GENERADO", "bold green"),
                          box=self.panel_box, border_style="green", expand=False))

    def diagnostic(self, error, *, source_path=None, code=None, phase=None):
        code = code or getattr(error, "code", None)
        phase = phase or getattr(error, "phase", None)
        message = getattr(error, "message", str(error))
        message = _redact_urls(message)
        rows = []
        if code:
            rows.append(self._text(f"Código: {code}", "bold red"))
        if phase:
            rows.append(self._text(f"Fase: {_PHASES.get(phase, phase)}"))
        line, column = getattr(error, "line", None), getattr(error, "column", None)
        if phase != "io" and type(line) is int and line > 0:
            rows.append(self._text(f"Línea: {line}"))
            if type(column) is int and column >= 0:
                rows.append(self._text(f"Columna: {column}"))
        for attribute, label in (("path", "Ubicación FIR"), ("source", "Fuente"), ("page", "Página"),
                                 ("field", "Campo"), ("record_index", "Registro"), ("function", "Función"),
                                 ("group_index", "Grupo")):
            value = getattr(error, attribute, None)
            if value is not None and value != "":
                rows.append(self._text(f"{label}: {value}"))
        url = getattr(error, "url", None)
        if url is not None:
            rows.append(self._text(f"URL: {display_url(url)}"))
        rows.extend((Text(), self._text(message)))
        snippet = self._source_snippet(source_path, line, column) if phase != "io" else None
        if snippet is not None:
            rows.extend((Text(), snippet))
        self._print(Panel(Group(*rows), title=self._text("Error", "bold red"), box=self.panel_box,
                          border_style="red", expand=False))

    def _source_snippet(self, path, line, column):
        if path is None or type(line) is not int or line <= 0 or type(column) is not int or column < 0:
            return None
        try:
            with Path(path).open(encoding="utf-8-sig") as stream:
                for number, text in enumerate(stream, 1):
                    if number == line:
                        raw = text.rstrip("\r\n")
                        break
                else:
                    return None
        except (OSError, UnicodeError, ValueError):
            return None
        if column > len(raw):
            return None
        if any(display_url(match.group(0)) != match.group(0) for match in _URL.finditer(raw)):
            # No mover el cursor sobre una línea redactada ni revelar sus secretos.
            return None
        gutter = f"{line} {'|' if self.ascii else '│'} "
        available = max(8, self.console.width - len(gutter) - 6)
        start, end = max(0, column - available), min(len(raw), column + available)
        left = self._text(raw[start:column]).plain
        right = self._text(raw[column:end]).plain
        cropped = start > 0
        while left and Text(left).cell_len > available // 2:
            left = left[1:]
            cropped = True
        prefix = ("..." if self.ascii else "…") if cropped else ""
        visible = Text(prefix + left + right)
        self._truncate(visible, available)
        caret = " " * (len(str(line)) + 1) + ("| " if self.ascii else "│ ")
        caret += " " * Text(prefix + left).cell_len + "^"
        return Group(self._text(gutter) + visible, self._text(caret, "red"))

    def execution(self, plan, result, *, verbose=False, preview=10):
        self._section("02 — Resumen de ejecución")
        table = self._table("Indicador", "Resultado")
        table.columns[1].justify = "right"
        table.columns[1].no_wrap = True
        rows = [("Páginas procesadas", result.total_pages_processed)]
        rows.append(("Registros extraídos (todas las fuentes)" if plan.sources else "Registros extraídos", result.total_extracted_count))
        if plan.sources or verbose:
            rows.append(("Registros de fuente inicial", result.base_count))
        if plan.joins or verbose:
            rows.append(("Registros posteriores a JOIN", result.joined_count))
        if plan.filter_expression is not None or verbose:
            rows.extend((("Conservados tras WHERE", result.filtered_count), ("Descartados por WHERE", result.where_discarded_count)))
        if plan.group_by or plan.aggregates:
            rows.append(("Grupos generados", result.grouped_count))
            if plan.aggregates:
                rows.append(("Agregaciones definidas", len(plan.aggregates)))
        if plan.having_expression is not None or (verbose and result.grouped_count is not None):
            rows.extend((("Grupos conservados tras HAVING", result.having_count), ("Grupos descartados por HAVING", result.having_discarded_count)))
        if plan.projection is not None or verbose:
            rows.append(("Registros tras SELECT", result.projected_count))
        if plan.distinct or verbose:
            rows.extend((("Conservados tras DISTINCT", result.distinct_count), ("Duplicados eliminados", result.duplicates_removed)))
        if plan.offset or verbose:
            rows.append(("Omitidos por OFFSET", result.offset_skipped))
        if plan.limit is not None or verbose:
            rows.append(("Descartados por LIMIT", result.limit_removed))
        rows.extend((("Peticiones HTTP", result.total_http_requests),
                     ("Bytes descargados", result.total_downloaded_bytes),
                     ("Registros exportados", result.exported_count)))
        for label, value in rows:
            table.add_row(self._text(label), self._text(value))
        self._print(table)
        if verbose:
            self._print(self._text(
                f"Presupuesto por ejecución: {MAX_TOTAL_PAGES} páginas, {MAX_HTTP_REQUESTS} solicitudes, {MAX_TOTAL_BYTES} bytes de datos.", "dim"))
        paginated = plan.pagination is not None or any(source.pagination is not None for source in plan.sources)
        if plan.sources or paginated or verbose:
            self._navigation(plan, result, verbose=verbose)
        if plan.joins:
            self._joins(result)
        if preview:
            self.preview(plan, result, limit=max(0, min(100, preview)))
        rows = [self._text(f"Archivo: {self._path(result.output_path)}"), self._text(f"Formato: {plan.export_format}"),
                self._text(f"Registros exportados: {result.exported_count}")]
        if verbose:
            rows.append(self._text(f"Ruta absoluta: {self._path(result.output_path, absolute=True)}", "dim"))
        self._print(Panel(Group(*rows), title=self._text("EJECUCIÓN COMPLETADA", "bold green"),
                          box=self.panel_box, border_style="green", expand=False))

    def _navigation(self, plan, result, *, verbose):
        self._print(self._text("Fuentes y navegación", "bold cyan"))
        table = self._table("Fuente", "Páginas", "Registros", "Finalización")
        table.columns[1].justify = table.columns[2].justify = "right"
        for name, summary in result.source_navigation.items():
            table.add_row(self._text(name), self._text(summary.pages_processed), self._text(summary.records_extracted),
                          self._text(_STOP_REASONS.get(summary.stop_reason, summary.stop_reason)))
        if result.source_navigation:
            table.add_row(self._text("Total", "bold"), self._text(result.total_pages_processed, "bold"),
                          self._text(result.total_extracted_count, "bold"), Text())
            self._print(table)
        for name, pages in result.page_statistics.items():
            if not verbose:
                counts = " · ".join(f"{page.page_number}: {page.records_extracted}" for page in pages)
                self._print(self._text(f"Registros por página en {name}: {counts}", "dim"))
                continue
            details = self._table("Página", "Solicitada", "Efectiva", "Registros", "Bytes", title=f"Páginas de {name}")
            for column in (details.columns[0], details.columns[3], details.columns[4]):
                column.justify = "right"
                column.no_wrap = True
            for page in pages:
                details.add_row(self._text(page.page_number), self._text(display_url(page.requested_url)),
                                self._text(display_url(page.final_url)), self._text(page.records_extracted), self._text(page.byte_count))
            self._print(details)

    def _joins(self, result):
        self._print(self._text("Operaciones relacionales", "bold cyan"))
        for index, join in enumerate(result.join_counts, 1):
            table = self._table("Indicador", "Filas", title=f"Unión {index}: {join.join_type} JOIN {join.source_name}")
            table.columns[1].justify = "right"
            for label, value in (("Filas del conjunto izquierdo", join.left_count), ("Filas de fuente derecha", join.right_count),
                                 ("Izquierda con coincidencia", join.matched_left_count), ("Izquierda sin coincidencia", join.unmatched_left_count),
                                 ("Resultado de la unión", join.result_count)):
                table.add_row(self._text(label), self._text(value))
            self._print(table)

    def preview(self, plan, result, *, limit=10):
        self._section("03 — Vista previa de resultados")
        if not result.records:
            self._print(self._text("No se encontraron registros que cumplan las condiciones de la consulta.", "dim"))
            return
        try:
            columns, types = output_columns(plan), output_types(plan)
        except (FetchucciniRuntimeError, KeyError, ValueError, TypeError) as error:
            self._print(self._text(f"No se pudo mostrar la vista previa: {error}", "yellow"))
            return
        records = result.records[:limit]
        count = max(1, (self.console.width - 6) // 12)
        groups = [columns[index:index + count] for index in range(0, len(columns), count)]
        if len(groups) > 1:
            self._print(self._text("Vista dividida por columnas para ajustarse a la terminal.", "dim"))
        truncated = False
        rounded = False
        for group_index, names in enumerate(groups):
            table = Table(box=self.table_box, header_style="bold cyan", border_style="dim", padding=(0, 1))
            table.add_column(self._text("#"), justify="right", no_wrap=True)
            for name in names:
                actual = [record.get(name) for record in records if record.get(name) is not None]
                numeric = types.get(name) == "NUMBER" or (actual and all(type(value) in {int, float} for value in actual))
                table.add_column(self._text(name), justify="right" if numeric else "left", overflow="fold", no_wrap=bool(numeric))
            max_cell = max(16, (self.console.width - 6) // max(1, len(names)) * 3)
            for index, record in enumerate(records, 1):
                row = [self._text(index, "dim")]
                for name in names:
                    value = record.get(name)
                    text = self._text(format_value(value), "dim italic" if value is None else "")
                    if type(value) is float and math.isfinite(value) and float(format_value(value)) != value:
                        rounded = True
                    if isinstance(value, str) and text.cell_len > max_cell:
                        self._truncate(text, max_cell)
                        truncated = True
                    row.append(text)
                table.add_row(*row)
            if len(groups) > 1:
                table.title = self._text(f"Columnas {group_index * count + 1}–{group_index * count + len(names)} de {len(columns)}", "dim")
            self._print(table)
        self._print(self._text(f"Mostrando {len(records)} de {result.exported_count} registros exportados.", "dim"))
        if truncated or len(records) < result.exported_count:
            self._print(self._text("Consulta el archivo generado para acceder a todos los datos completos.", "dim"))
        if rounded:
            self._print(self._text("Los decimales se redondean solo en esta vista. El archivo conserva los valores originales.", "dim"))

    def activity(self, message):
        stream_is_tty = getattr(self.console.file, "isatty", lambda: False)()
        if self.console.is_terminal and not self.console.is_dumb_terminal and stream_is_tty:
            return self.console.status(self._text(message), spinner="line" if self.ascii else "dots", spinner_style="cyan")
        return nullcontext()
