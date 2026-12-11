"""The criterion of delivery.bump: `fgraph release` runs the command with the version, commits it.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, with the
real runner of the command; no git process is started (F-0047#1). The tag holds the files of the
commit it is on, so the file under the tag is read from that commit.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

EFFECTS: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
BUMP = "printf '%s\\n' {version} > VERSION"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, with the real runner of commands."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**EFFECTS, **effects})


def land(repo: FakeGit, add: Sequence[str]) -> None:
    """Add one work item and a Task, start, work and land it, then keep the yes of its closing."""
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
    fgraph(["land", item, "--message", f"feat: land {item}"], checkout, repo)
    fgraph(["verify", item, "--yes", "it holds"], checkout, repo)


def version_tags(repo: FakeGit) -> list[str]:
    """The v* tags of the repository, by name."""
    return sorted(name for name in repo.tags if name.startswith("v"))


def project(tmp_path: Path, delivery: str) -> FakeGit:
    """The repository whose main is tagged v0.1.0, holding a VERSION file, the development on."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"[development]\nenabled = true\n{delivery}", encoding="utf-8")
    (repo.checkout / "VERSION").write_text("0.1.0\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: start the project")
    repo.tag("v0.1.0", "main", "release v0.1.0")
    return repo


def under(repo: FakeGit, tag: str) -> bytes:
    """The VERSION file of the commit the tag is on."""
    return repo.commits[repo.tags[tag].sha].tree["VERSION"]


@pytest.fixture
def bumped(tmp_path: Path) -> FakeGit:
    """A project whose release bumps VERSION, a Story landed and verified."""
    repo = project(tmp_path, f'[delivery]\nbump = "{BUMP}"\n')
    land(repo, ADD_STORY)
    return repo


class TestAReleaseThatBumpsTheVersion:
    @pytest.fixture
    def released(self, bumped: FakeGit) -> Outcome:
        return fgraph(["release", "--yes"], bumped.checkout, bumped)

    def test_the_tag_exists(self, released: Outcome, bumped: FakeGit) -> None:
        assert version_tags(bumped) == ["v0.1.0", "v0.2.0"]

    def test_the_file_under_the_tag_names_the_version(
        self, released: Outcome, bumped: FakeGit
    ) -> None:
        assert under(bumped, "v0.2.0") == b"0.2.0\n"

    def test_the_commit_under_the_tag_is_the_bump(self, released: Outcome, bumped: FakeGit) -> None:
        subject = bumped.commits[bumped.tags["v0.2.0"].sha].message
        assert subject == "chore(release): bump the version to 0.2.0"

    def test_the_tag_is_on_the_head_of_main(self, released: Outcome, bumped: FakeGit) -> None:
        assert bumped.tags["v0.2.0"].sha == bumped.heads["main"]

    def test_release_says_the_bump_then_the_tag(self, released: Outcome, bumped: FakeGit) -> None:
        short = bumped.heads["main"][:7]
        assert released.out == f"bumped to 0.2.0 at {short}\ntagged v0.2.0 at {short}\n"


class TestAReleaseWhoseBumpCommandFails:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> tuple[Outcome, FakeGit]:
        repo = project(tmp_path, '[delivery]\nbump = "exit 3 # {version}"\n')
        land(repo, ADD_STORY)
        return fgraph(["release", "--yes"], repo.checkout, repo), repo

    def test_release_exits_with_two(self, refused: tuple[Outcome, FakeGit]) -> None:
        assert refused[0].status == 2

    def test_the_line_names_the_key(self, refused: tuple[Outcome, FakeGit]) -> None:
        assert (
            'fgraph: error: delivery.bump = "exit 3 # {version}" exited with status 3'
            in refused[0].err
        )

    def test_no_tag_is_made(self, refused: tuple[Outcome, FakeGit]) -> None:
        assert version_tags(refused[1]) == ["v0.1.0"]


def test_a_failed_bump_makes_no_commit(tmp_path: Path) -> None:
    repo = project(tmp_path, '[delivery]\nbump = "exit 3 # {version}"\n')
    land(repo, ADD_STORY)
    before = repo.heads["main"]
    fgraph(["release", "--yes"], repo.checkout, repo)
    assert repo.heads["main"] == before


def test_a_release_with_the_bump_unset_tags_the_head_of_main(tmp_path: Path) -> None:
    repo = project(tmp_path, "")
    land(repo, ADD_STORY)
    fgraph(["release", "--yes"], repo.checkout, repo)
    assert repo.tags["v0.2.0"].sha == repo.heads["main"]


def test_a_release_with_the_bump_unset_leaves_the_file_as_it_is(tmp_path: Path) -> None:
    repo = project(tmp_path, "")
    land(repo, ADD_STORY)
    fgraph(["release", "--yes"], repo.checkout, repo)
    assert under(repo, "v0.2.0") == b"0.1.0\n"
