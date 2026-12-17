"""The refusal of a push of main at its merge names the case and the key a policy of the remote is
answered by, on a line of its own after the words of git; another refusal names no key."""

from dataclasses import replace
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import NO_LANDING, WorkTree
from flowgraph.development.delivery import pushed_at_merge
from flowgraph.development.git import GitError

pytestmark = pytest.mark.command

ITEM = "S-0001"
SHA = "3e9ae5c"
POLICY = (
    "git push --quiet origin refs/heads/main:refs/heads/main failed: "
    "remote: TF402455: Pushes to this branch require a pull request."
)
OTHER = "git push --quiet origin refs/heads/main:refs/heads/main failed: rejected"
KEY = (
    'origin takes changes of main by pull request alone: set delivery.main = "pull-request", '
    'development.merge = "pull-request" and tracker.name with fgraph config set, '
    f"then run fgraph land {ITEM} again"
)
MERGED = f"{ITEM} is merged at {SHA} and not completed -- run fgraph land {ITEM} again"


def _never(*_: object) -> Never:
    """A step the push never takes: it asks only the push and the upstream of the landing."""
    raise AssertionError("the push takes no step but the push of the landing")


def work_tree(push: object) -> WorkTree:
    """A work tree whose every step is a contract, but its landing's push and upstream."""
    return WorkTree(
        path=Path("/project"),
        commit_files=_never,
        add_worktree=_never,
        current_branch=_never,
        find_branches=_never,
        find_worktree=_never,
        find_worktrees=_never,
        landing=replace(NO_LANDING, push=push, upstream=lambda _: ("origin", "refs/heads/main")),
    )


def refused_by_policy(branch: str) -> str:
    """A push of main the remote refuses for its policy, with the marker in its words."""
    raise GitError(POLICY)


def refused_for_another_reason(branch: str) -> str:
    """A push of main the remote refuses for no policy."""
    raise GitError(OTHER)


def test_a_policy_refusal_at_the_merge_names_the_case_and_the_key() -> None:
    with pytest.raises(GitError) as raised:
        pushed_at_merge(ITEM, SHA, work_tree(refused_by_policy))
    assert str(raised.value) == f"{POLICY} -- {MAIN} is not pushed -- {MERGED}\n{KEY}"


def test_another_refusal_at_the_merge_names_no_key() -> None:
    with pytest.raises(GitError) as raised:
        pushed_at_merge(ITEM, SHA, work_tree(refused_for_another_reason))
    assert str(raised.value) == f"{OTHER} -- {MAIN} is not pushed -- {MERGED}"
