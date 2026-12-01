"""Carga y exportación seguras de FIR v1-v4 con modelos tipados y límites."""

from dataclasses import is_dataclass, replace
import json
import math
from pathlib import Path

from src.ir.errors import IRValidationError
from src.ir.models import (
    AggregateCall, AggregateFieldPlan, AndExpression, Comparison, ContainsExpression, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, Identifier, InExpression, IsNullExpression,
    GroupKeyPlan, JoinPlan, NotExpression, NumberLiteral, OrderItem, OrExpression,
    PaginationPlan, ProjectionItem, QualifiedIdentifier, SourcePlan, StringLiteral,
)
from src.ir.validator import (
    MAX_IR_BYTES, MAX_PLAN_DEPTH, MAX_PLAN_NODES, MAX_NODE_PROPERTIES,
    node_schema, plan_version, validate_document, validate_plan,
)
from src.runtime.exporter import export_records


def plan_to_dict(plan):
    """Serializa todas las propiedades de un plan válido de manera determinista."""
    validate_plan(plan)
    version = plan_version(plan)

    def encode(value):
        if is_dataclass(value):
            name = type(value).__name__
            # Cada versión tiene propiedades exactas; ir_version es metadata
            # del objeto raíz en memoria y nunca una propiedad del nodo JSON.
            return {"node": name,
                    **{key: encode(getattr(value, key)) for key in node_schema(name, version)}}
        if isinstance(value, (tuple, list)):
            return [encode(item) for item in value]
        return value

    try:
        document = {"ir_version": version, "plan": encode(plan)}
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó un límite de recursión al serializar el plan.", "plan") from error
    validate_document(document)
    return document


def _check_export_size(document):
    """Cuenta los mismos bytes legibles que escribe exporter, sin crear archivos."""
    total = 1  # El exportador termina el JSON con un salto de línea.
    encoder = json.JSONEncoder(ensure_ascii=False, indent=2, allow_nan=False)
    try:
        for chunk in encoder.iterencode(document):
            total += len(chunk.encode("utf-8"))
            if total > MAX_IR_BYTES:
                raise IRValidationError("IR05", f"El FIR supera {MAX_IR_BYTES} bytes.")
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó un límite de recursión al serializar el FIR.") from error


def export_plan(plan, path, output_dir=None):
    """Escribe JSON atómico bajo outputs, con las mismas restricciones de rutas."""
    document = plan_to_dict(plan)
    _check_export_size(document)
    destination = replace(plan, export_path=path, export_format="JSON")
    return export_records(destination, document, output_dir)


def _decode_node(node, version):
    """Reconstrucción explícita: ningún nombre de nodo controla importaciones."""
    name = node["node"]
    if name == "ExecutionPlan":
        extensions = {}
        if version >= 2:
            extensions = {
                "derived_fields": tuple(_decode_node(field, version) for field in node["derived_fields"]),
                "projection": (
                    tuple(_decode_node(item, version) for item in node["projection"])
                    if node["projection"] is not None else None
                ),
                "distinct": node["distinct"],
                "order_by": tuple(_decode_node(item, version) for item in node["order_by"]),
                "limit": node["limit"], "offset": node["offset"],
            }
        if version >= 3:
            extensions.update(
                sources=tuple(_decode_node(source, version) for source in node["sources"]),
                base_source=node["base_source"],
                joins=tuple(_decode_node(join, version) for join in node["joins"]),
                group_by=tuple(_decode_node(key, version) for key in node["group_by"]),
                aggregates=tuple(_decode_node(item, version) for item in node["aggregates"]),
                having_expression=(
                    _decode_node(node["having_expression"], version)
                    if node["having_expression"] is not None else None
                ),
            )
        if version >= 4:
            extensions["pagination"] = _decode_node(node["pagination"], version) if node["pagination"] is not None else None
        return ExecutionPlan(
            source_url=node["source_url"], each_selector=node["each_selector"],
            fields=tuple(_decode_node(field, version) for field in node["fields"]),
            filter_expression=_decode_node(node["filter_expression"], version) if node["filter_expression"] is not None else None,
            export_format=node["export_format"], export_path=node["export_path"],
            ir_version=version, **extensions,
        )
    if name == "FieldPlan":
        return FieldPlan(**{key: value for key, value in node.items() if key != "node"})
    if name == "Comparison":
        return Comparison(
            _decode_node(node["left"], version), node["operator"], _decode_node(node["right"], version),
            node["line"], node["column"],
        )
    if name in {"AndExpression", "OrExpression"}:
        cls = AndExpression if name == "AndExpression" else OrExpression
        return cls(tuple(_decode_node(operand, version) for operand in node["operands"]))
    if name == "FunctionCall":
        return FunctionCall(node["name"], tuple(_decode_node(argument, version) for argument in node["arguments"]),
                            node["line"], node["column"])
    if name == "DerivedFieldPlan":
        return DerivedFieldPlan(node["alias"], _decode_node(node["expression"], version),
                                node["inferred_type"], node["line"], node["column"])
    if name == "ProjectionItem":
        return ProjectionItem(node["source_name"], node["output_name"], node["line"], node["column"])
    if name == "OrderItem":
        return OrderItem(node["field_name"], node["direction"], node["line"], node["column"])
    if name == "NotExpression":
        return NotExpression(_decode_node(node["operand"], version))
    if name == "InExpression":
        return InExpression(_decode_node(node["operand"], version),
                            tuple(_decode_node(value, version) for value in node["values"]),
                            node["line"], node["column"])
    if name == "ContainsExpression":
        return ContainsExpression(_decode_node(node["left"], version), _decode_node(node["right"], version),
                                  node["line"], node["column"])
    if name == "IsNullExpression":
        return IsNullExpression(_decode_node(node["operand"], version), node["negated"],
                                node["line"], node["column"])
    if name == "QualifiedIdentifier":
        return QualifiedIdentifier(node["source"], node["name"])
    if name == "SourcePlan":
        return SourcePlan(node["name"], node["source_url"], node["each_selector"],
                          tuple(_decode_node(field, version) for field in node["fields"]),
                          node["line"], node["column"],
                          pagination=(_decode_node(node["pagination"], version) if node.get("pagination") is not None else None))
    if name == "PaginationPlan":
        return PaginationPlan(node["next_selector"], node["max_pages"], node["line"], node["column"])
    if name == "JoinPlan":
        return JoinPlan(node["join_type"], node["source_name"],
                        _decode_node(node["left_key"], version), _decode_node(node["right_key"], version),
                        node["line"], node["column"], node["operator"])
    if name == "GroupKeyPlan":
        return GroupKeyPlan(_decode_node(node["source_reference"], version), node["output_name"],
                            node["line"], node["column"])
    if name == "AggregateCall":
        return AggregateCall(node["function_name"],
                             _decode_node(node["argument"], version) if node["argument"] is not None else None,
                             node["count_all"], node["line"], node["column"])
    if name == "AggregateFieldPlan":
        return AggregateFieldPlan(node["alias"], _decode_node(node["call"], version),
                                  node["inferred_type"], node["line"], node["column"])
    if name == "Identifier":
        return Identifier(node["name"])
    if name == "StringLiteral":
        return StringLiteral(node["value"])
    return NumberLiteral(node["value"])


def plan_from_dict(data):
    """Comprueba el esquema y las reglas S01-S08, y reconstruye las dataclasses."""
    try:
        validate_document(data)
        plan = _decode_node(data["plan"], data["ir_version"])
        validate_plan(plan)
        return plan
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó un límite de recursión al reconstruir el FIR.", "plan") from error


class _ObjectPairs:
    """Conserva claves repetidas hasta conocer la ruta completa de cada objeto."""

    def __init__(self, pairs):
        self.pairs = pairs


def _unpack_json(raw):
    """Convierte el JSON iterativamente, rechazando duplicados y Unicode inválido."""
    holder = [None]
    pending = [(raw, holder, 0, "")]
    while pending:
        value, parent, key, path = pending.pop()
        if type(value) is _ObjectPairs:
            result = {}
            parent[key] = result
            seen = set()
            children = []
            for child_key, child in value.pairs:
                try:
                    child_key.encode("utf-8")
                except UnicodeError as error:
                    raise IRValidationError("IR03", "Una clave JSON contiene Unicode no válido para UTF-8.", path) from error
                child_path = f"{path}.{child_key}" if path else child_key
                if child_key in seen:
                    raise IRValidationError("IR03", f"La clave JSON '{child_key}' está duplicada.", child_path)
                if len(seen) >= MAX_NODE_PROPERTIES:
                    raise IRValidationError("IR03", "El objeto contiene demasiadas propiedades para los esquemas FIR.", path)
                seen.add(child_key)
                children.append((child, result, child_key, child_path))
            pending.extend(reversed(children))
        elif type(value) is list:
            if len(value) > MAX_PLAN_NODES:
                raise IRValidationError("IR05", f"La lista supera el presupuesto de {MAX_PLAN_NODES} nodos.", path)
            result = [None] * len(value)
            parent[key] = result
            pending.extend((value[index], result, index, f"{path}[{index}]") for index in range(len(value) - 1, -1, -1))
        else:
            if type(value) is str:
                try:
                    value.encode("utf-8")
                except UnicodeError as error:
                    raise IRValidationError("IR03", "El JSON contiene Unicode no válido para UTF-8.", path) from error
            elif type(value) is float and not math.isfinite(value):
                raise IRValidationError("IR03", "Los números FIR deben ser finitos.", path)
            parent[key] = value
    return holder[0]


def _check_json_nesting(text):
    """Acota contenedores JSON antes del lector; el límite del plan se mide aparte."""
    depth = 0
    quoted = False
    escaped = False
    # Cada nodo lógico puede envolver un objeto y una lista de operandos.
    maximum = 2 * MAX_PLAN_DEPTH + 4
    for character in text:
        if quoted:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                quoted = False
        elif character == '"':
            quoted = True
        elif character in "[{":
            depth += 1
            if depth > maximum:
                raise IRValidationError("IR05", "El JSON supera el límite de anidamiento permitido.")
        elif character in "]}":
            depth -= 1


def load_plan(file_path):
    """Lee como máximo 5 MiB y valida completamente antes de devolver un plan."""
    try:
        with Path(file_path).open("rb") as stream:
            content = stream.read(MAX_IR_BYTES + 1)
    except (OSError, ValueError, TypeError) as error:
        raise IRValidationError("IR01", f"No se pudo leer el archivo FIR: {error}") from error
    if len(content) > MAX_IR_BYTES:
        raise IRValidationError("IR05", f"El FIR supera {MAX_IR_BYTES} bytes.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeError as error:
        raise IRValidationError("IR01", "El FIR no contiene texto UTF-8 válido.") from error
    _check_json_nesting(text)
    try:
        raw = json.loads(text, object_pairs_hook=_ObjectPairs)
    except RecursionError as error:
        raise IRValidationError("IR05", "Se alcanzó el límite de recursión del lector JSON.") from error
    except (json.JSONDecodeError, ValueError) as error:
        raise IRValidationError("IR01", f"El FIR contiene JSON malformado: {error}") from error
    return plan_from_dict(_unpack_json(raw))
