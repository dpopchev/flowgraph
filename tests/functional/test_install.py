"""The criterion of delivery.install: a landing and a release each end by running the command.

Run end to end on a real git repository in a temporary directory with the real runner of the
command, whose install appends a line to INSTALLED at the top of main; the identity of its commits
and its tags comes from the environment and no git config of the machine is read.
"""

import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

EFFECTS: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
INSTALL = "printf installed >> INSTALLED"
PASSED = f"installed: {INSTALL} passed\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def start_and_work(checkout: Path, add: Sequence[str]) -> tuple[str, Path]:
    """Add one work item and a Task, start both and complete the Task; the item and its worktree."""
    item = fgraph(add, checkout, record=False, **EFFECTS).out.split()[1]
    add_task = ["add", "task", "a task title", "--parent", item, "--output", f"{item}.txt"]
    task = fgraph(
        [*add_task, "--check", "make test"], checkout, record=False, **EFFECTS
    ).out.split()[1]
    started = fgraph(["start", item], checkout, record=False, **EFFECTS).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    fgraph(["start", task], worktree, record=False, **EFFECTS)
    (worktree / f"{item}.txt").write_text(f"the work of {item}\n", encoding="utf-8")
    git(worktree, "add", f"{item}.txt")
    git(worktree, "commit", "--quiet", "--message", f"feat: do the work of {item}")
    fgraph(
        ["complete", task, "--commit", git(worktree, "rev-parse", "HEAD")],
        worktree,
        record=False,
        **EFFECTS,
    )
    return item, worktree


def land(checkout: Path, item: str) -> Outcome:
    """Land the item on main."""
    return fgraph(
        ["land", item, "--message", f"feat: land {item}"], checkout, record=False, **EFFECTS
    )


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit and tag from the environment, and no git config."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def project(tmp_path: Path, delivery: str) -> Path:
    """The checkout of main tagged v0.1.0, the development turned on, under that delivery."""
    checkout = tmp_path / "project"
    checkout.mkdir()
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"[development]\nenabled = true\n{delivery}", encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: start the project")
    git(checkout, "tag", "--annotate", "--message", "release v0.1.0", "v0.1.0")
    return checkout


def installing(command: str = INSTALL) -> str:
    """The delivery table that installs by that command."""
    return f'[delivery]\ninstall = "{command}"\n'


@pytest.fixture
def started(tmp_path: Path) -> tuple[Path, str]:
    """A project whose delivery installs, a Story with its Task completed, ready to land."""
    checkout = project(tmp_path, installing())
    return checkout, start_and_work(checkout, ADD_STORY)[0]


class TestALandingThatInstalls:
    @pytest.fixture
    def landed(self, started: tuple[Path, str]) -> Outcome:
        return land(*started)

    def test_the_file_the_install_writes_exists_at_the_top_of_main(
        self, landed: Outcome, started: tuple[Path, str]
    ) -> None:
        assert (started[0] / "INSTALLED").read_text(encoding="utf-8") == "installed"

    def test_the_output_of_the_landing_says_the_install_passed(self, landed: Outcome) -> None:
        assert landed.out.endswith(PASSED)

    def test_the_landing_exits_with_zero(self, landed: Outcome) -> None:
        assert landed.status == 0

    def test_show_of_the_work_item_lists_the_install_under_progress(
        self, landed: Outcome, started: tuple[Path, str]
    ) -> None:
        shown = fgraph(["show", started[1]], started[0], record=False, **EFFECTS).out
        assert f"installed: {INSTALL}" in shown


class TestAReleaseThatInstalls:
    @pytest.fixture
    def released(self, started: tuple[Path, str]) -> Outcome:
        checkout, item = started
        land(checkout, item)
        fgraph(["verify", item, "--yes", "it holds"], checkout, record=False, **EFFECTS)
        (checkout / "INSTALLED").unlink()
        return fgraph(["release"], checkout, record=False, **EFFECTS)

    def test_the_tag_exists(self, released: Outcome, started: tuple[Path, str]) -> None:
        assert git(started[0], "tag", "--list", "v*") == "v0.1.0\nv0.2.0"

    def test_the_output_of_the_release_says_the_install_passed_after_the_tag(
        self, released: Outcome
    ) -> None:
        assert released.out.endswith(f"\n{PASSED}")

    def test_the_install_ran_after_the_release(
        self, released: Outcome, started: tuple[Path, str]
    ) -> None:
        assert (started[0] / "INSTALLED").read_text(encoding="utf-8") == "installed"


class TestAnInstallThatFails:
    @pytest.fixture
    def landed(self, tmp_path: Path) -> tuple[Outcome, Path, str]:
        checkout = project(tmp_path, installing("exit 3"))
        item = start_and_work(checkout, ADD_STORY)[0]
        return land(checkout, item), checkout, item

    def test_the_landing_exits_with_two(self, landed: tuple[Outcome, Path, str]) -> None:
        assert landed[0].status == 2

    def test_the_warning_names_the_key_and_what_stands(
        self, landed: tuple[Outcome, Path, str]
    ) -> None:
        assert landed[0].err == (
            'fgraph: error: delivery.install = "exit 3" exited with status 3'
            " -- the landing stands\n"
        )

    def test_the_story_stays_landed(self, landed: tuple[Outcome, Path, str]) -> None:
        checkout = landed[1]
        assert "Completed (1)" in fgraph(["status"], checkout, record=False, **EFFECTS).out

    def test_the_release_after_it_exits_with_two_and_leaves_the_tag(
        self, landed: tuple[Outcome, Path, str]
    ) -> None:
        _, checkout, item = landed
        fgraph(["verify", item, "--yes", "it holds"], checkout, record=False, **EFFECTS)
        released = fgraph(["release"], checkout, record=False, **EFFECTS)
        assert (released.status, git(checkout, "tag", "--list", "v*")) == (2, "v0.1.0\nv0.2.0")

    def test_the_release_warns_that_the_tag_stands(self, landed: tuple[Outcome, Path, str]) -> None:
        _, checkout, item = landed
        fgraph(["verify", item, "--yes", "it holds"], checkout, record=False, **EFFECTS)
        released = fgraph(["release"], checkout, record=False, **EFFECTS)
        assert released.err.endswith(" -- the tag stands\n")


class TestTheInstallUnset:
    @pytest.fixture
    def landed(self, tmp_path: Path) -> Outcome:
        checkout = project(tmp_path, "")
        return land(checkout, start_and_work(checkout, ADD_STORY)[0])

    def test_the_landing_says_no_install(self, landed: Outcome) -> None:
        assert "installed" not in landed.out

    def test_the_landing_exits_with_zero(self, landed: Outcome) -> None:
        assert landed.status == 0
