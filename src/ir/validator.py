"""Esquemas FIR v1-v4 y reglas de dominio independientes de ANTLR."""

import json
import math

from src.domain_validation import (
    validate_declared_type, validate_extractor, validate_identifier,
    validate_selector, validate_source_url,
)
from src.ir.errors import IRValidationError
from src.ir.models import (
    AggregateCall, AggregateFieldPlan, AndExpression, Comparison, ContainsExpression, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, Identifier, InExpression, IsNullExpression,
    GroupKeyPlan, JoinPlan, NotExpression, NumberLiteral, OrderItem, OrExpression, ProjectionItem,
    PaginationPlan, QualifiedIdentifier, SourcePlan, StringLiteral,
)
from src.output_paths import validate_export_path
from src.pagination_validation import validate_max_pages, validate_next_selector


IR_VERSION = 4
SUPPORTED_IR_VERSIONS = frozenset({1, 2, 3, 4})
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
_V3_CLASSES = {QualifiedIdentifier, SourcePlan, JoinPlan, GroupKeyPlan, AggregateCall, AggregateFieldPlan}
_NODE_CLASSES = {
    cls.__name__: cls for cls in (
        ExecutionPlan, FieldPlan, Comparison, AndExpression, OrExpression,
        Identifier, StringLiteral, NumberLiteral, FunctionCall, DerivedFieldPlan,
        ProjectionItem, OrderItem, NotExpression, InExpression, ContainsExpression,
        IsNullExpression, QualifiedIdentifier, SourcePlan, JoinPlan, GroupKeyPlan,
        AggregateCall, AggregateFieldPlan, PaginationPlan,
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
_SCHEMAS_V3 = {
    **_SCHEMAS_V2,
    "ExecutionPlan": {
        **_SCHEMAS_V2["ExecutionPlan"], "source_url": "optional_string",
        "sources": "sources", "base_source": "optional_string", "joins": "joins",
        "group_by": "group_by", "aggregates": "aggregates", "having_expression": "filter",
    },
    "QualifiedIdentifier": {"source": "string", "name": "string"},
    "SourcePlan": {
        "name": "string", "source_url": "string", "each_selector": "optional_string",
        "fields": "fields", "line": "position", "column": "position",
    },
    "JoinPlan": {
        "join_type": "string", "source_name": "string", "left_key": "reference", "right_key": "reference",
        "line": "position", "column": "position", "operator": "string",
    },
    "GroupKeyPlan": {
        "source_reference": "reference", "output_name": "string", "line": "position", "column": "position",
    },
    "AggregateCall": {
        "function_name": "string", "argument": "optional_reference", "count_all": "boolean",
        "line": "position", "column": "position",
    },
    "AggregateFieldPlan": {
        "alias": "string", "call": "aggregate_call", "inferred_type": "string",
        "line": "position", "column": "position",
    },
}
_SCHEMAS_V4 = {
    **_SCHEMAS_V3,
    "ExecutionPlan": {**_SCHEMAS_V3["ExecutionPlan"], "pagination": "optional_pagination"},
    "SourcePlan": {**_SCHEMAS_V3["SourcePlan"], "pagination": "optional_pagination"},
    "PaginationPlan": {
        "next_selector": "string", "max_pages": "integer", "line": "position", "column": "position",
    },
}
_SCHEMAS_BY_VERSION = {1: _SCHEMAS_V1, 2: _SCHEMAS_V2, 3: _SCHEMAS_V3, 4: _SCHEMAS_V4}
MAX_NODE_PROPERTIES = max(len(schema) + 1 for schema in _SCHEMAS_V4.values())


def _fail(code, message, path):
    raise IRValidationError(code, message, path)


def _check_version(version):
    if type(version) is not int or version not in SUPPORTED_IR_VERSIONS:
        _fail("IR02", "La versión FIR debe ser el entero 1, 2, 3 o 4.", "ir_version")


def node_schema(name, version):
    """Registro explícito compartido con el serializador; nunca importa nombres JSON."""
    return _SCHEMAS_BY_VERSION[version][name]


def _required_version(plan):
    """No omite extensiones anidadas al seleccionar o preservar una versión."""
    minimum = 1
    for name in ("derived_fields", "order_by"):
        value = getattr(plan, name)
        if type(value) is not tuple or value:
            minimum = 2
    if plan.projection is not None or plan.limit is not None:
        minimum = 2
    if type(plan.distinct) is not bool or plan.distinct:
        minimum = 2
    if type(plan.offset) is not int or plan.offset != 0:
        minimum = 2
    for name in ("sources", "joins", "group_by", "aggregates"):
        value = getattr(plan, name)
        if type(value) is not tuple or value:
            minimum = 3
    if plan.base_source is not None or plan.having_expression is not None:
        minimum = 3
    pending = [(plan, 1)]
    count = 0
    while pending:
        node, depth = pending.pop()
        count += 1
        if count > MAX_PLAN_NODES or depth > MAX_PLAN_DEPTH:
            _fail("IR05", "El plan supera el presupuesto de nodos o profundidad.", "plan")
        if type(node) is PaginationPlan:
            minimum = 4
        elif type(node) in _V3_CLASSES:
            minimum = max(minimum, 3)
        if type(node) in _V2_CLASSES:
            minimum = max(minimum, 2)
        name = _CLASS_NAMES.get(type(node))
        if name is None:
            continue  # El esquema informará el tipo de nodo inválido.
        for key in _SCHEMAS_V4[name]:
            value = getattr(node, key)
            if key == "pagination" and value is not None:
                minimum = 4
            if type(value) in _CLASS_NAMES:
                pending.append((value, depth + 1))
            elif type(value) is tuple:
                if count + len(pending) + len(value) > MAX_PLAN_NODES:
                    _fail("IR05", f"El plan supera {MAX_PLAN_NODES} nodos.", "plan")
                pending.extend((child, depth + 1) for child in value if type(child) in _CLASS_NAMES)
    return minimum


def plan_version(plan):
    """Preserva metadata cargada y elige la versión mínima para planes nuevos."""
    if type(plan) is not ExecutionPlan:
        return 1  # La validación estructural informa el nodo incorrecto.
    metadata = plan.ir_version
    if metadata is not None:
        _check_version(metadata)
    minimum = _required_version(plan)
    if metadata is not None and metadata < minimum:
        _fail("IR03", f"Un plan marcado como FIR v{metadata} contiene operaciones que requieren v{minimum}.", "plan.ir_version")
    return metadata if metadata is not None else minimum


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
    schemas = _SCHEMAS_BY_VERSION[version]
    filters = _FILTERS_V1 if version == 1 else _FILTERS_V2
    references = {"Identifier", "QualifiedIdentifier"} if version >= 3 else {"Identifier"}
    operands = _OPERANDS | ({"QualifiedIdentifier"} if version >= 3 else set())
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
            elif kind == "optional_pagination":
                if value is not None:
                    pending.append((value, child_path, {"PaginationPlan"}, depth + 1))
            elif kind in {"operand", "value_expression", "reference", "optional_reference", "aggregate_call"}:
                if kind == "optional_reference" and value is None:
                    continue
                if kind in {"reference", "optional_reference"}:
                    allowed_value = references
                elif kind == "aggregate_call":
                    allowed_value = {"AggregateCall"}
                else:
                    allowed_value = operands | ({"FunctionCall"} if kind == "value_expression" else set())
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
                    "arguments": operands | {"FunctionCall"},
                    "literal_values": {"StringLiteral", "NumberLiteral"}, "filters": filters,
                    "sources": {"SourcePlan"}, "joins": {"JoinPlan"},
                    "group_by": {"GroupKeyPlan"}, "aggregates": {"AggregateFieldPlan"},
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


def _validate_extraction(source, path, version):
    """Cada SOURCE mantiene URL, selector y alias locales independientes."""
    _apply(validate_source_url, source.source_url, path=path + ".source_url")
    if version >= 4 and source.pagination is not None:
        pagination = source.pagination
        _apply(validate_next_selector, pagination.next_selector, path=path + ".pagination.next_selector")
        _apply(validate_max_pages, pagination.max_pages, path=path + ".pagination.max_pages")
    if source.each_selector is not None:
        _apply(validate_selector, source.each_selector, path=path + ".each_selector")
    if not source.fields:
        _fail("IR04", "EXTRACT requiere al menos un campo.", path + ".fields")
    symbols = set()
    for index, field in enumerate(source.fields):
        field_path = f"{path}.fields[{index}]"
        _apply(validate_identifier, field.alias, version=version, path=field_path + ".alias")
        if field.alias in symbols:
            _fail("IR04", f"Regla S01: el alias '{field.alias}' está duplicado.", field_path + ".alias")
        symbols.add(field.alias)
        _apply(validate_selector, field.selector, path=field_path + ".selector")
        _apply(validate_declared_type, field.declared_type, path=field_path + ".declared_type")
        extractor_path = ".extractor_type" if field.extractor_type not in {"text", "attr", "regex"} else ".extractor_argument"
        _apply(validate_extractor, field.extractor_type, field.extractor_argument, path=field_path + extractor_path)


def _validate_references(plan, version):
    """La cualificación pertenece a su nodo, nunca a un Identifier con puntos."""
    pending = [(plan, "plan")]
    while pending:
        node, path = pending.pop()
        if type(node) is Identifier:
            if "." in node.name:
                _fail("IR04", "Identifier requiere un nombre simple. Use QualifiedIdentifier para fuente.campo.", path + ".name")
            _apply(validate_identifier, node.name, version=version, path=path + ".name")
        elif type(node) is QualifiedIdentifier:
            _apply(validate_identifier, node.source, version=version, path=path + ".source")
            _apply(validate_identifier, node.name, version=version, path=path + ".name")
        for key in _SCHEMAS_BY_VERSION[version][_CLASS_NAMES[type(node)]]:
            value = getattr(node, key)
            child_path = path + "." + key
            if type(value) in _CLASS_NAMES:
                pending.append((value, child_path))
            elif type(value) is tuple:
                pending.extend((child, f"{child_path}[{index}]") for index, child in enumerate(value))


def _validate_semantics(plan, version):
    if version >= 3 and plan.sources:
        if version >= 4 and plan.pagination is not None:
            _fail("IR04", "Regla S20: SOURCE no admite paginación tradicional simultánea.", "plan.pagination")
        for index, source in enumerate(plan.sources):
            _validate_extraction(source, f"plan.sources[{index}]", version)
    elif version < 3 or plan.source_url is not None:
        _validate_extraction(plan, "plan", version)
    export_path = "plan.export_format" if plan.export_format not in {"JSON", "CSV"} else "plan.export_path"
    _apply(validate_export_path, plan.export_path, plan.export_format, path=export_path)
    if version >= 3:
        _validate_references(plan, version)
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
