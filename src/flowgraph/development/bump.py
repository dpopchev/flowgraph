"""The bump of a release: the command of `[delivery] bump` run with the version, committed.

A release runs it after the version is computed and before the tag, at the top of the work tree
of main, so the tag sits on the commit that names the version. The tree is read clean before the
command, so the commit holds exactly the files the command changed. A command that fails leaves
its files in place: fgraph reverts nothing.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Never, assert_never

from flowgraph.development.commit import WorkTree
from flowgraph.development.gate import RunGate
from flowgraph.record import DELIVERY_BUMP, BumpedBy, Bumping
from flowgraph.record.layers import NotBumped

# What the command line holds in the place of the version.
PLACEHOLDER = "{version}"


class BumpError(Exception):
    """A bump refused: the tree is dirty before the command, or the command exits with a failure."""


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


def bump_release(bump: Bumping, work_tree: WorkTree, version: str, run_step: RunGate) -> str:
    """Run the bump at the top of the work tree and commit what it changed; the lines to say.

    Nothing is said for no bump. Raises BumpError naming the files when the tree is dirty before
    the command, and naming the key, the command and its status when the command fails, its
    files left in place. A command that changes no file commits nothing and says so.
    """
    match bump:
        case NotBumped():
            return ""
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
                return f"{DELIVERY_BUMP} changed no file\n"
            sha = work_tree.commit_files(_paths(changed), bump_message(version))
            return f"bumped to {version.removeprefix('v')} at {work_tree.short_sha(sha)}\n"
        case _ as unreachable:
            assert_never(unreachable)
