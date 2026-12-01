"""Plan y expresiones tipadas que intercambian el front-end y el runtime."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Tuple, Union


@dataclass(frozen=True)
class Identifier:
    name: str


@dataclass(frozen=True)
class QualifiedIdentifier:
    source: str
    name: str


@dataclass(frozen=True)
class StringLiteral:
    value: str


@dataclass(frozen=True)
class NumberLiteral:
    value: float


FieldReference = Union[Identifier, QualifiedIdentifier]
Operand = Union[FieldReference, StringLiteral, NumberLiteral]


@dataclass(frozen=True)
class FunctionCall:
    name: str
    arguments: Tuple[ValueExpression, ...]
    line: int = 0
    column: int = 0


ValueExpression = Union[Operand, FunctionCall]


@dataclass(frozen=True)
class Comparison:
    left: Operand
    operator: str
    right: Operand
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class AndExpression:
    operands: Tuple[FilterExpression, ...]


@dataclass(frozen=True)
class OrExpression:
    operands: Tuple[FilterExpression, ...]


@dataclass(frozen=True)
class NotExpression:
    operand: FilterExpression


@dataclass(frozen=True)
class InExpression:
    operand: Operand
    values: Tuple[Union[StringLiteral, NumberLiteral], ...]
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class ContainsExpression:
    left: Operand
    right: Operand
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class IsNullExpression:
    operand: Operand
    negated: bool = False
    line: int = 0
    column: int = 0


FilterExpression = Union[
    Comparison, AndExpression, OrExpression, NotExpression, InExpression,
    ContainsExpression, IsNullExpression,
]


@dataclass(frozen=True)
class FieldPlan:
    alias: str
    extractor_type: str
    selector: str
    extractor_argument: Optional[str] = None
    declared_type: str = "AUTO"
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class DerivedFieldPlan:
    alias: str
    expression: ValueExpression
    inferred_type: str
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class ProjectionItem:
    source_name: str
    output_name: str
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class OrderItem:
    field_name: str
    direction: str = "ASC"
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class PaginationPlan:
    next_selector: str
    max_pages: int
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class SourcePlan:
    name: str
    source_url: str
    each_selector: Optional[str]
    fields: Tuple[FieldPlan, ...]
    line: int = 0
    column: int = 0
    pagination: Optional[PaginationPlan] = None


@dataclass(frozen=True)
class JoinPlan:
    join_type: str
    source_name: str
    left_key: FieldReference
    right_key: FieldReference
    line: int = 0
    column: int = 0
    operator: str = "=="


@dataclass(frozen=True)
class GroupKeyPlan:
    source_reference: FieldReference
    output_name: str
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class AggregateCall:
    function_name: str
    argument: Optional[FieldReference]
    count_all: bool
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class AggregateFieldPlan:
    alias: str
    call: AggregateCall
    inferred_type: str
    line: int = 0
    column: int = 0


@dataclass(frozen=True)
class ExecutionPlan:
    source_url: Optional[str]
    each_selector: Optional[str]
    fields: Tuple[FieldPlan, ...]
    filter_expression: Optional[FilterExpression]
    export_format: str
    export_path: str
    derived_fields: Tuple[DerivedFieldPlan, ...] = ()
    projection: Optional[Tuple[ProjectionItem, ...]] = None
    distinct: bool = False
    order_by: Tuple[OrderItem, ...] = ()
    limit: Optional[int] = None
    offset: int = 0
    ir_version: Optional[int] = field(default=None, compare=False, repr=False)
    sources: Tuple[SourcePlan, ...] = ()
    base_source: Optional[str] = None
    joins: Tuple[JoinPlan, ...] = ()
    group_by: Tuple[GroupKeyPlan, ...] = ()
    aggregates: Tuple[AggregateFieldPlan, ...] = ()
    having_expression: Optional[FilterExpression] = None
    pagination: Optional[PaginationPlan] = None
