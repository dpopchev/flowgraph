"""The criterion of S-0324, its keys: tracker.type-risk and tracker.tag-risk are keys of the
configuration as the four other kinds and the Feature have theirs, each none until set."""

import json
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.record.config import ConfigError, make_config
from tests.functional.command import fgraph, mcp_session

pytestmark = pytest.mark.edge

# Mark of the tests that fail until the keys exist; the Task that adds them takes it off.
KEYS = pytest.mark.xfail(strict=True, reason="S-0324: the keys of the Risk are not added yet")


def config(*argv: str, path: Path) -> tuple[int, str, str]:
    """The status and the output of fgraph config, read from the files of the record in path."""
    done = fgraph(["config", *argv], path, load_config=read_config)
    return done.status, done.out, done.err


@KEYS
def test_the_keys_are_read_from_the_file() -> None:
    held = make_config('[tracker]\n"type-risk" = "Issue"\n"tag-risk" = "risk"\n').tracker
    assert (held.types["risk"], held.tags["risk"]) == ("Issue", "risk")


@KEYS
@pytest.mark.parametrize(("key", "takes"), [("type-risk", "a type name"), ("tag-risk", "a tag")])
def test_a_blank_key_is_refused_saying_what_it_takes(key: str, takes: str) -> None:
    with pytest.raises(ConfigError) as refused:
        make_config(f'[tracker]\n{key} = ""\n')
    assert str(refused.value) == f'tracker.{key} is "": it takes {takes}'


@KEYS
def test_config_show_lists_each_key_after_that_of_the_upkeep_with_its_default_none(
    tmp_path: Path,
) -> None:
    lines = config("show", path=tmp_path)[1].splitlines()
    assert lines[lines.index("tracker.type-upkeep = none") + 1] == "tracker.type-risk = none"
    assert lines[lines.index("tracker.tag-upkeep = none") + 1] == "tracker.tag-risk = none"


@KEYS
def test_config_set_and_unset_take_and_return_each_key(tmp_path: Path) -> None:
    done = [
        config("set", "tracker.type-risk", "Issue", path=tmp_path),
        config("set", "tracker.tag-risk", "risk", path=tmp_path),
        config("unset", "tracker.type-risk", path=tmp_path),
    ]
    shown = config("show", path=tmp_path)[1]
    assert [each[0] for each in done] == [0, 0, 0]
    assert ("tracker.type-risk = none" in shown, 'tracker.tag-risk = "risk"' in shown) == (
        True,
        True,
    )


@KEYS
def test_config_set_of_a_blank_type_is_refused_naming_the_key(tmp_path: Path) -> None:
    status, _, err = config("set", "tracker.type-risk", " ", path=tmp_path)
    assert (status, err.splitlines()[-1]) == (
        2,
        'fgraph: error: tracker.type-risk is " ": it takes a type name',
    )


@KEYS
def test_the_tool_config_set_of_fgraph_mcp_takes_both_keys_and_lists_them(tmp_path: Path) -> None:
    (tmp_path / ".fgraph").mkdir()

    def call(id_: int, name: str, **arguments: str) -> dict[str, object]:
        return {
            "jsonrpc": "2.0",
            "id": id_,
            "method": "tools/call",
            "params": {"name": name, "arguments": {"directory": str(tmp_path), **arguments}},
        }

    start = {
        "jsonrpc": "2.0",
        "id": 0,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "c", "version": "1"},
        },
    }
    sent = [
        start,
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        call(2, "config_set", key="tracker.type-risk", value="Issue"),
        call(3, "config_set", key="tracker.tag-risk", value="risk"),
        call(4, "config_show"),
    ]
    session = mcp_session(
        "".join(json.dumps(each) + "\n" for each in sent), tmp_path, load_config=read_config
    )
    replies = {
        json.loads(line).get("id"): json.loads(line)["result"]
        for line in session.out.splitlines()
        if "result" in line
    }
    listed = replies[4]["content"][0]["text"]
    assert ("isError" in replies[2], "isError" in replies[3]) == (False, False)
    assert ('tracker.type-risk = "Issue"' in listed, 'tracker.tag-risk = "risk"' in listed) == (
        True,
        True,
    )
