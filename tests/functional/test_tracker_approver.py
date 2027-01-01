"""The key tracker.approver: agent when left out, set on the command line alone (S-0404): config
show lists it after tracker.name and the tools config_set and config_unset of fgraph mcp refuse
it."""

import json
import re
from pathlib import Path
from typing import Any

import pytest

from flowgraph.across.record_setting import show_config
from flowgraph.record import CONFIG, make_config
from tests.functional.command import Outcome, fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

KEY = "tracker.approver"
SET_LINE = (
    "refused: tracker.approver is the developer's to set; "
    "run `fgraph config set tracker.approver VALUE` yourself"
)
CLEAR_LINE = (
    "refused: tracker.approver is the developer's to clear; "
    "run `fgraph config unset tracker.approver` yourself"
)


def called(record: Path, repo: FakeGit, name: str, **arguments: str) -> dict[str, Any]:
    """The reply of a session that calls the tool with the key and the arguments."""
    call = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": {"directory": str(record), "key": KEY, **arguments}},
    }
    outcome = mcp_session(json.dumps(call) + "\n", record, open_git=repo.open_git)
    return json.loads(outcome.out.splitlines()[-1])["result"]


@pytest.fixture
def record(tmp_path: Path) -> tuple[Path, FakeGit]:
    """A record that holds no configuration file."""
    repo = FakeGit(tmp_path / "project")
    (repo.checkout / ".fgraph").mkdir(parents=True, exist_ok=True)
    return repo.checkout, repo


def set_to(record: tuple[Path, FakeGit], value: str) -> Outcome:
    """The run of fgraph config set of the key to the value."""
    path, repo = record
    return fgraph_on_fake(["config", "set", KEY, value], path, repo)


def written(path: Path) -> str:
    """The text of the configuration file, empty when there is none."""
    file = path / ".fgraph" / CONFIG
    return file.read_text(encoding="utf-8") if file.is_file() else ""


def test_the_key_left_out_is_listed_after_the_name_as_agent() -> None:
    lines = show_config(make_config("")).splitlines()
    assert lines[lines.index("tracker.name = none") + 1] == 'tracker.approver = "agent"'


@pytest.mark.parametrize("word", ["developer", "agent"])
def test_a_set_on_the_command_line_writes_the_word(
    record: tuple[Path, FakeGit], word: str
) -> None:
    set_to(record, word)
    assert re.search(f'^approver = "{word}"$', written(record[0]), re.MULTILINE)


def test_a_set_of_another_word_is_refused_with_the_words_the_key_takes(
    record: tuple[Path, FakeGit],
) -> None:
    refused = set_to(record, "nobody")
    assert refused.err.splitlines()[-1] == (
        'fgraph: error: tracker.approver is "nobody": it takes agent or developer'
    )


@pytest.mark.parametrize(
    ("name", "arguments", "line"),
    [
        ("config_set", {"value": "developer"}, SET_LINE),
        ("config_unset", {}, CLEAR_LINE),
    ],
)
def test_a_tool_refuses_the_key_as_the_developers(
    record: tuple[Path, FakeGit], name: str, arguments: dict[str, str], line: str
) -> None:
    assert called(*record, name, **arguments)["content"][0]["text"].endswith(line)
