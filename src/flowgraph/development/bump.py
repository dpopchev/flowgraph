"""The bump of a release: the command of `[delivery] bump` run with the version, committed.

A release runs it after the version is computed and before the tag, at the top of the work tree
of main, so the tag sits on the commit that names the version. The tree is read clean before the
command, so the commit holds exactly the files the command changed. A command that fails leaves
its files in place: fgraph reverts nothing.
"""

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Never, assert_never

from flowgraph.development.commit import WorkTree
from flowgraph.development.gate import RunGate
from flowgraph.development.steps import CommitAhead
from flowgraph.record import DELIVERY_BUMP, BumpedBy, Bumping
from flowgraph.record.layers import NotBumped

# What the command line holds in the place of the version.
PLACEHOLDER = "{version}"


class BumpError(Exception):
    """A bump refused: the tree is dirty before the command, or the command exits with a failure."""


@dataclass(frozen=True)
class Skipped:
    """No bump is set: nothing is run and nothing is committed."""


@dataclass(frozen=True)
class Unchanged:
    """The command ran and changed no file, so nothing is committed."""


@dataclass(frozen=True)
class Committed:
    """A commit of the bump: the version without its v, the short sha the tree gives and the
    whole sha."""

    version: str
    sha: str
    commit: str


Bumped = Skipped | Unchanged | Committed


def no_step(*_: object) -> Never:
    """A runner that a release without a bump is given: it is never called."""
    raise AssertionError("a release runs no command unless delivery.bump is set")


def bump_command(command: str, version: str) -> str:
    """The command line with X.Y.Z, the version without its v, in place of {version}.

    A replace, never a format, so the braces of a shell line are left alone.
    """
    return command.replace(PLACEHOLDER, version.removeprefix("v"))


def bump_message(version: str) -> str:
    """The subject of the commit of the bump."""
    return f"chore(release): bump the version to {version.removeprefix('v')}"


def _paths(names: Sequence[str]) -> list[Path]:
    """The files named, as paths from the top."""
    return [Path(name) for name in names]


def bump_release(bump: Bumping, work_tree: WorkTree, version: str, run_step: RunGate) -> Bumped:
    """Run the bump at the top of the work tree and commit what it changed; what it did.

    Raises BumpError naming the files when the tree is dirty before the command, and naming the
    key, the command and its status when the command fails, its files left in place. A command
    that changes no file commits nothing and is Unchanged.
    """
    match bump:
        case NotBumped():
            return Skipped()
        case BumpedBy(command):
            dirty = work_tree.uncommitted_files()
            if dirty:
                raise BumpError(
                    f"{DELIVERY_BUMP} runs on a clean tree: commit or take back {', '.join(dirty)}"
                )
            line = bump_command(command, version)
            status = run_step(line, work_tree.path)
            changed = work_tree.uncommitted_files()
            if status != 0:
                written = f"{DELIVERY_BUMP} = {json.dumps(command)}"
                left = f"; the files it changed stay: {', '.join(changed)}" if changed else ""
                raise BumpError(f"{written} exited with status {status}{left}")
            if not changed:
                return Unchanged()
            sha = work_tree.commit_files(_paths(changed), bump_message(version))
            return Committed(version.removeprefix("v"), work_tree.short_sha(sha), sha)
        case _ as unreachable:
            assert_never(unreachable)


def bump_said(bumped: Bumped) -> str:
    """The line a release says of its bump; nothing for no bump."""
    match bumped:
        case Skipped():
            return ""
        case Unchanged():
            return f"{DELIVERY_BUMP} changed no file\n"
        case Committed(version, sha):
            return f"bumped to {version} at {sha}\n"
        case _ as unreachable:
            assert_never(unreachable)


def bumped_before(
    commits: Iterable[CommitAhead],
    version: str,
    bump: Bumping,
    work_tree: WorkTree,
    run_step: RunGate,
) -> frozenset[str]:
    """The whole sha of each commit given that is the bump of that version an earlier run made.

    Such a commit has the subject of the bump, and the command, run with the version in a
    worktree of its first parent, makes there exactly the files of the commit: one that changes
    any other file, or whose command fails there, is none. Nothing for no bump.
    """
    if not isinstance(bump, BumpedBy):
        return frozenset()
    line = bump_command(bump.command, version)
    subject = bump_message(version)
    return frozenset(
        each.sha
        for each in commits
        if each.subject == subject and _made_by(each.sha, line, work_tree, run_step)
    )


def _made_by(sha: str, line: str, work_tree: WorkTree, run_step: RunGate) -> bool:
    """Whether the command line, run in a worktree of the first parent of the commit, makes
    exactly the files of the commit there; the worktree is removed whatever the command does."""
    with work_tree.checked_out_at(f"{sha}^") as folder:
        if run_step(line, folder) != 0:
            return False
        return not work_tree.release.differs_from(folder, sha)
