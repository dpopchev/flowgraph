"""The criterion of S-0270: a start of a Task whose check already passes prints a warning on stderr.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The check is run through the red runner the test gives, which stands
for the check in the worktree of the work item: 0 is a check that already passes before any work.
A guard and a check that fails print no such warning.
"""

from pathlib import Path

import pytest

from flowgraph.development.gate import RunGate
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = [
    "add",
    "story",
    TITLE,
    "--given",
    "a state",
    "--when",
    "an action",
    "--then",
    "another",
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
WARNING = (
    "fgraph: warning: T-0001 starts with its check already passing: make test exits 0 before any "
    "work, so fgraph complete refuses it when its commit changes no file under "
    "development.test_paths; if the check is meant to pass on its first run, "
    "fgraph amend T-0001 --guard --deviation TEXT\n"
)


def passing(command: str, directory: Path) -> int:
    """The red runner of a check that already passes: it exits 0."""
    return 0


def failing(command: str, directory: Path) -> int:
    """The red runner of a check that fails before any work: it exits 1."""
    return 1


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def fgraph(argv: list[str], cwd: Path, repo: FakeGit, red: RunGate = passing) -> Outcome:
    """Run the command in cwd on the repository of the test, its red runner given."""
    return fgraph_on_fake(argv, cwd, repo, run_red=red)


def worktree_with_task(repo: FakeGit, check: str, *extra: str) -> Path:
    """The worktree of a started Story that holds T-0001, not yet started, whose check is given."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", "a title", "--parent", "S-0001"]
    add_task += ["--output", "changed: work.txt", "--check", check, *extra]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph_on_fake(argv, checkout, repo)
    return checkout.parent / WORKTREE


class TestAStartOfATaskWhoseCheckPasses:
    @pytest.fixture
    def started(self, repo: FakeGit) -> Outcome:
        worktree = worktree_with_task(repo, "make test")
        return fgraph(["start", "T-0001"], worktree, repo)

    def test_the_start_exits_with_zero(self, started: Outcome) -> None:
        assert started.status == 0

    def test_the_warning_is_printed_on_stderr(self, started: Outcome) -> None:
        assert started.err == WARNING

    def test_the_warning_names_the_refusal_of_complete(self, started: Outcome) -> None:
        assert "fgraph complete refuses it when its commit changes no file" in started.err

    def test_the_stdout_line_is_unchanged(self, started: Outcome) -> None:
        assert started.out == "started T-0001 of S-0001\n"


def test_the_warning_names_the_amend_as_the_way_out(repo: FakeGit) -> None:
    worktree = worktree_with_task(repo, "make test")
    assert fgraph(["start", "T-0001"], worktree, repo).err.endswith(
        "on its first run, fgraph amend T-0001 --guard --deviation TEXT\n"
    )


def test_a_start_of_a_task_whose_check_fails_prints_no_warning(repo: FakeGit) -> None:
    worktree = worktree_with_task(repo, "make test")
    assert fgraph(["start", "T-0001"], worktree, repo, failing).err == ""


def test_a_start_of_a_guard_whose_check_passes_prints_no_warning(repo: FakeGit) -> None:
    worktree = worktree_with_task(repo, "make test", "--guard")
    assert fgraph(["start", "T-0001"], worktree, repo).err == ""
