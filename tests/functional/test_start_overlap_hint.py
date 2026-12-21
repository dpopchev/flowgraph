"""The criterion of B-0246: the refusal of a shared word says to name it after Read only:.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}
CRITERION = ("--given", "g", "--when", "w", "--then", "t")
REFUSAL = (
    "fgraph: error: S-0002 cannot start: its Tasks name example.com, which the Tasks of S-0001,"
    " started, name too: land S-0001 first, or name example.com after Read only: in a Task that"
    " does not change it"
)
READ_ONLY = "Changes f2.txt. Read only: example.com."


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo, **UNCHECKED)


def task(parent: str, name: str, description: str) -> list[str]:
    """The arguments that add a Task of that Story changing that file, with that description."""
    return [
        "add", "task", f"Write {name}", "--parent", parent, "--output", f"created: {name}",
        "--check", f"test -f {name}", "--description", description,
    ]  # fmt: skip


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def first_started(repo: FakeGit) -> Path:
    """The checkout with two Stories, both fetching example.com, and S-0001 started."""
    path = repo.checkout
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in (
        ["add", "story", "first", *CRITERION],
        ["add", "story", "second", *CRITERION],
        task("S-0001", "f1.txt", "Changes f1.txt; fetches example.com."),
        task("S-0002", "f2.txt", "Changes f2.txt; fetches example.com."),
        ["start", "S-0001"],
    ):
        fgraph(argv, path, repo)
    return path


def test_start_exits_with_two_and_the_line_that_names_read_only(
    first_started: Path, repo: FakeGit
) -> None:
    refused = fgraph(["start", "S-0002"], first_started, repo)
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])


def test_start_exits_with_zero_once_the_word_is_read_only(
    first_started: Path, repo: FakeGit
) -> None:
    fgraph(["amend", "T-0002", "--description", READ_ONLY], first_started, repo)
    started = fgraph(["start", "S-0002"], first_started, repo)
    assert (started.status, started.out.splitlines()[:1]) == (0, ["started S-0002"])
