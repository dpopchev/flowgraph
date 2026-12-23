"""The Mermaid flowchart reads its relation words from RelationKind; its module spells neither."""

import ast
from pathlib import Path

import pytest

from flowgraph.term.model import KINDS

pytestmark = pytest.mark.edge  # reads the module of the flowchart from the disk

MERMAID = Path(__file__).parents[2] / "src" / "flowgraph" / "across" / "term_mermaid.py"
WORDS = set(KINDS)


def test_the_mermaid_module_writes_no_relation_word_as_a_quoted_word() -> None:
    tree = ast.parse(MERMAID.read_text(encoding="utf-8"))
    quoted = [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and node.value in WORDS
    ]
    assert quoted == []
