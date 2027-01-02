"""The criterion of the form of --external-name: a name no counterpart of the tracker is refused.

Run end to end in process, on the files of a record in a temporary directory, with tracker.name
set to azure-devops. A name that is a counterpart, AB#123, is added as before; with no tracker
named, any name that is not blank is added as before.
"""

import json
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph, mcp_session

pytestmark = pytest.mark.functional

ADDS = {
    "story": ["--given", "a", "--when", "b", "--then", "c"],
    "upkeep": ["--given", "a", "--when", "b", "--then", "c"],
    "bug": ["--observed", "o", "--expected", "e", "--steps", "s", "--seen-on", "0.58.0"],
    "spike": ["--hypothesis", "is it so", "--description", "falsified by: x\nbudget: one run"],
    "feature": ["--criterion", "what the user sees"],
}
WRONG = "Some title with spaces"
SAID = f'external name "{WRONG}" is no counterpart of azure-devops, which takes AB# and a number'


def add(kind: str, name: str, cwd: Path) -> Outcome:
    """The add of a kind named by that external name, under the configuration of the record."""
    argv = ["add", kind, "a title", *ADDS[kind], "--external-name", name]
    return fgraph(argv, cwd, load_config=read_config)


def azure(cwd: Path) -> None:
    """Set the tracker of the record to azure-devops, read back by the configuration."""
    set_tracker = ["config", "set", "tracker.name", "azure-devops"]
    assert fgraph(set_tracker, cwd, load_config=read_config).status == 0


@pytest.mark.parametrize("kind", ADDS)
def test_a_wrong_name_exits_2(kind: str, tmp_path: Path) -> None:
    azure(tmp_path)
    assert add(kind, WRONG, tmp_path).status == 2


@pytest.mark.parametrize("kind", ADDS)
def test_a_wrong_name_is_said_no_counterpart(kind: str, tmp_path: Path) -> None:
    azure(tmp_path)
    assert add(kind, WRONG, tmp_path).err.strip().endswith(SAID)


@pytest.mark.parametrize("kind", ADDS)
def test_a_wrong_name_adds_no_item(kind: str, tmp_path: Path) -> None:
    azure(tmp_path)
    add(kind, WRONG, tmp_path)
    assert "external name" not in fgraph(["show", "S-0001"], tmp_path).out


@pytest.mark.parametrize("kind", ADDS)
def test_a_counterpart_name_is_added_as_before(kind: str, tmp_path: Path) -> None:
    azure(tmp_path)
    added = add(kind, "AB#123", tmp_path)
    assert added.status == 0
    assert added.out.startswith("added ")


def test_a_record_with_no_tracker_takes_any_name(tmp_path: Path) -> None:
    added = add("story", WRONG, tmp_path)
    assert added.status == 0
    assert added.out == "added S-0001\n"


def test_the_mcp_add_story_refuses_a_wrong_name(tmp_path: Path) -> None:
    (tmp_path / ".fgraph").mkdir()
    azure(tmp_path)
    arguments = {
        "directory": str(tmp_path),
        "title": "a title",
        "given": "a",
        "when": "b",
        "then": "c",
        "external_name": WRONG,
    }
    call = {"name": "add_story", "arguments": arguments}
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": call}
    reply = mcp_session(json.dumps(message) + "\n", tmp_path, load_config=read_config)
    assert json.dumps(SAID)[1:-1] in reply.out
    assert "S-0001" not in fgraph(["show", "S-0001"], tmp_path).out
