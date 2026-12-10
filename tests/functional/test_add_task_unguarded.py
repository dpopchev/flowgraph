"""The criterion of S-0250: an add of a Task whose brief names only test files warns on stderr.

Run end to end on a record in a temporary directory, through the file adapters of the package; the
answer of fgraph mcp keeps the line, as its tool carries the error output of an add that exits 0.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.mcp.tools import Ran, ran_result
from flowgraph.parser.unguarded import LINE
from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ON = "[development]\nenabled = true\n"
CRITERION = ["--given", "a state", "--when", "an action", "--then", "another"]
CHECK = ["--check", "make test"]
TESTS_ONLY = "Keep tests/functional/test_x.py red"


def record_with(tmp_path: Path, config: str | None) -> Path:
    """A record with one Story, S-0001, to add Tasks to, its config.toml the text given if any."""
    (tmp_path / ".fgraph").mkdir()
    if config is not None:
        (tmp_path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    fgraph(["add", "story", "a story title", *CRITERION], tmp_path)
    return tmp_path


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record with the development on."""
    return record_with(tmp_path, ON)


def task(record: Path, description: str, *more: str, check: bool = True) -> tuple[int, str, str]:
    """The add of a Task to S-0001 with the description, its three streams: status, out, err."""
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
            description,
            *(CHECK if check else []),
            *more,
        ],
        record,
        load_config=read_config,
    )
    return done.status, done.out, done.err


def test_a_task_naming_only_test_files_warns_on_stderr_and_is_added(record: Path) -> None:
    status, out, err = task(record, TESTS_ONLY)
    assert (status, out) == (0, "added T-0001 to S-0001\n")
    assert err == LINE.format(task="T-0001")


def test_a_title_naming_only_test_files_warns(record: Path) -> None:
    done = fgraph(
        [
            "add",
            "task",
            "Keep tests/a.py red",
            "--parent",
            "S-0001",
            "--output",
            "an output",
            *CHECK,
        ],
        record,
        load_config=read_config,
    )
    assert (done.status, done.err) == (0, LINE.format(task="T-0001"))


def test_a_guard_naming_only_test_files_does_not_warn(record: Path) -> None:
    status, _, err = task(record, TESTS_ONLY, "--guard")
    assert (status, err) == (0, "")


def test_a_task_naming_a_source_file_does_not_warn(record: Path) -> None:
    status, _, err = task(record, "Edit tests/functional/test_x.py and src/flowgraph/cli.py")
    assert (status, err) == (0, "")


def test_a_task_with_the_development_off_does_not_warn(tmp_path: Path) -> None:
    status, _, err = task(record_with(tmp_path, None), TESTS_ONLY, check=False)
    assert (status, err) == (0, "")


def test_the_answer_of_the_mcp_add_task_keeps_the_warning() -> None:
    answer = ran_result(Ran(0, "added T-0001 to S-0001\n", LINE.format(task="T-0001")))
    assert [item["text"] for item in answer["content"]][-1] == LINE.format(task="T-0001")
