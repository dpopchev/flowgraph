"""The criterion of S-0301: an add of a Task whose title opens with a verb naming no change warns.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ON = "[development]\nenabled = true\n"
CRITERION = ["--given", "a state", "--when", "an action", "--then", "another"]
CHECK = ["--check", "make test"]
DESCRIPTION = "Edit tests/functional/test_x.py and src/flowgraph/cli.py"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record with one Story, S-0001, to add Tasks to, with the development on."""
    (tmp_path / ".fgraph").mkdir()
    (tmp_path / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    fgraph(["add", "story", "a story title", *CRITERION], tmp_path)
    return tmp_path


def add_task(record: Path, title: str) -> tuple[int, str, str]:
    """The add of a Task titled title to S-0001, its three streams: status, out, err."""
    done = fgraph(
        [
            "add",
            "task",
            title,
            "--parent",
            "S-0001",
            "--output",
            "an output",
            "--description",
            DESCRIPTION,
            *CHECK,
        ],
        record,
        load_config=read_config,
    )
    return done.status, done.out, done.err


@pytest.mark.xfail(strict=True, reason="S-0301: the warning is wired in T-1729")
def test_a_title_opening_with_update_is_added_with_a_line_naming_the_verb(record: Path) -> None:
    status, out, err = add_task(record, "Update the reader of the record")
    assert (status, out) == (0, "added T-0001 to S-0001\n")
    assert "Update" in err
    assert "write the verb of the change in its place" in err


def test_a_title_opening_with_updates_is_added_with_no_such_line(record: Path) -> None:
    status, out, err = add_task(record, "Updates the reader of the record")
    assert (status, out, err) == (0, "added T-0001 to S-0001\n", "")
