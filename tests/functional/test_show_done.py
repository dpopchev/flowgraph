"""The criterion of the steps of done: fgraph show of a completed work item lists the six.

Run end to end on a real git repository in a temporary directory with a bare origin beside it,
through the command and never a faked git; the identity of its commits and its tags comes from the
environment and no git config of the machine is read.
"""

import json
import re
import subprocess
from pathlib import Path

import pytest

from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

EFFECTS: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
DEVELOPMENT = '[development]\nenabled = true\ngate = "true"\n'
INSTALLING = '[delivery]\ninstall = "true"\n'
PUSHING = "[delivery]\npush = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
STEP = re.compile(r"^\s+(\w+)\s+(yes|no|off)(?:\s\s(.*))?$")


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def run(argv: list[str], cwd: Path) -> Outcome:
    """Run the command in cwd on the real git, the gate and the install really run."""
    return fgraph(argv, cwd, record=False, **EFFECTS)


def steps(shown: str) -> dict[str, tuple[str, str]]:
    """The answer and the detail of each step the text lists under Done, by step."""
    lines = shown.split("Done\n")[1].splitlines()
    return {m[1]: (m[2], m[3] or "") for m in (STEP.fullmatch(line) for line in lines) if m}


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit and tag from the environment, and no git config."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def landed(tmp_path: Path, delivery: str) -> Path:
    """A checkout of main tracking a bare origin, a Story landed on it under that delivery.

    The commit that sets the configuration is pushed; the landing is not, so the origin is behind.
    """
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch", "main", str(origin))
    checkout = tmp_path / "project"
    checkout.mkdir()
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{DEVELOPMENT}{delivery}", encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: set the configuration")
    git(checkout, "remote", "add", "origin", str(origin))
    git(checkout, "push", "--quiet", "--set-upstream", "origin", "main")
    run(ADD_STORY, checkout)
    add_task = ["add", "task", "a task title", "--parent", "S-0001", "--output", "S-0001.txt"]
    run([*add_task, "--check", "make test"], checkout)
    started = run(["start", "S-0001"], checkout).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    run(["start", "T-0001"], worktree)
    (worktree / "S-0001.txt").write_text("the work\n", encoding="utf-8")
    git(worktree, "add", "S-0001.txt")
    git(worktree, "commit", "--quiet", "--message", "feat: do the work")
    run(["complete", "T-0001", "--commit", git(worktree, "rev-parse", "HEAD")], worktree)
    run(["land", "S-0001", "--message", "feat: land S-0001"], checkout)
    return checkout


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A Story landed under a delivery that installs and does not push."""
    return landed(tmp_path, INSTALLING)


def shown(checkout: Path) -> dict[str, tuple[str, str]]:
    """The steps of S-0001 as fgraph show lists them."""
    return steps(run(["show", "S-0001"], checkout).out)


def test_after_the_landing_merged_is_yes_with_the_commit_of_main(checkout: Path) -> None:
    done = git(checkout, "log", "-1", "--abbrev=7", "--format=%h", "--grep=^feat: land S-0001")
    assert shown(checkout)["merged"] == ("yes", done)


def test_after_the_landing_tagged_is_no(checkout: Path) -> None:
    assert shown(checkout)["tagged"] == ("no", "")


def test_the_tests_are_yes_with_the_gate_of_the_configuration(checkout: Path) -> None:
    assert shown(checkout)["tests"] == ("yes", "true")


def test_the_record_is_no_before_the_answer_of_verify(checkout: Path) -> None:
    assert shown(checkout)["record"] == ("no", "1 completed, 0 open, verified no")


def test_the_record_is_yes_once_verify_answered_yes(checkout: Path) -> None:
    run(["verify", "S-0001", "--yes", "it holds"], checkout)
    assert shown(checkout)["record"] == ("yes", "1 completed, 0 open, verified yes")


def test_after_the_release_tagged_is_yes_with_its_tag(checkout: Path) -> None:
    run(["verify", "S-0001", "--yes", "it holds"], checkout)
    run(["release"], checkout)
    assert shown(checkout)["tagged"] == ("yes", "v0.1.0")


def test_with_the_push_off_pushed_is_off(checkout: Path) -> None:
    assert shown(checkout)["pushed"] == ("off", "")


class TestAPushThatTheOriginIsBehind:
    @pytest.fixture
    def behind(self, tmp_path: Path) -> Path:
        """A Story landed under a delivery that pushes, set after the landing, none pushed."""
        checkout = landed(tmp_path, INSTALLING)
        config = checkout / ".fgraph" / "config.toml"
        config.write_text(f"{DEVELOPMENT}{PUSHING}", encoding="utf-8")
        git(checkout, "commit", "--quiet", "--message", "chore: push", "--", str(config))
        return checkout

    def test_pushed_is_no_while_the_remote_is_behind(self, behind: Path) -> None:
        assert shown(behind)["pushed"] == ("no", "")

    def test_pushed_is_yes_once_main_is_pushed(self, behind: Path) -> None:
        git(behind, "push", "--quiet", "origin", "main")
        assert shown(behind)["pushed"] == ("yes", "")


def test_with_the_install_unset_installed_is_off(tmp_path: Path) -> None:
    assert shown(landed(tmp_path, ""))["installed"] == ("off", "")


def test_with_the_install_set_and_run_installed_is_yes(checkout: Path) -> None:
    assert shown(checkout)["installed"] == ("yes", "")


def test_the_json_lists_the_same_answer_of_merged(checkout: Path) -> None:
    document = json.loads(run(["show", "S-0001", "--format", "json"], checkout).out)
    assert document["done"]["merged"]["answer"] == "yes"


def test_the_show_leaves_git_status_clean(checkout: Path) -> None:
    shown(checkout)
    assert git(checkout, "status", "--porcelain") == ""


def test_the_show_leaves_the_record_as_it_was(checkout: Path) -> None:
    before = git(checkout, "rev-parse", "HEAD")
    shown(checkout)
    assert git(checkout, "rev-parse", "HEAD") == before
