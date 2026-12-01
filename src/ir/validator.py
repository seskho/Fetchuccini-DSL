"""Esquemas FIR v1/v2 y reglas de dominio independientes de ANTLR."""

import json
import math

from src.domain_validation import (
    validate_declared_type, validate_extractor, validate_identifier,
    validate_selector, validate_source_url,
)
from src.ir.errors import IRValidationError
from src.ir.models import (
    AndExpression, Comparison, ContainsExpression, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, Identifier, InExpression, IsNullExpression,
    NotExpression, NumberLiteral, OrderItem, OrExpression, ProjectionItem, StringLiteral,
)
from src.output_paths import validate_export_path


IR_VERSION = 2
SUPPORTED_IR_VERSIONS = frozenset({1, 2})
MAX_IR_BYTES = 5 * 1024 * 1024
MAX_PLAN_DEPTH = 128
MAX_PLAN_NODES = 100_000

_OPERANDS = {"Identifier", "StringLiteral", "NumberLiteral"}
_FILTERS_V1 = {"Comparison", "AndExpression", "OrExpression"}
_FILTERS_V2 = _FILTERS_V1 | {"NotExpression", "InExpression", "ContainsExpression", "IsNullExpression"}
_V2_CLASSES = {
    FunctionCall, DerivedFieldPlan, ProjectionItem, OrderItem,
    NotExpression, InExpression, ContainsExpression, IsNullExpression,
}
_NODE_CLASSES = {
    cls.__name__: cls for cls in (
        ExecutionPlan, FieldPlan, Comparison, AndExpression, OrExpression,
        Identifier, StringLiteral, NumberLiteral, FunctionCall, DerivedFieldPlan,
        ProjectionItem, OrderItem, NotExpression, InExpression, ContainsExpression,
        IsNullExpression,
    )
}
_CLASS_NAMES = {value: key for key, value in _NODE_CLASSES.items()}
_SCHEMAS_V1 = {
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
    "AndExpression": {"operands": "filters"},
    "OrExpression": {"operands": "filters"},
    "Identifier": {"name": "string"},
    "StringLiteral": {"value": "string"},
    "NumberLiteral": {"value": "number"},
}
_SCHEMAS_V2 = {
    **_SCHEMAS_V1,
    "ExecutionPlan": {
        **_SCHEMAS_V1["ExecutionPlan"],
        "derived_fields": "derived_fields", "projection": "projection",
        "distinct": "boolean", "order_by": "order_by", "limit": "optional_integer",
        "offset": "integer",
    },
    "FunctionCall": {
        "name": "string", "arguments": "arguments", "line": "position", "column": "position",
    },
    "DerivedFieldPlan": {
        "alias": "string", "expression": "value_expression", "inferred_type": "string",
        "line": "position", "column": "position",
    },
    "ProjectionItem": {
        "source_name": "string", "output_name": "string", "line": "position", "column": "position",
    },
    "OrderItem": {
        "field_name": "string", "direction": "string", "line": "position", "column": "position",
    },
    "NotExpression": {"operand": "required_filter"},
    "InExpression": {
        "operand": "operand", "values": "literal_values", "line": "position", "column": "position",
    },
    "ContainsExpression": {
        "left": "operand", "right": "operand", "line": "position", "column": "position",
    },
    "IsNullExpression": {
        "operand": "operand", "negated": "boolean", "line": "position", "column": "position",
    },
}
MAX_NODE_PROPERTIES = max(len(schema) + 1 for schema in _SCHEMAS_V2.values())


def _fail(code, message, path):
    raise IRValidationError(code, message, path)


def _check_version(version):
    if type(version) is not int or version not in SUPPORTED_IR_VERSIONS:
        _fail("IR02", "La versión FIR debe ser el entero 1 o 2.", "ir_version")


def node_schema(name, version):
    """Registro explícito compartido con el serializador; nunca importa nombres JSON."""
    return (_SCHEMAS_V1 if version == 1 else _SCHEMAS_V2)[name]


def _uses_v2_features(plan):
    """Reconoce extensiones sin recursión ni confiar en truthiness de tipos inválidos."""
    for name in ("derived_fields", "order_by"):
        value = getattr(plan, name)
        if type(value) is not tuple or value:
            return True
    if plan.projection is not None or plan.limit is not None:
        return True
    if type(plan.distinct) is not bool or plan.distinct:
        return True
    if type(plan.offset) is not int or plan.offset != 0:
        return True
    pending = [(plan.filter_expression, 2)]
    count = 0
    while pending:
        expression, depth = pending.pop()
        if expression is None:
            continue
        count += 1
        if count > MAX_PLAN_NODES or depth > MAX_PLAN_DEPTH:
            _fail("IR05", "El plan supera el presupuesto de nodos o profundidad.", "plan.filter_expression")
        if type(expression) in _V2_CLASSES:
            return True
        if type(expression) in {AndExpression, OrExpression} and type(expression.operands) is tuple:
            if count + len(pending) + len(expression.operands) > MAX_PLAN_NODES:
                _fail("IR05", f"El plan supera {MAX_PLAN_NODES} nodos.", "plan.filter_expression")
            pending.extend((child, depth + 1) for child in expression.operands)
    return False


def plan_version(plan):
    """Preserva la versión cargada; planes nuevos seleccionan v2 solo con extensiones."""
    if type(plan) is not ExecutionPlan:
        return 1  # La validación estructural informa el nodo incorrecto.
    metadata = plan.ir_version
    if metadata is not None:
        _check_version(metadata)
    uses_v2 = _uses_v2_features(plan)
    if metadata == 1 and uses_v2:
        _fail("IR03", "Un plan marcado como FIR v1 contiene operaciones exclusivas de v2.", "plan.ir_version")
    return metadata if metadata is not None else (2 if uses_v2 else 1)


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


def _validate_tree(root, *, encoded, version):
    """Recorrido iterativo: la raíz vale 1; se cuentan nodos, no listas envolventes."""
    schemas = _SCHEMAS_V1 if version == 1 else _SCHEMAS_V2
    filters = _FILTERS_V1 if version == 1 else _FILTERS_V2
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
            if type(name) is not str or name not in schemas:
                _fail("IR03", f"Etiqueta de nodo ausente o desconocida para FIR v{version}.", path + ".node")
        else:
            name = _CLASS_NAMES.get(type(node))
            if name not in schemas:
                _fail("IR03", f"Se esperaba una dataclass admitida por FIR v{version}.", path)
        if name not in allowed:
            _fail("IR03", f"El nodo {name} no está permitido en esta posición.", path)
        schema = schemas[name]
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
            elif kind in {"position", "integer", "optional_integer"}:
                if kind == "optional_integer" and value is None:
                    continue
                if type(value) is not int or (kind == "position" and value < 0):
                    _fail("IR03", "Se esperaba un entero válido y no booleano.", child_path)
            elif kind == "boolean":
                if type(value) is not bool:
                    _fail("IR03", "Se esperaba un booleano JSON.", child_path)
            elif kind == "number":
                _check_number(value, child_path)
            elif kind in {"operand", "value_expression"}:
                allowed_value = _OPERANDS | ({"FunctionCall"} if kind == "value_expression" else set())
                pending.append((value, child_path, allowed_value, depth + 1))
            elif kind in {"filter", "required_filter"}:
                if value is None and kind == "filter":
                    continue
                pending.append((value, child_path, filters, depth + 1))
            else:
                if kind == "projection" and value is None:
                    continue
                sequence_type = list if encoded else tuple
                if type(value) is not sequence_type:
                    _fail("IR03", f"Se esperaba {'una lista JSON' if encoded else 'una tupla'}.", child_path)
                minimum = 2 if kind == "filters" else (1 if kind in {"projection", "literal_values"} else 0)
                if len(value) < minimum:
                    _fail("IR03", f"La secuencia requiere al menos {minimum} elemento(s).", child_path)
                allowed_children = {
                    "fields": {"FieldPlan"}, "derived_fields": {"DerivedFieldPlan"},
                    "projection": {"ProjectionItem"}, "order_by": {"OrderItem"},
                    "arguments": _OPERANDS | {"FunctionCall"},
                    "literal_values": {"StringLiteral", "NumberLiteral"}, "filters": filters,
                }[kind]
                if count + len(pending) + len(value) > MAX_PLAN_NODES:
                    _fail("IR05", f"El plan supera {MAX_PLAN_NODES} nodos.", child_path)
                pending.extend(
                    (value[index], f"{child_path}[{index}]", allowed_children, depth + 1)
                    for index in range(len(value) - 1, -1, -1)
                )


def validate_document(data) -> None:
    """Comprueba envoltorio exacto, versión y esquema antes de reconstruir nodos."""
    if type(data) is not dict:
        _fail("IR03", "El documento FIR debe ser un objeto JSON.", "")
    for key in data:
        _check_string(key, "")
    if set(data) != {"ir_version", "plan"}:
        _fail("IR03", "El documento requiere únicamente ir_version y plan.", "")
    version = data["ir_version"]
    _check_version(version)
    _validate_tree(data["plan"], encoded=True, version=version)
    total = 0
    try:
        encoder = json.JSONEncoder(ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        for chunk in encoder.iterencode(data):
            total += len(chunk.encode("utf-8"))
            if total > MAX_IR_BYTES:
                _fail("IR05", f"El FIR supera {MAX_IR_BYTES} bytes.", "")
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó un límite de recursión al validar el JSON.") from error


def _apply(function, *arguments, path, **options):
    try:
        function(*arguments, **options)
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó un límite de recursión de validación.", path) from error
    except (ValueError, OverflowError) as error:
        rule = getattr(error, "code", None)
        message = f"Regla {rule}: {error}" if rule else str(error)
        raise IRValidationError("IR04", message, getattr(error, "path", "") or path) from error


def _validate_semantics(plan, version):
    _apply(validate_source_url, plan.source_url, path="plan.source_url")
    if plan.each_selector is not None:
        _apply(validate_selector, plan.each_selector, path="plan.each_selector")
    if not plan.fields:
        _fail("IR04", "EXTRACT requiere al menos un campo.", "plan.fields")
    symbols = set()
    for index, field in enumerate(plan.fields):
        path = f"plan.fields[{index}]"
        _apply(validate_identifier, field.alias, version=version, path=path + ".alias")
        if field.alias in symbols:
            _fail("IR04", f"Regla S01: el alias '{field.alias}' está duplicado.", path + ".alias")
        symbols.add(field.alias)
        _apply(validate_selector, field.selector, path=path + ".selector")
        _apply(validate_declared_type, field.declared_type, path=path + ".declared_type")
        extractor_path = ".extractor_type" if field.extractor_type not in {"text", "attr", "regex"} else ".extractor_argument"
        _apply(validate_extractor, field.extractor_type, field.extractor_argument, path=path + extractor_path)
    export_path = "plan.export_format" if plan.export_format not in {"JSON", "CSV"} else "plan.export_path"
    _apply(validate_export_path, plan.export_path, plan.export_format, path=export_path)
    # Se comparte la misma semántica progresiva de DERIVE/WHERE/SELECT/ORDER/LIMIT
    # con el front-end, manteniendo las reglas históricas cuando version=1.
    from src.processing_validation import validate_processing_plan
    _apply(validate_processing_plan, plan, version=version, path="plan")


def validate_plan(plan) -> None:
    """Valida dataclasses y reglas de la versión seleccionada antes de efectos."""
    try:
        version = plan_version(plan)
        _validate_tree(plan, encoded=False, version=version)
        _validate_semantics(plan, version)
    except (AttributeError, TypeError) as error:
        raise IRValidationError("IR03", "El plan no conserva la estructura de dataclasses requerida.", "plan") from error
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó un límite de recursión al validar el plan.", "plan") from error
