"""The tool amend of fgraph mcp takes external_name as `fgraph amend --external-name`, S-0409."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import tool_listed
from tests.functional.command import Session, files_of, runs
from tests.tracker.pushed import MAPPING

pytestmark = pytest.mark.functional

STORY = ["add", "story", "A story", "--given", "a state", "--when", "an action", "--then", "x"]


def amended(cwd: Path, name: str) -> str:
    """The text the tool amend answers to the external name given for the Story of the record."""
    session = Session(cwd, load_config=read_config)
    reply = session.call("amend", directory=str(cwd), id="S-0001", external_name=name)
    return reply["result"]["content"][0]["text"]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record that names azure-devops and holds a Story named AB#9."""
    runs(tmp_path, [*STORY, "--external-name", "AB#9"])
    (tmp_path / ".fgraph" / "config.toml").write_text(MAPPING, encoding="utf-8")
    return tmp_path


def held(record: Path) -> str:
    """The file of the Story of the record."""
    return (record / ".fgraph" / "items" / "S-0001.toml").read_text(encoding="utf-8")


def test_the_tool_amend_lists_external_name_with_its_description() -> None:
    (amend,) = [tool_listed(tool) for tool in SERVED if tool.name == "amend"]
    listed = amend["inputSchema"]["properties"]["external_name"]
    assert listed["description"] == "AB#123, or none"


def test_the_tool_amend_replaces_the_name(record: Path) -> None:
    assert (amended(record, "AB#123"), 'external_name = "AB#123"' in held(record)) == (
        "amended S-0001\n",
        True,
    )


def test_the_tool_amend_takes_the_name_back_with_none(record: Path) -> None:
    assert (amended(record, "none"), "external_name" in held(record)) == ("amended S-0001\n", False)


def test_the_tool_amend_refuses_a_wrong_name_and_writes_nothing(record: Path) -> None:
    before = files_of(record / ".fgraph")
    said = amended(record, "Some title")
    assert (said, files_of(record / ".fgraph")) == (
        'fgraph: error: external name "Some title" is no counterpart of azure-devops, which takes '
        "AB# and a number",
        before,
    )
