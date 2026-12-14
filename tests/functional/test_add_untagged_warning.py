"""The criterion of S-0215: an add of a work item or a Feature given no term warns once on stderr.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ["--given", "a state", "--when", "an action", "--then", "another"]

KINDS = [
    pytest.param(["add", "story", "a story title", *CRITERION], id="story"),
    pytest.param(["add", "upkeep", "an upkeep title", *CRITERION], id="upkeep"),
    pytest.param(
        [
            "add",
            "bug",
            "a bug title",
            "--observed",
            "a traceback",
            "--expected",
            "exit 2",
            "--steps",
            "fgraph init",
            "--seen-on",
            "fgraph 0.37.0",
        ],
        id="bug",
    ),
    pytest.param(
        [
            "add",
            "spike",
            "a spike title",
            "--hypothesis",
            "a guess",
            "--description",
            "falsified by: x\nbudget: one run",
        ],
        id="spike",
    ),
    pytest.param(
        ["add", "feature", "a feature title", "--criterion", "a developer sees every item"],
        id="feature",
    ),
]


@pytest.fixture
def gated(tmp_path: Path) -> Path:
    """A record with the term gate, the one an add may be tagged with."""
    fgraph(["add", "term", "gate", "--means", "a check before a landing"], tmp_path)
    return tmp_path


def with_about(argv: list[str]) -> list[str]:
    """The same add tagged with the term gate."""
    return [*argv, "--about", "gate"]


@pytest.mark.parametrize("argv", KINDS)
def test_an_untagged_add_exits_with_zero_and_warns_once_on_stderr(
    argv: list[str], gated: Path
) -> None:
    added = fgraph(argv, gated)
    item = added.out.removeprefix("added ").strip()
    warning = (
        f"fgraph: warning: {item} is about no term: tag it with fgraph amend {item} --about TERM\n"
    )
    assert (added.status, added.out, added.err) == (0, f"added {item}\n", warning)


@pytest.mark.parametrize("argv", KINDS)
def test_a_tagged_add_writes_nothing_on_stderr(argv: list[str], gated: Path) -> None:
    assert fgraph(with_about(argv), gated).err == ""


def test_an_add_of_a_task_writes_nothing_on_stderr(gated: Path) -> None:
    fgraph(with_about(["add", "story", "a story title", *CRITERION]), gated)
    added = fgraph(
        ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"], gated
    )
    assert added.err == ""


def test_an_add_of_a_term_writes_nothing_on_stderr(tmp_path: Path) -> None:
    added = fgraph(
        ["add", "term", "lane", "--means", "one work item in its own worktree"], tmp_path
    )
    assert added.err == ""
