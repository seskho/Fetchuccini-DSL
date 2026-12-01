"""Validación de ámbitos y expresiones, compartida por el compilador y FIR."""

from dataclasses import dataclass
import re

from src.builtins import finite_number, round_precision, validate_function_arity
from src.domain_validation import (
    DomainValidationError, validate_comparison, validate_identifier,
    validate_number_literal, validate_operator,
)
from src.ir.models import (
    AndExpression, Comparison, ContainsExpression, FunctionCall, Identifier,
    InExpression, IsNullExpression, NotExpression, NumberLiteral, OrExpression, StringLiteral,
)


MAX_ROW_BOUND = 2_147_483_647


class ProcessingIssue(ValueError):
    def __init__(self, code, message, path, node=None):
        super().__init__(message)
        self.code = code
        self.path = path
        self.line = getattr(node, "line", 0)
        self.column = getattr(node, "column", 0)


@dataclass(frozen=True)
class ProcessingAnalysis:
    derived_types: dict[str, str]
    output_types: dict[str, str]
    issues: tuple[ProcessingIssue, ...]


def parse_row_bound(lexeme: str) -> int:
    """Valida un entero decimal sin depender de la conversión previa a float."""
    if re.fullmatch(r"[0-9]+", lexeme):
        digits = lexeme.lstrip("0") or "0"
        if len(digits) <= 10 and int(digits) <= MAX_ROW_BOUND:
            return int(digits)
    raise DomainValidationError(f"Se requiere un entero decimal entre 0 y {MAX_ROW_BOUND}.", "S09")


def _function_result(name, arguments, types):
    spec = validate_function_arity(name, len(arguments))
    if spec.argument_type != "ANY" and any(
        argument_type not in (spec.argument_type, "AUTO") for argument_type in types
    ):
        raise DomainValidationError(f"{name} requiere argumentos {spec.argument_type} o AUTO compatibles.", "S19")
    if name == "COALESCE":
        concrete = set(types) - {"AUTO"}
        if len(concrete) > 1:
            raise DomainValidationError("COALESCE requiere tipos conocidos compatibles.", "S19")
        return "AUTO" if "AUTO" in types else types[0]
    if name == "TO_NUMBER" and isinstance(arguments[0], StringLiteral):
        try:
            finite_number(arguments[0].value)
        except ValueError as error:
            raise DomainValidationError("TO_NUMBER requiere un literal convertible a NUMBER finito.", "S19") from error
    if name == "DIV" and isinstance(arguments[1], NumberLiteral) and arguments[1].value == 0:
        raise DomainValidationError("DIV no admite un divisor literal igual a cero.", "S19")
    if name == "ROUND" and len(arguments) == 2 and isinstance(arguments[1], NumberLiteral):
        try:
            round_precision(arguments[1].value)
        except ValueError as error:
            raise DomainValidationError(str(error), "S19") from error
    return spec.result_type


class _ProcessingAnalyzer:
    def __init__(self, plan, version, check_inferred):
        self.plan = plan
        self.version = version
        self.check_inferred = check_inferred
        self.processing = {}
        for item in plan.fields:
            self.processing.setdefault(item.alias, item.declared_type)
        self.derived = {}
        self.output = {}
        self.issues = []

    def error(self, code, message, path, node=None):
        self.issues.append(ProcessingIssue(code, message, path, node))

    def lookup(self, name, path, node):
        if name not in self.processing:
            self.error("S02", f"El campo '{name}' no existe en el ámbito de procesamiento.", path, node)
        return self.processing.get(name)

    def identifier(self, name, path, node):
        try:
            validate_identifier(name, version=self.version)
        except DomainValidationError as error:
            self.error(error.code, str(error), path, node)

    def value_type(self, node, path, location):
        if isinstance(node, Identifier):
            return self.lookup(node.name, path, location)
        if isinstance(node, StringLiteral):
            return "STRING"
        if isinstance(node, NumberLiteral):
            try:
                validate_number_literal(node.value)
            except DomainValidationError as error:
                self.error("S08", str(error), path, location)
                return None
            return "NUMBER"
        if isinstance(node, FunctionCall):
            types = [
                self.value_type(argument, f"{path}.arguments[{index}]", node)
                for index, argument in enumerate(node.arguments)
            ]
            try:
                if None in types:
                    validate_function_arity(node.name, len(types))
                    return None
                return _function_result(node.name, node.arguments, types)
            except DomainValidationError as error:
                self.error("S19", str(error), path, node)
                return None
        self.error(None, "Expresión de valor desconocida.", path, location)
        return None

    def derive(self):
        for index, item in enumerate(self.plan.derived_fields):
            path = f"plan.derived_fields[{index}]"
            self.identifier(item.alias, path + ".alias", item)
            inferred = self.value_type(item.expression, path + ".expression", item)
            if item.alias in self.processing:
                self.error("S18", f"El campo calculado '{item.alias}' ya fue declarado.", path + ".alias", item)
                continue
            self.processing[item.alias] = inferred
            if inferred is not None:
                self.derived[item.alias] = inferred
                if self.check_inferred and inferred != item.inferred_type:
                    self.error("S19", f"El tipo inferido de '{item.alias}' debe ser {inferred}.",
                               path + ".inferred_type", item)

    def predicate(self, node, path):
        if isinstance(node, (Comparison, ContainsExpression)):
            left = self.value_type(node.left, path + ".left", node)
            right = self.value_type(node.right, path + ".right", node)
            if isinstance(node, Comparison):
                try:
                    validate_operator(node.operator)
                except DomainValidationError as error:
                    self.error(error.code, str(error), path + ".operator", node)
                    return
                if left is not None and right is not None:
                    try:
                        validate_comparison(
                            node.operator, left, right,
                            node.left.value if isinstance(node.left, StringLiteral) else None,
                            node.right.value if isinstance(node.right, StringLiteral) else None,
                        )
                    except DomainValidationError as error:
                        self.error("S08", str(error), path, node)
            elif left == "NUMBER" or right == "NUMBER":
                self.error("S08", "CONTAINS requiere operandos textuales.", path, node)
        elif isinstance(node, IsNullExpression):
            self.value_type(node.operand, path + ".operand", node)
        elif isinstance(node, InExpression):
            left = self.value_type(node.operand, path + ".operand", node)
            types = {
                self.value_type(value, f"{path}.values[{index}]", node)
                for index, value in enumerate(node.values)
            } - {None}
            if len(types) > 1:
                self.error("S08", "IN requiere una lista homogénea de literales.", path, node)
            elif types and left is not None:
                try:
                    validate_comparison("==", left, next(iter(types)))
                except DomainValidationError as error:
                    self.error("S08", str(error), path, node)

    def filters(self):
        start = self.plan.filter_expression
        pending = [(start, "plan.filter_expression")] if start is not None else []
        while pending:
            node, path = pending.pop()
            if isinstance(node, (AndExpression, OrExpression)):
                pending.extend(
                    (node.operands[i], f"{path}.operands[{i}]")
                    for i in range(len(node.operands) - 1, -1, -1)
                )
            elif isinstance(node, NotExpression):
                pending.append((node.operand, path + ".operand"))
            else:
                self.predicate(node, path)

    def projection_and_order(self):
        if self.plan.projection is None:
            self.output.update(self.processing)
            if self.plan.distinct:
                self.error(None, "DISTINCT requiere SELECT.", "plan.distinct")
        else:
            for index, item in enumerate(self.plan.projection):
                path = f"plan.projection[{index}]"
                self.identifier(item.output_name, path + ".output_name", item)
                data_type = self.lookup(item.source_name, path + ".source_name", item)
                if item.output_name in self.output:
                    self.error("S18", f"La columna de salida '{item.output_name}' está repetida.",
                               path + ".output_name", item)
                else:
                    self.output[item.output_name] = data_type
        seen = set()
        for index, item in enumerate(self.plan.order_by):
            path = f"plan.order_by[{index}]"
            if item.field_name not in self.output:
                self.error("S10", f"ORDER BY no encuentra '{item.field_name}' en la salida.", path + ".field_name", item)
            elif item.field_name in seen:
                self.error("S10", f"ORDER BY repite el criterio '{item.field_name}'.", path + ".field_name", item)
            if item.direction not in {"ASC", "DESC"}:
                self.error("S10", "La dirección debe ser ASC o DESC.", path + ".direction", item)
            seen.add(item.field_name)

    def bounds(self):
        for field, value in [("limit", self.plan.limit), ("offset", self.plan.offset)]:
            if field == "limit" and value is None:
                continue
            if type(value) is not int or not 0 <= value <= MAX_ROW_BOUND:
                self.error("S09", f"{field.upper()} requiere un entero entre 0 y {MAX_ROW_BOUND}.", "plan." + field)
        if self.plan.limit is None and self.plan.offset != 0:
            self.error("S09", "OFFSET requiere LIMIT.", "plan.offset")


def analyze_processing(plan, *, version=2, check_inferred=False):
    """Valida DERIVE, WHERE y el esquema de salida en su orden de declaración."""
    analysis = _ProcessingAnalyzer(plan, version, check_inferred)
    analysis.derive()
    analysis.filters()
    analysis.projection_and_order()
    analysis.bounds()
    return ProcessingAnalysis(
        analysis.derived,
        {name: data_type for name, data_type in analysis.output.items() if data_type is not None},
        tuple(analysis.issues),
    )


def validate_processing_plan(plan, *, version=2):
    analysis = analyze_processing(plan, version=version, check_inferred=True)
    if analysis.issues:
        raise analysis.issues[0]

