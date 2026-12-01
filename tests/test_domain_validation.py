"""Contratos compartidos entre el compilador y la validación FIR."""

from pathlib import Path
import re
import subprocess
import sys

from src.domain_validation import RESERVED_IDENTIFIERS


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
