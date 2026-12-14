"""The criterion of --external-name: an add of a work item or a Feature keeps the name it is given.

Run end to end in process, on the files of a record in a temporary directory; the mcp tools take
the same name as the field external_name.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph, mcp_session

pytestmark = pytest.mark.functional

ADDS = {
    "story": ["--given", "a", "--when", "b", "--then", "c"],
    "upkeep": ["--given", "a", "--when", "b", "--then", "c"],
    "bug": ["--observed", "o", "--expected", "e", "--steps", "s", "--seen-on", "0.58.0"],
    "spike": ["--hypothesis", "is it so", "--description", "falsified by: x\nbudget: one run"],
    "feature": ["--criterion", "what the user sees"],
}
IDS = {
    "story": "S-0001",
    "upkeep": "U-0001",
    "bug": "B-0001",
    "spike": "Q-0001",
    "feature": "F-0001",
}


@pytest.mark.parametrize("kind", ADDS)
def test_the_add_of_each_kind_keeps_the_external_name(kind: str, tmp_path: Path) -> None:
    fgraph(["add", kind, "a title", *ADDS[kind], "--external-name", "AB#7"], tmp_path)
    assert "  external name AB#7\n" in fgraph(["show", IDS[kind]], tmp_path).out


@pytest.mark.parametrize("kind", ["story", "feature"])
def test_the_add_prints_the_id_with_the_name(kind: str, tmp_path: Path) -> None:
    added = fgraph(["add", kind, "a title", *ADDS[kind], "--external-name", "AB#7"], tmp_path)
    assert added.out == f"added {IDS[kind]}\n"


def test_a_task_takes_no_external_name(tmp_path: Path) -> None:
    fgraph(["add", "story", "a title", *ADDS["story"]], tmp_path)
    task = ["add", "task", "t", "--parent", "S-0001", "--output", "o", "--external-name", "AB#7"]
    assert fgraph(task, tmp_path).status == 2


def test_a_term_takes_no_external_name(tmp_path: Path) -> None:
    term = ["add", "term", "word", "--means", "m", "--external-name", "AB#7"]
    assert fgraph(term, tmp_path).status == 2


def test_the_mcp_add_story_takes_the_field_external_name(tmp_path: Path) -> None:
    (tmp_path / ".fgraph").mkdir()
    arguments = {
        "directory": str(tmp_path),
        "title": "a title",
        "given": "a",
        "when": "b",
        "then": "c",
        "external_name": "AB#7",
    }
    call = {"name": "add_story", "arguments": arguments}
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": call}
    mcp_session(json.dumps(message) + "\n", tmp_path)
    assert "  external name AB#7\n" in fgraph(["show", "S-0001"], tmp_path).out
