"""The criterion of S-0341: `fgraph release` pushes a main ahead of its remote before the tag.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, with the
real runner of the command; no git process is started (F-0047#1). The printed commands of a
refusal are read from its error output and run on the fake, the push first, then the release.
"""

import shlex
from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_bump import ADD_STORY, BUMP, land, version_tags

pytestmark = pytest.mark.functional

EFFECTS: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}
PUSH = "[delivery]\npush = true\n"
BUMPED = f'{PUSH}bump = "{BUMP}"\n'


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, with the real runner of commands."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**EFFECTS, **effects})


def ahead(tmp_path: Path, delivery: str) -> FakeGit:
    """A project whose main is tagged v0.1.0, tracks the origin, and holds a landed Story the
    origin lacks; the delivery is set once the Story is landed, so the landing pushes nothing."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    (repo.checkout / "VERSION").write_text("0.1.0\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: start the project")
    repo.tag("v0.1.0", "main", "release v0.1.0")
    repo.track("main")
    land(repo, ADD_STORY)
    config.write_text(f"[development]\nenabled = true\n{delivery}", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: set the delivery")
    return repo


def printed(refusal: Outcome) -> tuple[list[str], list[str]]:
    """The command to push main and the command to release again, from the error output."""
    said = refusal.err.strip().split(" -- run ")[-1]
    push, _, release = said.partition(", then run ")
    return shlex.split(push), shlex.split(release)[1:]


def taken(repo: FakeGit, push: list[str]) -> None:
    """Run the printed push on the fake: the refusal is over, and main goes to the ref named."""
    repo.refused_pushes.clear()
    repo.push_to("main", push[-1].split(":")[1].removeprefix("refs/heads/"))


@pytest.fixture(params=[PUSH, BUMPED], ids=["no-bump", "bump"])
def repo(request: pytest.FixtureRequest, tmp_path: Path) -> FakeGit:
    return ahead(tmp_path, request.param)


class TestAReleaseWhoseMainIsAheadOfItsRemote:
    @pytest.fixture
    def released(self, repo: FakeGit) -> Outcome:
        return fgraph(["release", "--yes"], repo.checkout, repo)

    def test_it_exits_with_zero(self, released: Outcome) -> None:
        assert released.status == 0

    def test_it_says_main_is_pushed_on_a_line_of_its_own(self, released: Outcome) -> None:
        assert "pushed main to origin\n" in released.out

    def test_the_remote_main_holds_the_tagged_commit(
        self, released: Outcome, repo: FakeGit
    ) -> None:
        assert repo.remote().heads["main"] == repo.tags["v0.2.0"].sha

    def test_the_tag_is_pushed_too(self, released: Outcome, repo: FakeGit) -> None:
        assert "v0.2.0" in repo.remote().tags


class TestAReleaseWhoseMainIsRefused:
    @pytest.fixture
    def refused(self, repo: FakeGit) -> Outcome:
        repo.refused_pushes.add("main")
        return fgraph(["release", "--yes"], repo.checkout, repo)

    def test_it_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_it_says_main_is_not_pushed_and_the_tag_not_made(self, refused: Outcome) -> None:
        assert "main is not pushed, v0.2.0 is not made -- run git push origin" in refused.err

    def test_no_tag_is_made(self, refused: Outcome, repo: FakeGit) -> None:
        assert version_tags(repo) == ["v0.1.0"]

    def test_the_commands_it_prints_push_main_then_make_the_release(
        self, refused: Outcome, repo: FakeGit
    ) -> None:
        push, again = printed(refused)
        taken(repo, push)
        fgraph(again, repo.checkout, repo)
        assert repo.remote().heads["main"] == repo.tags["v0.2.0"].sha

    def test_the_release_it_prints_exits_with_zero(self, refused: Outcome, repo: FakeGit) -> None:
        push, again = printed(refused)
        taken(repo, push)
        assert fgraph(again, repo.checkout, repo).status == 0


def test_a_main_the_remote_holds_already_releases_with_no_line_on_main(tmp_path: Path) -> None:
    repo = ahead(tmp_path, PUSH)
    repo.remote().heads["main"] = repo.heads["main"]
    assert "pushed main" not in fgraph(["release", "--yes"], repo.checkout, repo).out


def test_the_push_of_the_delivery_off_pushes_no_main(tmp_path: Path) -> None:
    repo = ahead(tmp_path, "")
    before = repo.remote().heads["main"]
    fgraph(["release", "--yes"], repo.checkout, repo)
    assert repo.remote().heads["main"] == before
