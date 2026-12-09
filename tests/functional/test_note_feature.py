"""The criterion of S-0064: a decision noted on a Feature is listed under Knowledge by show.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a developer notes a Feature"]
NOTE = ["note", "F-0001", "--decision", "keep one store"]


def test_a_decision_noted_on_a_feature_exits_with_zero(tmp_path: Path) -> None:
    fgraph(ADD_FEATURE, tmp_path)
    assert fgraph(NOTE, tmp_path).status == 0


def test_a_decision_noted_on_a_feature_is_listed_under_knowledge_by_show(tmp_path: Path) -> None:
    fgraph(ADD_FEATURE, tmp_path)
    fgraph(NOTE, tmp_path)
    assert fgraph(["show", "F-0001"], tmp_path).out.endswith(
        "Work items (0)\nKnowledge (1)\n  decision  2026-01-01 UTC  F-0001#1  keep one store\n"
    )
