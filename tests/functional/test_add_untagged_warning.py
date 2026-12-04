"""The criterion of S-0215: an add of a work item or a Feature given no term warns once on stderr.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ["--given", "a state", "--when", "an action", "--then", "another"]
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0215: an add of an item given no --about does not warn"
)

KINDS = [
    pytest.param(["add", "story", "a story title", *CRITERION], id="story"),
    pytest.param(["add", "upkeep", "an upkeep title", *CRITERION], id="upkeep"),
    pytest.param(
        ["add", "bug", "a bug title", "--observed", "a traceback", "--expected", "exit 2"],
        id="bug",
    ),
    pytest.param(["add", "spike", "a spike title", "--hypothesis", "a guess"], id="spike"),
    pytest.param(
        ["add", "feature", "a feature title", "--criterion", "a developer sees every item"],
        id="feature",
    ),
]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: list[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on the files of that record."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        open_git=lambda _: None,
        now=lambda: NOW,
    )
    return Outcome(status, "".join(out), "".join(err))


@pytest.fixture
def gated(tmp_path: Path) -> Path:
    """A record with the term gate, the one an add may be tagged with."""
    fgraph(["add", "term", "gate", "--means", "a check before a landing"], tmp_path)
    return tmp_path


def with_about(argv: list[str]) -> list[str]:
    """The same add tagged with the term gate."""
    return [*argv, "--about", "gate"]


@XFAIL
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
