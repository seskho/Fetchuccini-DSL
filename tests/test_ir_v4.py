"""FIR v4 mantiene versiones históricas y valida la intención de paginación."""

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys

import pytest

from src.ir.errors import IRValidationError
from src.ir.models import (
    AggregateCall, AggregateFieldPlan, Comparison, DerivedFieldPlan, ExecutionPlan,
    FieldPlan, FunctionCall, GroupKeyPlan, Identifier, JoinPlan, NumberLiteral, OrderItem,
    PaginationPlan, ProjectionItem, QualifiedIdentifier, SourcePlan,
)
from src.ir.serialization import export_plan, load_plan, plan_from_dict, plan_to_dict, plan_version
from src.ir.validator import MAX_NODE_PROPERTIES, validate_plan


ROOT = Path(__file__).resolve().parents[1]


def traditional():
    return ExecutionPlan("https://example.com/catalogo", "article", (
        FieldPlan("titulo", "text", "h1", declared_type="STRING"),
    ), None, "JSON", "datos.json")


def paginated():
    return replace(traditional(), pagination=PaginationPlan("li.next a", 3, 2, 0))


def named():
    left = SourcePlan("productos", "https://example.com/productos", "article", (
        FieldPlan("codigo", "text", ".codigo", declared_type="STRING"),
        FieldPlan("precio", "text", ".precio", declared_type="NUMBER"),
    ), 1, 0, PaginationPlan("a.next", 3, 3, 4))
    right = SourcePlan("inventario", "https://example.com/inventario", "article", (
        FieldPlan("codigo", "text", ".codigo", declared_type="STRING"),
        FieldPlan("unidades", "text", ".unidades", declared_type="NUMBER"),
    ), 10, 0)
    return ExecutionPlan(None, None, (), None, "JSON", "datos.json", sources=(left, right),
        base_source="productos", joins=(JoinPlan("LEFT", "inventario",
            QualifiedIdentifier("productos", "codigo"), QualifiedIdentifier("inventario", "codigo")),))


def complete_named():
    return replace(named(),
        derived_fields=(DerivedFieldPlan("subtotal", FunctionCall("MUL", (
            QualifiedIdentifier("productos", "precio"), QualifiedIdentifier("inventario", "unidades"),
        )), "NUMBER"),),
        filter_expression=Comparison(QualifiedIdentifier("productos", "precio"), ">", NumberLiteral(0)),
        group_by=(GroupKeyPlan(QualifiedIdentifier("productos", "codigo"), "codigo"),),
        aggregates=(AggregateFieldPlan("total", AggregateCall("SUM", Identifier("subtotal"), False), "NUMBER"),),
        having_expression=Comparison(Identifier("total"), ">", NumberLiteral(0)),
        projection=(ProjectionItem("codigo", "codigo"), ProjectionItem("total", "valor")),
        distinct=True, order_by=(OrderItem("valor", "DESC"),), limit=10, offset=1,
    )


@pytest.mark.parametrize("factory", [paginated, named, complete_named])
def test_v4_round_trip_preserves_root_and_source_pagination_and_all_prior_nodes(factory, tmp_path):
    original = factory()
    document = plan_to_dict(original)
    assert document["ir_version"] == 4
    assert len(document["plan"]) == 20 and MAX_NODE_PROPERTIES >= 20
    restored = plan_from_dict(document)
    assert restored == original and restored.ir_version == 4
    assert plan_to_dict(restored) == document
    path = export_plan(original, "compiled/paginado.fir.json", tmp_path)
    assert load_plan(path) == original
    assert path.read_bytes().endswith(b"\n")


def test_v4_source_schema_requires_explicit_nullable_pagination_for_every_source():
    document = plan_to_dict(named())
    assert document["plan"]["pagination"] is None
    assert document["plan"]["sources"][0]["pagination"]["max_pages"] == 3
    assert document["plan"]["sources"][1]["pagination"] is None
    del document["plan"]["sources"][1]["pagination"]
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("version", [1, 2, 3, 4])
def test_loaded_artifacts_keep_their_explicit_version_even_if_defaults_need_an_older_one(version):
    original = replace(traditional(), ir_version=version)
    document = plan_to_dict(original)
    restored = plan_from_dict(document)
    assert restored == original and restored.ir_version == version
    assert plan_to_dict(restored) == document
    assert ("pagination" in document["plan"]) is (version == 4)


def test_new_plans_select_the_minimum_required_version():
    simple = traditional()
    projection = replace(simple, projection=(ProjectionItem("titulo", "titulo"),))
    group = replace(simple, group_by=(GroupKeyPlan(Identifier("titulo"), "titulo"),))
    assert [plan_version(item) for item in (simple, projection, group, paginated(), named())] == [1, 2, 3, 4, 4]


@pytest.mark.parametrize("version", [1, 2, 3])
@pytest.mark.parametrize("word", ["NEXT", "PAGINATE"])
def test_old_fir_aliases_that_became_reserved_are_not_invalidated(version, word):
    field = replace(traditional().fields[0], alias=word)
    plan = replace(traditional(), fields=(field,), ir_version=version,
                   filter_expression=Comparison(Identifier(word), "==", Identifier(word)))
    document = plan_to_dict(plan)
    assert plan_from_dict(document) == plan
    with pytest.raises(IRValidationError, match="IR04"):
        plan_to_dict(replace(plan, ir_version=4))


@pytest.mark.parametrize("version", [1, 2, 3])
def test_old_schemas_reject_pagination_properties_even_when_null(version):
    document = plan_to_dict(replace(traditional(), ir_version=version))
    document["plan"]["pagination"] = None
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


def test_v3_source_schema_rejects_added_pagination():
    old_plan = replace(named(), sources=tuple(replace(source, pagination=None) for source in named().sources))
    document = plan_to_dict(old_plan)
    assert document["ir_version"] == 3
    document["plan"]["sources"][0]["pagination"] = None
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("version", [1, 2, 3])
def test_metadata_cannot_silently_drop_pagination_from_a_new_plan(version):
    with pytest.raises(IRValidationError, match="IR03"):
        plan_to_dict(replace(paginated(), ir_version=version))
    with pytest.raises(IRValidationError, match="IR03"):
        plan_to_dict(replace(named(), ir_version=version))


@pytest.mark.parametrize("value", [None, "3", 2.0, True, [], {}])
def test_max_pages_has_an_exact_integer_json_type(value):
    document = plan_to_dict(paginated())
    document["plan"]["pagination"]["max_pages"] = value
    with pytest.raises(IRValidationError) as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR03"
    assert caught.value.path == "plan.pagination.max_pages"


@pytest.mark.parametrize("value", [0, -1, 21, 2 ** 200])
def test_integer_page_limits_outside_one_to_twenty_are_ir04_s20(value):
    document = plan_to_dict(paginated())
    document["plan"]["pagination"]["max_pages"] = value
    with pytest.raises(IRValidationError, match="S20") as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR04" and caught.value.path == "plan.pagination.max_pages"


@pytest.mark.parametrize("selector", ["", " ", "div["])
def test_bad_navigation_css_is_ir04_s20(selector):
    document = plan_to_dict(paginated())
    document["plan"]["pagination"]["next_selector"] = selector
    with pytest.raises(IRValidationError, match="S20") as caught:
        plan_from_dict(document)
    assert caught.value.code == "IR04" and caught.value.path == "plan.pagination.next_selector"


@pytest.mark.parametrize("property_name,value", [
    ("allowed_origins", ["https://evil.example"]), ("html_file", "secreto.html"),
    ("manifest", "pages.json"), ("proxies", {}), ("verify_tls", False),
])
def test_fir_cannot_embed_execution_permissions_or_local_files(property_name, value):
    document = plan_to_dict(paginated())
    document["plan"]["pagination"][property_name] = value
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("key", ["node", "next_selector", "max_pages", "line", "column"])
def test_pagination_node_has_no_implicit_json_properties(key):
    document = plan_to_dict(paginated())
    del document["plan"]["pagination"][key]
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


@pytest.mark.parametrize("position", [True, -1, 0.5, None])
def test_pagination_positions_are_nonnegative_integers(position):
    document = plan_to_dict(paginated())
    document["plan"]["pagination"]["line"] = position
    with pytest.raises(IRValidationError, match="IR03"):
        plan_from_dict(document)


def test_source_mode_cannot_also_have_traditional_pagination(tmp_path):
    invalid = replace(named(), pagination=PaginationPlan("a.next", 2))
    destination = tmp_path / "previous.fir.json"
    destination.write_bytes(b"archivo previo")
    with pytest.raises(IRValidationError, match="S20") as caught:
        export_plan(invalid, destination.name, tmp_path)
    assert caught.value.code == "IR04" and caught.value.path == "plan.pagination"
    assert destination.read_bytes() == b"archivo previo"
    assert list(tmp_path.iterdir()) == [destination]


def test_invalid_source_pagination_is_checked_with_its_structural_path():
    document = plan_to_dict(named())
    document["plan"]["sources"][0]["pagination"]["max_pages"] = 21
    with pytest.raises(IRValidationError, match="S20") as caught:
        plan_from_dict(document)
    assert caught.value.path == "plan.sources[0].pagination.max_pages"


def test_pagination_counts_towards_the_existing_node_budget(monkeypatch):
    import src.ir.validator as validator
    plan = replace(paginated(), filter_expression=Comparison(Identifier("titulo"), "==", Identifier("titulo")))
    monkeypatch.setattr(validator, "MAX_PLAN_NODES", 6)
    assert validate_plan(plan) is None  # Plan,Field,Pagination,Comparison y dos Identifier.
    monkeypatch.setattr(validator, "MAX_PLAN_NODES", 5)
    with pytest.raises(IRValidationError, match="IR05"):
        validate_plan(plan)


def test_duplicate_keys_inside_pagination_are_not_accepted(tmp_path):
    document = plan_to_dict(paginated())
    text = json.dumps(document).replace('"max_pages": 3', '"max_pages": 3, "max_pages": 3')
    path = tmp_path / "duplicated.fir.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(IRValidationError) as caught:
        load_plan(path)
    assert caught.value.code == "IR03" and caught.value.path == "plan.pagination.max_pages"


def test_full_v4_schema_loads_in_a_clean_process_without_antlr(tmp_path):
    plan = complete_named()
    path = export_plan(plan, "paginado.fir.json", tmp_path)
    code = '''import importlib.abc,sys
class NoCompiler(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.startswith(("antlr4","src.compiler","src.generated","src.semantic","src.ir.plan_builder")):
            raise AssertionError("Importación prohibida: " + fullname)
sys.meta_path.insert(0,NoCompiler())
from src.ir.serialization import load_plan,plan_to_dict
p=load_plan(sys.argv[1])
assert p.sources[0].pagination.max_pages==3
assert plan_to_dict(p)["ir_version"]==4
print("FIR4 cargado sin compilador")
'''
    result = subprocess.run([sys.executable, "-c", code, str(path)], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8", timeout=20)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "FIR4 cargado" in result.stdout


def test_dataclass_positional_signatures_from_prior_versions_are_preserved():
    field = FieldPlan("titulo", "text", "h1")
    source = SourcePlan("a", "https://example.com/a", None, (field,), 5, 6)
    assert source.line == 5 and source.column == 6 and source.pagination is None
    plan = ExecutionPlan("https://example.com", None, (field,), None, "JSON", "datos.json")
    assert plan.pagination is None and plan_version(plan) == 1
