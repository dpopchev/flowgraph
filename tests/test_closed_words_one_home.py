"""The relation words are written in term/relation.py only; a held knowledge line types by Enums.

A quoted relation word is the Enum written out again wherever it is spelled. The held knowledge
file types its kind and its mark by LineKind and LineMark, never by a Literal of their words.
"""

import ast
from pathlib import Path

import pytest

from flowgraph.term.model import KINDS

pytestmark = pytest.mark.edge  # reads the modules of the package on the disk

PACKAGE = Path(__file__).parents[1] / "src" / "flowgraph"
WORDS = set(KINDS)
HOME = "term/relation.py"


def _tree(name: str) -> ast.Module:
    return ast.parse((PACKAGE / name).read_text(encoding="utf-8"))


def test_no_module_but_the_relation_home_writes_a_relation_word() -> None:
    names = sorted(
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if path.relative_to(PACKAGE).as_posix() != HOME
    )
    found = {
        name: [
            node.lineno
            for node in ast.walk(_tree(name))
            if isinstance(node, ast.Constant) and node.value in WORDS
        ]
        for name in names
    }
    assert {name: lines for name, lines in found.items() if lines} == {}


def test_the_held_knowledge_file_types_no_literal() -> None:
    literals = [
        node.lineno
        for node in ast.walk(_tree("held/knowledge_file.py"))
        if isinstance(node, ast.Subscript) and ast.unparse(node.value) == "Literal"
    ]
    assert literals == []
