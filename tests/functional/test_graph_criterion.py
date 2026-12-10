"""The criterion of S-0265: fgraph graph holds a node for each criterion a work item realizes.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

STORY = ["add", "story", "the title", "--given", "a", "--when", "b", "--then", "c"]
SETUP = [
    ["add", "feature", "a feature", "--criterion", "first seen", "--criterion", "second seen"],
    [*STORY, "--parent", "F-0001", "--realizes", "1"],
    [*STORY, "--parent", "F-0001"],
    STORY,
]


@pytest.fixture
def doc(tmp_path: Path) -> dict[str, Any]:
    """The document fgraph graph prints on the record SETUP builds."""
    for argv in SETUP:
        fgraph(argv, tmp_path)
    return json.loads(fgraph(["graph"], tmp_path).out)


def test_the_realized_criterion_is_a_node_titled_with_its_text(doc: dict[str, Any]) -> None:
    assert [node for node in doc["nodes"] if node["kind"] == "criterion"] == [
        {"id": "F-0001:1", "kind": "criterion", "title": "first seen", "bucket": None}
    ]


def test_the_story_realizes_the_criterion_and_no_other_does(doc: dict[str, Any]) -> None:
    edges = [(edge["from"], edge["to"]) for edge in doc["edges"] if edge["kind"] == "realizes"]
    assert edges == [("S-0001", "F-0001:1")]
