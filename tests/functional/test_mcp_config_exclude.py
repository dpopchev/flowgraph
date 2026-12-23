"""The tools config_set and config_unset of fgraph mcp refuse about.exclude, the developer's to set
and to clear (S-0402): the key stays as the command line wrote it."""

import json
from pathlib import Path
from typing import Any

import pytest

from flowgraph.record import CONFIG
from tests.functional.command import fgraph_on_fake, mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

SET_LINE = (
    "refused: about.exclude is the developer's to set; run `fgraph config set about.exclude VALUE`"
    " yourself"
)
CLEAR_LINE = (
    "refused: about.exclude is the developer's to clear; run `fgraph config unset about.exclude`"
    " yourself"
)


def called(record: Path, repo: FakeGit, name: str, **arguments: str) -> dict[str, Any]:
    """The reply of a session that calls the tool with the arguments, in the directory."""
    init = {
        "jsonrpc": "2.0",
        "id": 0,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "a-client", "version": "1"},
        },
    }
    call = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": name,
            "arguments": {"directory": str(record), "key": "about.exclude", **arguments},
        },
    }
    sent = [init, {"jsonrpc": "2.0", "method": "notifications/initialized"}, call]
    outcome = mcp_session(
        "".join(json.dumps(one) + "\n" for one in sent), record, open_git=repo.open_git
    )
    replies = [json.loads(line) for line in outcome.out.splitlines()]
    return next(one for one in replies if one.get("id") == 1)["result"]


@pytest.fixture
def record(tmp_path: Path) -> tuple[Path, FakeGit]:
    """A record with a folder lib of one file, the key set to it on the command line."""
    repo = FakeGit(tmp_path / "project")
    (repo.checkout / ".fgraph").mkdir(parents=True, exist_ok=True)
    (repo.checkout / "lib").mkdir()
    (repo.checkout / "lib" / "order.py").write_text("class Order: ...\n", encoding="utf-8")
    fgraph_on_fake(["config", "set", "about.exclude", "lib"], repo.checkout, repo)
    return repo.checkout, repo


def key_written(path: Path) -> bool:
    """Whether the file of the configuration holds the key as the command line wrote it."""
    return 'exclude = "lib"' in (path / ".fgraph" / CONFIG).read_text(encoding="utf-8")


def test_config_set_of_the_key_is_an_error_of_the_tool(record: tuple[Path, FakeGit]) -> None:
    path, repo = record
    assert called(path, repo, "config_set", value="lib/order.py").get("isError") is True


def test_config_set_of_the_key_answers_the_line_of_the_held_keys(
    record: tuple[Path, FakeGit],
) -> None:
    path, repo = record
    reply = called(path, repo, "config_set", value="lib/order.py")
    assert reply["content"][0]["text"].endswith(SET_LINE)


def test_config_set_of_the_key_leaves_the_key_as_it_was(record: tuple[Path, FakeGit]) -> None:
    path, repo = record
    called(path, repo, "config_set", value="lib/order.py")
    assert key_written(path)


def test_config_unset_of_the_key_is_an_error_of_the_tool(record: tuple[Path, FakeGit]) -> None:
    path, repo = record
    assert called(path, repo, "config_unset").get("isError") is True


def test_config_unset_of_the_key_answers_the_line_that_says_it_is_to_clear(
    record: tuple[Path, FakeGit],
) -> None:
    path, repo = record
    assert called(path, repo, "config_unset")["content"][0]["text"].endswith(CLEAR_LINE)


def test_config_unset_of_the_key_leaves_the_key_as_it_was(record: tuple[Path, FakeGit]) -> None:
    path, repo = record
    called(path, repo, "config_unset")
    assert key_written(path)
