"""The criterion of S-0300: an add of a Task naming a bare file after the first of a group warns.

Run end to end on a record in a temporary directory, through the file adapters of the package.
Strict xfail until the warning exists: the mark is removed in the commit that adds it.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ON = "[development]\nenabled = true\n"
CRITERION = ["--given", "a state", "--when", "an action", "--then", "another"]
BARE = "Changes tests/item/a.py, b.py"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record with the development on and one Story, S-0001, to add Tasks to."""
    (tmp_path / ".fgraph").mkdir()
    (tmp_path / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    fgraph(["add", "story", "a story title", *CRITERION], tmp_path)
    return tmp_path


@pytest.mark.xfail(strict=True, reason="S-0300: the warning of a bare name is not written yet")
def test_a_task_naming_a_bare_file_warns_on_stderr_and_is_added(record: Path) -> None:
    done = fgraph(
        [
            "add",
            "task",
            "a task title",
            "--parent",
            "S-0001",
            "--output",
            "an output",
            "--description",
            BARE,
            "--check",
            "make test",
        ],
        record,
        load_config=read_config,
    )
    assert (done.status, done.out) == (0, "added T-0001 to S-0001\n")
    assert "b.py names no file" in done.err
    assert "tests/item/b.py" in done.err
