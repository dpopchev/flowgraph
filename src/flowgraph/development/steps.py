"""The steps only a landing and only a release take in a work tree, as the values they hold.

Each step is a callable bound to the work tree by open_git of flowgraph.development.commit; a
work tree built without them holds NO_LANDING and NO_RELEASE, whose every step refuses.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Never


def _lands_nothing(*_: object) -> Never:
    """A step of a landing in a work tree built without them: a contract, it lands nothing."""
    raise AssertionError("a work tree built without the steps of a landing takes none")


def _lists_none(*_: object) -> list[str]:
    """The `behind_main` of a work tree built without it: main changed no file since the branch."""
    return []


@dataclass(frozen=True)
class CommitAhead:
    """A commit main holds that its remote lacks: its whole sha, its subject and the files it
    changes on its own, a merge by those it changes from every parent."""

    sha: str
    subject: str
    files: tuple[str, ...]


@dataclass(frozen=True)
class LandingSteps:
    """The steps only a landing takes in a work tree, each bound to it and asked on the checkout
    of main.

    The docstring after each field is the expectation of the step: its arguments, what it
    answers and when it refuses. A refusal is GitError, as of WorkTree.
    """

    merge: Callable[[str], str | None]
    """merge(branch) -> None: the merge is held, the files merged are in the folder, no commit
    made | the short sha main is on: the branch brings nothing, nothing is held | raises
    MergeConflictError("main and <branch> conflict in <files> -- nothing is merged; run fgraph
    sync in its worktree") | refuses: a merge is held already, left as it is, or any other
    cause; nothing is merged."""
    abort_merge: Callable[[], None]
    """abort_merge() -> None: the files the merge brought are as HEAD has them, a change of a
    gate to them dropped and any other change kept; nothing when none is held."""
    commit_merge: Callable[[str], str]
    """commit_merge(message) -> the short sha of a commit with two parents | refuses: the merge
    is still held."""
    commit_squash: Callable[[str], str]
    """commit_squash(message) -> the short sha of a commit with one parent, of the merge held |
    refuses: nothing is held, or the commit is refused; nothing is merged then and a change not
    staged stays."""
    can_fast_forward: Callable[[str], bool]
    """can_fast_forward(branch) -> True when the branch holds every commit this work tree is on
    | False | refuses: no such branch."""
    fast_forward: Callable[[str], str]
    """fast_forward(branch) -> the short sha of the tip, the folder has its files, no commit
    made | refuses when can_fast_forward is False; nothing is merged."""
    remove_worktree: Callable[[Path], None]
    """remove_worktree(path) -> None: the folder is gone | refuses: it holds a changed or an
    untracked file, and stays."""
    delete_branch: Callable[[str], None]
    """delete_branch(branch) -> None | refuses: not merged, or checked out in a worktree, so
    remove_worktree comes first."""
    delete_unmerged_branch: Callable[[str], None]
    """delete_unmerged_branch(branch) -> None, merged or not, the step of a branch landed by
    squash | refuses: checked out."""
    push: Callable[[str], str]
    """push(branch) -> the name of the remote, the branch pushed to the branch it tracks |
    raises GitError("<branch> tracks no branch of a remote to push to") | refuses: the remote
    cannot be reached or is ahead; main here stays as it is."""
    upstream: Callable[[str], tuple[str, str]]
    """upstream(branch) -> (remote, its ref there) | raises GitError("<branch> tracks no branch
    of a remote to push to")."""
    publish: Callable[[str, str], str] = _lands_nothing
    """publish(branch, beside) -> the name of the remote `beside` tracks, the branch there under
    its own name, no upstream set | raises as upstream, of `beside` | refuses as push."""
    behind_main: Callable[[str, Path], list[str]] = _lists_none
    """behind_main(branch, inside) -> the files main changed since the branch left it, outside
    the directory `inside` and whose content on main differs from the branch's, so its own
    squash lists none | []."""
    remote_url: Callable[[str], str] = _lands_nothing
    """remote_url(beside) -> the url of the remote `beside` tracks, as git has it | raises
    GitError("<beside> tracks no branch of a remote to push to")."""
    catch_up: Callable[[str], str] = _lands_nothing
    """catch_up(branch) -> the short sha the branch is then on, fetched from the branch it tracks
    on its remote and merged into it, a fast-forward when it can be one | raises
    GitError("<branch> tracks no branch of a remote to push to") | refuses: the remote cannot be
    reached, or the merge conflicts (aborted); the branch stays where it was."""
    ahead: Callable[[str], list[CommitAhead]] = _lands_nothing
    """ahead(branch) -> each CommitAhead the branch holds that the branch it tracks on its
    remote lacks, newest first, read after a fetch of it | [] | raises GitError("<branch>
    tracks no branch of a remote to push to") | refuses: the remote cannot be reached."""
    push_to: Callable[[str, str], str] = _lands_nothing
    """push_to(branch, target) -> the name of the remote the branch tracks, the branch there
    as the branch `target`, no local branch made and no upstream set | raises as ahead |
    refuses: the remote refuses it, or it is no fast-forward there."""
    remote_tip: Callable[[str, str], str | None] = _lands_nothing
    """remote_tip(branch, beside) -> the full sha the branch is at on the remote `beside` tracks,
    read from the remote itself | None: the remote holds no such branch | raises as upstream, of
    `beside` | refuses: the remote cannot be reached."""
    delete_remote: Callable[[str, str, str], str] = _lands_nothing
    """delete_remote(branch, beside, tip) -> the name of the remote `beside` tracks, the branch
    gone from it, deleted only where it is still at `tip` | raises as upstream, of `beside` |
    refuses: the branch is gone or moved since (git says stale info), or the remote refuses the
    deletion, as a policy of the host does."""


# The steps of a landing in a work tree built without them: each one refuses, as no such work
# tree lands.
NO_LANDING = LandingSteps(*([_lands_nothing] * 11))


def _releases_nothing(*_: object) -> Never:
    """A step of a release in a work tree built without them: a contract, it tags nothing."""
    raise AssertionError("a work tree built without the steps of a release takes none")


def _counts_nothing(*_: object) -> int:
    """The `commits_since` of a work tree built without it: no commit since the tag, so none is
    released alone."""
    return 0


def _differs_nowhere(*_: object) -> list[str]:
    """The `differs_from` of a work tree built without it: the folder is the commit."""
    return []


@dataclass(frozen=True)
class ReleaseSteps:
    """The steps only a release takes in a work tree, each bound to it.

    The docstring after each field is the expectation of the step: its arguments, what it
    answers and when it refuses. A refusal is GitError, as of WorkTree.
    """

    find_tags: Callable[[str], list[str]]
    """find_tags(pattern) -> the names of the tags matching the glob, by name | []."""
    holds_commit: Callable[[str, str], bool | None]
    """holds_commit(tag, commit) -> True: the tag is the commit or comes after it | False |
    None: git knows no such commit | refuses: no such tag."""
    tagged_at: Callable[[str], datetime]
    """tagged_at(tag) -> when it was made, an aware datetime, that of its commit for a light tag
    | raises GitError("<tag> is no tag of the repository")."""
    make_tag: Callable[[str, str, str], str]
    """make_tag(tag, message, branch) -> the short sha of the head of the branch, annotated with
    the tag | refuses: the tag is there and stays, or git has no identity."""
    push_tag: Callable[[str, str], str]
    """push_tag(branch, tag) -> the name of the remote the branch tracks | raises GitError("<branch>
    tracks no branch of a remote to push to") | refuses: the remote holds a tag of that name."""
    commits_since: Callable[[str], int] = _counts_nothing
    """commits_since(tag) -> the number of commits on main since the tag, the head of main
    included when it is not the tag's | raises GitError when git cannot count them, as of a tag
    that is none."""
    differs_from: Callable[[Path, str], list[str]] = _differs_nowhere
    """differs_from(folder, commit) -> the paths from the top whose file in the folder, a
    worktree checked out by checked_out_at, differs from the commit, one added or gone included
    and one git ignores left out | [] | refuses: a commit git does not know."""


# The steps of a release in a work tree built without them: each one refuses.
NO_RELEASE = ReleaseSteps(*([_releases_nothing] * 5))
