"""The criterion of B-0109: fgraph show lists installed yes for a work item its release installed.

Run end to end through the command on the fake of the port of git, as tests/functional/
test_show_done.py does: the install is set after the landing, and the release keeps its pass.
"""

from pathlib import Path

import pytest

from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import ADD_STORY, GATED_DEVELOPMENT, INSTALLING, landed, steps

pytestmark = pytest.mark.functional

EFFECTS: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}
FAILING = '[delivery]\ninstall = "false"\n'


def run(argv: list[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the fake git, the gate and the install really run."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **EFFECTS)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def set_delivery(checkout: Path, repo: FakeGit, delivery: str) -> None:
    """Set the delivery of the configuration and commit it."""
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(f"{GATED_DEVELOPMENT}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the delivery", ".fgraph/config.toml")


def released(repo: FakeGit, install: str) -> Path:
    """A Story landed with no install, then verified and released under that install."""
    checkout = landed(repo, "")
    run(["verify", "S-0001", "--yes", "it holds"], checkout, repo)
    set_delivery(checkout, repo, install)
    run(["release", "--yes"], checkout, repo)
    return checkout


def installed(checkout: Path, repo: FakeGit, item: str = "S-0001") -> tuple[str, str]:
    """The answer of the step installed of the work item, as fgraph show lists it."""
    return steps(run(["show", item], checkout, repo).out)["installed"]


def test_a_release_whose_install_passed_lists_its_work_item_installed_yes(repo: FakeGit) -> None:
    assert installed(released(repo, INSTALLING), repo) == ("yes", "")


def test_a_release_with_the_install_unset_lists_installed_off(repo: FakeGit) -> None:
    assert installed(released(repo, ""), repo) == ("off", "")


def test_a_work_item_landed_after_the_release_stays_installed_no(repo: FakeGit) -> None:
    checkout = released(repo, INSTALLING)
    set_delivery(checkout, repo, FAILING)
    run(ADD_STORY, checkout, repo)
    task = ["add", "task", "a task", "--parent", "S-0002", "--output", "S-0002.txt"]
    run([*task, "--check", "make test"], checkout, repo)
    started = run(["start", "S-0002"], checkout, repo).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    run(["start", "T-0002"], worktree, repo)
    (worktree / "S-0002.txt").write_text("the work\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work", "S-0002.txt")
    run(["complete", "T-0002", "--commit", done], worktree, repo)
    run(["land", "S-0002", "--message", "feat: land S-0002"], checkout, repo)
    assert installed(checkout, repo, "S-0002") == ("no", "")
