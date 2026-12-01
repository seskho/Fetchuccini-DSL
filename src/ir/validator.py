"""Esquema FIR v1 y reglas del lenguaje, sin importar componentes de ANTLR."""

import json
import math

from src.domain_validation import (
    validate_comparison, validate_declared_type,
    validate_extractor, validate_identifier, validate_operator,
    validate_selector, validate_source_url,
)
from src.ir.errors import IRValidationError
from src.ir.models import (
    AndExpression, Comparison, ExecutionPlan, FieldPlan, Identifier,
    NumberLiteral, OrExpression, StringLiteral,
)
from src.output_paths import validate_export_path


IR_VERSION = 1
MAX_IR_BYTES = 5 * 1024 * 1024
MAX_PLAN_DEPTH = 128
MAX_PLAN_NODES = 100_000

_OPERANDS = {"Identifier", "StringLiteral", "NumberLiteral"}
_FILTERS = {"Comparison", "AndExpression", "OrExpression"}
_NODE_CLASSES = {
    cls.__name__: cls for cls in (
        ExecutionPlan, FieldPlan, Comparison, AndExpression, OrExpression,
        Identifier, StringLiteral, NumberLiteral,
    )
}
_CLASS_NAMES = {value: key for key, value in _NODE_CLASSES.items()}
_SCHEMAS = {
    "ExecutionPlan": {
        "source_url": "string", "each_selector": "optional_string", "fields": "fields",
        "filter_expression": "filter", "export_format": "string", "export_path": "string",
    },
    "FieldPlan": {
        "alias": "string", "extractor_type": "string", "selector": "string",
        "extractor_argument": "optional_string", "declared_type": "string",
        "line": "position", "column": "position",
    },
    "Comparison": {
        "left": "operand", "operator": "string", "right": "operand",
        "line": "position", "column": "position",
    },
    "AndExpression": {"operands": "operands"},
    "OrExpression": {"operands": "operands"},
    "Identifier": {"name": "string"},
    "StringLiteral": {"value": "string"},
    "NumberLiteral": {"value": "number"},
}


def _fail(code, message, path):
    raise IRValidationError(code, message, path)


def _check_string(value, path):
    if type(value) is not str:
        _fail("IR03", "Se esperaba una cadena JSON.", path)
    try:
        value.encode("utf-8")
    except UnicodeError as error:
        raise IRValidationError("IR03", "La cadena contiene Unicode no válido para UTF-8.", path) from error


def _check_number(value, path):
    if type(value) not in {int, float}:
        _fail("IR03", "Se esperaba un número; los booleanos no son NUMBER.", path)
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        _fail("IR03", "Los números FIR deben ser finitos.", path)


def _validate_tree(root, *, encoded):
    """Recorre iterativamente nodos tipados: raíz=1; listas no agregan niveles."""
    pending = [(root, "plan", {"ExecutionPlan"}, 1)]
    count = 0
    while pending:
        node, path, allowed, depth = pending.pop()
        count += 1
        if count > MAX_PLAN_NODES:
            _fail("IR05", f"El plan supera {MAX_PLAN_NODES} nodos.", path)
        if depth > MAX_PLAN_DEPTH:
            _fail("IR05", f"El plan supera {MAX_PLAN_DEPTH} niveles de nodos.", path)
        if encoded:
            if type(node) is not dict:
                _fail("IR03", "Se esperaba un objeto de nodo JSON.", path)
            for key in node:
                _check_string(key, path)
            name = node.get("node")
            if type(name) is not str or name not in _SCHEMAS:
                _fail("IR03", "Etiqueta de nodo ausente o desconocida.", path + ".node")
        else:
            name = _CLASS_NAMES.get(type(node))
            if name is None:
                _fail("IR03", "Se esperaba una dataclass admitida por FIR v1.", path)
        if name not in allowed:
            _fail("IR03", f"El nodo {name} no está permitido en esta posición.", path)
        schema = _SCHEMAS[name]
        if encoded:
            expected = set(schema) | {"node"}
            actual = set(node)
            if actual != expected:
                missing = sorted(expected - actual)
                unknown = sorted(str(key) for key in actual - expected)
                detail = f"Faltan propiedades: {', '.join(missing)}." if missing else ""
                if unknown:
                    detail += f" Propiedades desconocidas: {', '.join(unknown)}."
                _fail("IR03", detail.strip(), path)
        for key, kind in schema.items():
            child_path = path + "." + key
            try:
                value = node[key] if encoded else getattr(node, key)
            except AttributeError as error:
                raise IRValidationError("IR03", "Falta una propiedad obligatoria del nodo.", child_path) from error
            if kind in {"string", "optional_string"}:
                if kind == "optional_string" and value is None:
                    continue
                _check_string(value, child_path)
            elif kind == "position":
                if type(value) is not int or value < 0:
                    _fail("IR03", "La posición debe ser un entero no negativo.", child_path)
            elif kind == "number":
                _check_number(value, child_path)
            elif kind == "operand":
                pending.append((value, child_path, _OPERANDS, depth + 1))
            elif kind == "filter":
                if value is not None:
                    pending.append((value, child_path, _FILTERS, depth + 1))
            else:
                sequence_type = list if encoded else tuple
                if type(value) is not sequence_type:
                    _fail("IR03", f"Se esperaba {'una lista JSON' if encoded else 'una tupla'}.", child_path)
                if kind == "operands" and len(value) < 2:
                    _fail("IR03", "AND y OR requieren al menos dos operandos.", child_path)
                allowed_children = {"FieldPlan"} if kind == "fields" else _FILTERS
                # El presupuesto se comprueba antes de ampliar una secuencia enorme.
                if count + len(pending) + len(value) > MAX_PLAN_NODES:
                    _fail("IR05", f"El plan supera {MAX_PLAN_NODES} nodos.", child_path)
                pending.extend(
                    (value[index], f"{child_path}[{index}]", allowed_children, depth + 1)
                    for index in range(len(value) - 1, -1, -1)
                )


def validate_document(data) -> None:
    """Comprueba el envoltorio y el esquema JSON exacto antes de reconstruir nodos."""
    if type(data) is not dict:
        _fail("IR03", "El documento FIR debe ser un objeto JSON.", "")
    for key in data:
        _check_string(key, "")
    if set(data) != {"ir_version", "plan"}:
        _fail("IR03", "El documento requiere únicamente ir_version y plan.", "")
    if type(data["ir_version"]) is not int or data["ir_version"] != IR_VERSION:
        _fail("IR02", "La versión FIR debe ser el entero 1.", "ir_version")
    _validate_tree(data["plan"], encoded=True)
    # Para la API de diccionarios se mide su representación JSON compacta.
    # load_plan comprueba además el tamaño real del archivo, incluidos espacios.
    total = 0
    try:
        encoder = json.JSONEncoder(ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        for chunk in encoder.iterencode(data):
            total += len(chunk.encode("utf-8"))
            if total > MAX_IR_BYTES:
                _fail("IR05", f"El FIR supera {MAX_IR_BYTES} bytes.", "")
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó un límite de recursión al validar el JSON.") from error


def _apply(function, *arguments, path):
    try:
        function(*arguments)
    except (ValueError, OverflowError, RecursionError) as error:
        rule = getattr(error, "code", None)
        message = f"Regla {rule}: {error}" if rule else str(error)
        raise IRValidationError("IR04", message, path) from error


def _validate_semantics(plan):
    _apply(validate_source_url, plan.source_url, path="plan.source_url")
    if plan.each_selector is not None:
        _apply(validate_selector, plan.each_selector, path="plan.each_selector")
    if not plan.fields:
        _fail("IR04", "EXTRACT requiere al menos un campo.", "plan.fields")
    symbols = {}
    for index, field in enumerate(plan.fields):
        path = f"plan.fields[{index}]"
        _apply(validate_identifier, field.alias, path=path + ".alias")
        if field.alias in symbols:
            _fail("IR04", f"Regla S01: el alias '{field.alias}' está duplicado.", path + ".alias")
        symbols[field.alias] = field.declared_type
        _apply(validate_selector, field.selector, path=path + ".selector")
        _apply(validate_declared_type, field.declared_type, path=path + ".declared_type")
        extractor_path = ".extractor_type" if field.extractor_type not in {"text", "attr", "regex"} else ".extractor_argument"
        _apply(validate_extractor, field.extractor_type, field.extractor_argument, path=path + extractor_path)
    export_path = "plan.export_format" if plan.export_format not in {"JSON", "CSV"} else "plan.export_path"
    _apply(validate_export_path, plan.export_path, plan.export_format, path=export_path)
    pending = [(plan.filter_expression, "plan.filter_expression")]
    while pending:
        expression, path = pending.pop()
        if expression is None:
            continue
        if type(expression) in {AndExpression, OrExpression}:
            pending.extend((child, f"{path}.operands[{index}]") for index, child in enumerate(expression.operands))
            continue
        operand_types = []
        literal_strings = []
        for side in ("left", "right"):
            operand = getattr(expression, side)
            if type(operand) is Identifier:
                if operand.name not in symbols:
                    _fail("IR04", f"Regla S02: el identificador '{operand.name}' no fue declarado.", path + "." + side)
                operand_types.append(symbols[operand.name])
                literal_strings.append(None)
            else:
                operand_types.append("NUMBER" if type(operand) is NumberLiteral else "STRING")
                literal_strings.append(operand.value if type(operand) is StringLiteral else None)
        _apply(validate_operator, expression.operator, path=path + ".operator")
        _apply(validate_comparison, expression.operator, *operand_types, *literal_strings, path=path)


def validate_plan(plan) -> None:
    """Valida estructura y semántica de dataclasses antes de cualquier efecto externo."""
    try:
        _validate_tree(plan, encoded=False)
        _validate_semantics(plan)
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó un límite de recursión al validar el plan.", "plan") from error
