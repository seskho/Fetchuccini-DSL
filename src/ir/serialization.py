"""Carga y exportación seguras de FIR v1: JSON tipado, UTF-8 y recursos acotados."""

from dataclasses import fields, is_dataclass, replace
import json
import math
from pathlib import Path

from src.ir.errors import IRValidationError
from src.ir.models import (
    AndExpression, Comparison, ExecutionPlan, FieldPlan, Identifier,
    NumberLiteral, OrExpression, StringLiteral,
)
from src.ir.validator import (
    IR_VERSION, MAX_IR_BYTES, MAX_PLAN_DEPTH, MAX_PLAN_NODES,
    validate_document, validate_plan,
)
from src.runtime.exporter import export_records


def plan_to_dict(plan):
    """Serializa todas las propiedades de un plan válido de manera determinista."""
    validate_plan(plan)

    def encode(value):
        if is_dataclass(value):
            return {"node": type(value).__name__,
                    **{field.name: encode(getattr(value, field.name)) for field in fields(value)}}
        if isinstance(value, (tuple, list)):
            return [encode(item) for item in value]
        return value

    try:
        document = {"ir_version": IR_VERSION, "plan": encode(plan)}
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


def _decode_node(node):
    """Reconstrucción explícita: ningún nombre de nodo controla importaciones."""
    name = node["node"]
    if name == "ExecutionPlan":
        return ExecutionPlan(
            source_url=node["source_url"], each_selector=node["each_selector"],
            fields=tuple(_decode_node(field) for field in node["fields"]),
            filter_expression=_decode_node(node["filter_expression"]) if node["filter_expression"] is not None else None,
            export_format=node["export_format"], export_path=node["export_path"],
        )
    if name == "FieldPlan":
        return FieldPlan(**{key: value for key, value in node.items() if key != "node"})
    if name == "Comparison":
        return Comparison(
            _decode_node(node["left"]), node["operator"], _decode_node(node["right"]),
            node["line"], node["column"],
        )
    if name in {"AndExpression", "OrExpression"}:
        cls = AndExpression if name == "AndExpression" else OrExpression
        return cls(tuple(_decode_node(operand) for operand in node["operands"]))
    if name == "Identifier":
        return Identifier(node["name"])
    if name == "StringLiteral":
        return StringLiteral(node["value"])
    return NumberLiteral(node["value"])


def plan_from_dict(data):
    """Comprueba el esquema y las reglas S01-S08, y reconstruye las dataclasses."""
    try:
        validate_document(data)
        plan = _decode_node(data["plan"])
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
            if len(value.pairs) > 9:
                raise IRValidationError("IR03", "El objeto contiene demasiadas propiedades para FIR v1.", path)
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
