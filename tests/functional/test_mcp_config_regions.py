"""The tool config_set of fgraph mcp sets about.regions, and refuses a region that is no folder."""

import json
from pathlib import Path
from typing import Any

import pytest

from flowgraph.record import CONFIG
from tests.functional.command import mcp_session
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional


def session(record: Path, repo: FakeGit, value: str) -> dict[int, dict[str, Any]]:
    """The replies of a session that sets about.regions to the value, by id."""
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
    set_ = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "config_set",
            "arguments": {"directory": str(record), "key": "about.regions", "value": value},
        },
    }
    sent = [init, {"jsonrpc": "2.0", "method": "notifications/initialized"}, set_]
    outcome = mcp_session(
        "".join(json.dumps(one) + "\n" for one in sent), record, open_git=repo.open_git
    )
    replies = [json.loads(line) for line in outcome.out.splitlines()]
    return {one["id"]: one for one in replies if "id" in one}


@pytest.fixture
def record(tmp_path: Path) -> tuple[Path, FakeGit]:
    """A record with a folder lib of one file, in the repository of the fake."""
    repo = FakeGit(tmp_path / "project")
    (repo.checkout / ".fgraph").mkdir(parents=True, exist_ok=True)
    (repo.checkout / "lib").mkdir()
    (repo.checkout / "lib" / "search.py").write_text("class Search: ...\n", encoding="utf-8")
    return repo.checkout, repo


def test_the_tool_sets_the_regions_to_a_folder_of_the_repository(
    record: tuple[Path, FakeGit],
) -> None:
    path, repo = record
    replies = session(path, repo, "lib")
    assert replies[1]["result"].get("isError") is not True
    assert 'regions = "lib"' in (path / ".fgraph" / CONFIG).read_text(encoding="utf-8")


def test_the_tool_refuses_a_region_that_is_no_folder_and_writes_nothing(
    record: tuple[Path, FakeGit],
) -> None:
    path, repo = record
    replies = session(path, repo, "nowhere")
    assert replies[1]["result"].get("isError") is True
    assert not (path / ".fgraph" / CONFIG).exists()
