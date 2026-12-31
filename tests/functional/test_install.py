"""The criterion of delivery.install: a landing and a release each end by running the command.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, with
the real runner of the command, whose install appends a line to INSTALLED at the top of main; no
git process is started (F-0047#1).
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.landing import UNCHECKED_WARNING

pytestmark = pytest.mark.functional

EFFECTS: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
INSTALL = "printf installed >> INSTALLED"
PASSED = f"installed: {INSTALL} passed\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, with the real runner of commands."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**EFFECTS, **effects})


def start_and_work(repo: FakeGit, add: Sequence[str]) -> tuple[str, Path]:
    """Add one work item and a Task, start both and complete the Task; the item and its worktree."""
    checkout = repo.checkout
    item = fgraph(add, checkout, repo).out.split()[1]
    add_task = ["add", "task", "a task title", "--parent", item, "--output", f"{item}.txt"]
    task = fgraph([*add_task, "--check", "make test"], checkout, repo).out.split()[1]
    started = fgraph(["start", item], checkout, repo).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    fgraph(["start", task], worktree, repo)
    (worktree / f"{item}.txt").write_text(f"the work of {item}\n", encoding="utf-8")
    done = repo.commit_all(worktree, f"feat: do the work of {item}")
    fgraph(["complete", task, "--commit", done], worktree, repo)
    return item, worktree


def land(repo: FakeGit, item: str) -> Outcome:
    """Land the item on main."""
    return fgraph(["land", item, "--message", f"feat: land {item}"], repo.checkout, repo)


def version_tags(repo: FakeGit) -> list[str]:
    """The v* tags of the repository, by name."""
    return sorted(name for name in repo.tags if name.startswith("v"))


def project(tmp_path: Path, delivery: str) -> FakeGit:
    """The repository whose main is tagged v0.1.0, development on, under that delivery."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"[development]\nenabled = true\n{delivery}", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: start the project")
    repo.tag("v0.1.0", "main", "release v0.1.0")
    return repo


def installing(command: str = INSTALL) -> str:
    """The delivery table that installs by that command."""
    return f'[delivery]\ninstall = "{command}"\n'


@pytest.fixture
def started(tmp_path: Path) -> tuple[FakeGit, str]:
    """A project whose delivery installs, a Story with its Task completed, ready to land."""
    repo = project(tmp_path, installing())
    return repo, start_and_work(repo, ADD_STORY)[0]


class TestALandingThatInstalls:
    @pytest.fixture
    def landed(self, started: tuple[FakeGit, str]) -> Outcome:
        return land(*started)

    def test_the_file_the_install_writes_exists_at_the_top_of_main(
        self, landed: Outcome, started: tuple[FakeGit, str]
    ) -> None:
        assert (started[0].checkout / "INSTALLED").read_text(encoding="utf-8") == "installed"

    def test_the_output_of_the_landing_says_the_install_passed(self, landed: Outcome) -> None:
        assert landed.out.endswith(PASSED)

    def test_the_landing_exits_with_zero(self, landed: Outcome) -> None:
        assert landed.status == 0

    def test_show_of_the_work_item_lists_the_install_under_progress(
        self, landed: Outcome, started: tuple[FakeGit, str]
    ) -> None:
        repo, item = started
        shown = fgraph(["show", item], repo.checkout, repo).out
        assert f"installed: {INSTALL}" in shown


class TestAReleaseThatInstalls:
    @pytest.fixture
    def released(self, started: tuple[FakeGit, str]) -> Outcome:
        repo, item = started
        land(repo, item)
        fgraph(["verify", item, "--yes", "it holds"], repo.checkout, repo)
        (repo.checkout / "INSTALLED").unlink()
        return fgraph(["release", "--yes"], repo.checkout, repo)

    def test_the_tag_exists(self, released: Outcome, started: tuple[FakeGit, str]) -> None:
        assert version_tags(started[0]) == ["v0.1.0", "v0.2.0"]

    def test_the_output_of_the_release_says_the_install_passed_after_the_tag(
        self, released: Outcome
    ) -> None:
        assert released.out.endswith(f"\n{PASSED}")

    def test_the_install_ran_after_the_release(
        self, released: Outcome, started: tuple[FakeGit, str]
    ) -> None:
        assert (started[0].checkout / "INSTALLED").read_text(encoding="utf-8") == "installed"


class TestAnInstallThatFails:
    @pytest.fixture
    def landed(self, tmp_path: Path) -> tuple[Outcome, FakeGit, str]:
        repo = project(tmp_path, installing("exit 3"))
        item = start_and_work(repo, ADD_STORY)[0]
        return land(repo, item), repo, item

    def test_the_landing_exits_with_two(self, landed: tuple[Outcome, FakeGit, str]) -> None:
        assert landed[0].status == 2

    def test_the_warning_names_the_key_and_what_stands(
        self, landed: tuple[Outcome, FakeGit, str]
    ) -> None:
        assert landed[0].err == (
            UNCHECKED_WARNING + 'fgraph: error: delivery.install = "exit 3" exited with status 3'
            " -- the landing stands\n"
        )

    def test_the_story_stays_landed(self, landed: tuple[Outcome, FakeGit, str]) -> None:
        repo = landed[1]
        assert "Completed (1)" in fgraph(["status"], repo.checkout, repo).out

    def test_the_release_after_it_exits_with_two_and_leaves_the_tag(
        self, landed: tuple[Outcome, FakeGit, str]
    ) -> None:
        _, repo, item = landed
        fgraph(["verify", item, "--yes", "it holds"], repo.checkout, repo)
        released = fgraph(["release", "--yes"], repo.checkout, repo)
        assert (released.status, version_tags(repo)) == (2, ["v0.1.0", "v0.2.0"])

    def test_the_release_warns_that_the_tag_stands(
        self, landed: tuple[Outcome, FakeGit, str]
    ) -> None:
        _, repo, item = landed
        fgraph(["verify", item, "--yes", "it holds"], repo.checkout, repo)
        released = fgraph(["release", "--yes"], repo.checkout, repo)
        assert released.err.endswith(" -- the tag stands\n")


class TestTheInstallUnset:
    @pytest.fixture
    def landed(self, tmp_path: Path) -> Outcome:
        repo = project(tmp_path, "")
        return land(repo, start_and_work(repo, ADD_STORY)[0])

    def test_the_landing_says_no_install(self, landed: Outcome) -> None:
        assert "installed" not in landed.out

    def test_the_landing_exits_with_zero(self, landed: Outcome) -> None:
        assert landed.status == 0
