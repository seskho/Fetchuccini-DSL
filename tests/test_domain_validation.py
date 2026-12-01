"""Contratos compartidos entre el compilador y la validación FIR."""

from pathlib import Path
import re
import subprocess
import sys

import pytest

from src.domain_validation import (
    DomainValidationError, RESERVED_IDENTIFIERS, RESERVED_IDENTIFIERS_V1,
    RESERVED_IDENTIFIERS_V2, validate_identifier,
)


ROOT = Path(__file__).resolve().parents[1]


def test_reserved_identifiers_follow_the_existing_lexer():
    grammar = (ROOT / "grammar" / "FetchucciniLexer.g4").read_text(encoding="utf-8")
    reserved = set(re.findall(r"^[A-Z][A-Z_]*\s*:\s*'([A-Za-z_]+)'", grammar, re.MULTILINE))
    assert RESERVED_IDENTIFIERS == reserved


def test_domain_validation_does_not_import_antlr_or_compiler():
    # Proceso limpio: los demás tests importan el compilador por necesidad.
    code = (
        "import sys; import src.domain_validation; "
        "assert not any(name == 'antlr4' or name.startswith('antlr4.') "
        "or name == 'src.compiler' or name.startswith('src.generated.') "
        "or name == 'src.semantic.semantic_checker' for name in sys.modules)"
    )
    process = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, text=True,
        encoding="utf-8", capture_output=True, timeout=20,
    )
    assert process.returncode == 0, process.stdout + process.stderr


@pytest.mark.parametrize("identifier", sorted(RESERVED_IDENTIFIERS_V2 - RESERVED_IDENTIFIERS_V1))
def test_fir_v1_retains_identifiers_that_became_reserved_in_v2(identifier):
    assert validate_identifier(identifier, version=1) is None
    with pytest.raises(DomainValidationError):
        validate_identifier(identifier, version=2)
    with pytest.raises(DomainValidationError):
        validate_identifier(identifier)


@pytest.mark.parametrize("version", [1, 2])
def test_historical_keywords_remain_reserved_in_both_versions(version):
    for identifier in RESERVED_IDENTIFIERS_V1:
        with pytest.raises(DomainValidationError):
            validate_identifier(identifier, version=version)
    assert validate_identifier("select", version=version) is None
    assert validate_identifier("SELECTOR", version=version) is None
