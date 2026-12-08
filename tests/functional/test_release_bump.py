"""The criterion of delivery.bump: `fgraph release` runs the command with the version, commits it.

Run end to end on a real git repository in a temporary directory with the real runner of the
command; the identity of its commits and its tags comes from the environment and no git config
of the machine is read.
"""

import subprocess
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

EFFECTS: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
BUMP = "printf '%s\\n' {version} > VERSION"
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


def land(checkout: Path, add: Sequence[str]) -> None:
    """Add one work item and a Task, start, work and land it, then keep the yes of its closing."""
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
    fgraph(["land", item, "--message", f"feat: land {item}"], checkout, record=False, **EFFECTS)
    fgraph(["verify", item, "--yes", "it holds"], checkout, record=False, **EFFECTS)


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
    """The checkout of main tagged v0.1.0, holding a VERSION file, the development turned on."""
    checkout = tmp_path / "project"
    checkout.mkdir()
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"[development]\nenabled = true\n{delivery}", encoding="utf-8")
    (checkout / "VERSION").write_text("0.1.0\n", encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml", "VERSION")
    git(checkout, "commit", "--quiet", "--message", "chore: start the project")
    git(checkout, "tag", "--annotate", "--message", "release v0.1.0", "v0.1.0")
    return checkout


@pytest.fixture
def bumped(tmp_path: Path) -> Path:
    """A project whose release bumps VERSION, a Story landed and verified."""
    checkout = project(tmp_path, f'[delivery]\nbump = "{BUMP}"\n')
    land(checkout, ADD_STORY)
    return checkout


class TestAReleaseThatBumpsTheVersion:
    @pytest.fixture
    def released(self, bumped: Path) -> Outcome:
        return fgraph(["release"], bumped, record=False, **EFFECTS)

    def test_the_tag_exists(self, released: Outcome, bumped: Path) -> None:
        assert git(bumped, "tag", "--list", "v*") == "v0.1.0\nv0.2.0"

    def test_the_file_under_the_tag_names_the_version(
        self, released: Outcome, bumped: Path
    ) -> None:
        assert git(bumped, "show", "v0.2.0:VERSION") == "0.2.0"

    def test_the_commit_under_the_tag_is_the_bump(self, released: Outcome, bumped: Path) -> None:
        subject = git(bumped, "log", "-1", "--format=%s", "v0.2.0^{commit}")
        assert subject == "chore(release): bump the version to 0.2.0"

    def test_the_tag_is_on_the_head_of_main(self, released: Outcome, bumped: Path) -> None:
        assert git(bumped, "rev-parse", "v0.2.0^{commit}") == git(bumped, "rev-parse", "main")

    def test_release_says_the_bump_then_the_tag(self, released: Outcome, bumped: Path) -> None:
        short = git(bumped, "rev-parse", "--short", "main")
        assert released.out == f"bumped to 0.2.0 at {short}\ntagged v0.2.0 at {short}\n"


class TestAReleaseWhoseBumpCommandFails:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Outcome:
        checkout = project(tmp_path, '[delivery]\nbump = "exit 3 # {version}"\n')
        land(checkout, ADD_STORY)
        return fgraph(["release"], checkout, record=False, **EFFECTS)

    def test_release_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_the_line_names_the_key(self, refused: Outcome) -> None:
        assert (
            'fgraph: error: delivery.bump = "exit 3 # {version}" exited with status 3'
            in refused.err
        )

    def test_no_tag_is_made(self, refused: Outcome, tmp_path: Path) -> None:
        assert git(tmp_path / "project", "tag", "--list", "v*") == "v0.1.0"


def test_a_failed_bump_makes_no_commit(tmp_path: Path) -> None:
    checkout = project(tmp_path, '[delivery]\nbump = "exit 3 # {version}"\n')
    land(checkout, ADD_STORY)
    before = git(checkout, "rev-parse", "main")
    fgraph(["release"], checkout, record=False, **EFFECTS)
    assert git(checkout, "rev-parse", "main") == before


def test_a_release_with_the_bump_unset_tags_the_head_of_main(tmp_path: Path) -> None:
    checkout = project(tmp_path, "")
    land(checkout, ADD_STORY)
    fgraph(["release"], checkout, record=False, **EFFECTS)
    assert git(checkout, "rev-parse", "v0.2.0^{commit}") == git(checkout, "rev-parse", "main")


def test_a_release_with_the_bump_unset_leaves_the_file_as_it_is(tmp_path: Path) -> None:
    checkout = project(tmp_path, "")
    land(checkout, ADD_STORY)
    fgraph(["release"], checkout, record=False, **EFFECTS)
    assert git(checkout, "show", "v0.2.0:VERSION") == "0.1.0"
