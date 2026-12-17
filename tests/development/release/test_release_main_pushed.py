"""The release pushes main before its tag, bump or none, when the remote lacks commits (S-0341)."""

from dataclasses import replace
from typing import Never

import pytest

from flowgraph.development.commit import Said
from flowgraph.development.git import GitError
from flowgraph.development.release import release_trunk
from flowgraph.development.steps import CommitAhead
from flowgraph.record import Config, make_config
from tests.development.release.test_release_bump import (
    BUMPED_PUSHED,
    RECORD,
    World,
    store,
)

PUSHED = make_config("[delivery]\npush = true\n")
HELD_PUSHED = make_config('[delivery]\npush = true\napprover = "developer"\n')
UNPUSHED = make_config("")
BY_HAND = "run git push origin refs/heads/main:refs/heads/main, then run fgraph release"
POLICY = "TF402455: pull request alone"


def lacking(_: str) -> list[CommitAhead]:
    return [CommitAhead("a" * 40, "feat: a", ("a.txt",))]


def refuse(words: str):
    def push(branch: str) -> str:
        raise GitError(words)

    return push


def release(world: World, config: Config, **steps: object) -> Said:
    tree = world.tree()
    tree = replace(tree, landing=replace(tree.landing, **steps))
    return release_trunk(
        None, store(), RECORD, lambda _: tree, config, yes=True, run_step=world.run
    )


def test_main_is_pushed_before_the_tag_when_the_remote_lacks_its_commits() -> None:
    world = World(changed=())
    said = release(world, PUSHED, ahead=lacking)
    assert world.kinds() == ["push-main", "tag", "push-tag"]
    assert said.out.startswith("pushed main to origin\ntagged v0.2.0")


def test_main_is_not_pushed_and_no_line_says_so_when_the_remote_holds_it() -> None:
    world = World(changed=())
    said = release(world, PUSHED)
    assert world.kinds() == ["tag", "push-tag"]
    assert "pushed main" not in said.out


def test_nothing_is_asked_of_the_remote_with_the_push_off() -> None:
    def never_asked(_: str) -> Never:
        raise AssertionError("the remote is not asked")

    world = World(changed=())
    release(world, UNPUSHED, ahead=never_asked, upstream=never_asked)
    assert world.kinds() == ["tag"]


def test_a_bump_pushes_main_once() -> None:
    world = World()
    release(world, BUMPED_PUSHED, ahead=lacking)
    assert world.kinds().count("push-main") == 1


@pytest.mark.parametrize("config", [PUSHED, BUMPED_PUSHED])
def test_a_refused_push_says_the_command_with_a_bump_and_without(config: Config) -> None:
    world = World(changed=("VERSION",))
    said = release(world, config, ahead=lacking, push=refuse("git failed: refused"))
    assert said.status == 2
    assert f"main is not pushed, v0.2.0 is not made -- {BY_HAND} --version v0.2.0" in said.warning
    assert "tag" not in world.kinds()


def test_a_bump_line_stays_before_the_refusal() -> None:
    world = World()
    said = release(world, BUMPED_PUSHED, push=refuse("git failed: refused"))
    assert said.out == "bumped to 0.2.0 at b0b0b0b\n"


def test_a_policy_refusal_names_the_key_and_no_command_by_hand() -> None:
    said = release(World(changed=()), PUSHED, ahead=lacking, push=refuse(POLICY))
    assert 'set delivery.main = "pull-request"' in said.warning
    assert "run git push" not in said.warning
    assert said.warning.endswith("then run fgraph release --version v0.2.0\n")


def test_a_release_held_for_the_developer_names_the_flag() -> None:
    said = release(World(changed=()), HELD_PUSHED, ahead=lacking, push=refuse("refused"))
    assert "fgraph release --version v0.2.0 --approved" in said.warning


def test_a_main_with_no_upstream_is_refused_before_the_bump() -> None:
    def none(_: str) -> Never:
        raise GitError("main tracks no branch of a remote to push to")

    world = World()
    with pytest.raises(GitError, match=r"main is not pushed, v0\.2\.0 is not made"):
        release(world, BUMPED_PUSHED, upstream=none)
    assert world.kinds() == []
