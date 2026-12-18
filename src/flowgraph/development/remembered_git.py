"""open_git remembered for one run: git is asked once for what it answers again (U-0124).

The memo lives as long as the open_git it wraps is held, one run of the composition of the stores;
a watch composes its stores at each frame, so its answers last one frame.
It keeps the work tree of a directory, none included, and the answers of current_branch,
find_worktree, find_worktrees and ignores, once per arguments; find_branches is answered from
one listing of every branch, filtered by the pattern, when git would match it as fnmatch does.
Adding a worktree through a work tree it gave forgets all of them; no git command changes.
"""

import re
from collections.abc import Callable
from dataclasses import replace
from fnmatch import fnmatchcase
from functools import partial
from pathlib import Path
from typing import Any

from flowgraph.development.work_tree import OpenGit, WorkTree

Forget = Callable[[], None]

# The pattern that lists every branch, and the patterns the filter answers as git does: no
# character class, no `?`, no escape.
ALL = "*"
SIMPLE = re.compile(r"[^\[\]?\\]*")


def _once[**P, T](
    answers: dict[tuple[object, ...], Any], key: str, top: Path, ask: Callable[P, T]
) -> Callable[P, T]:
    """The ask, answered once per its arguments, kept in answers under the key and the top."""

    def asked(*args: P.args, **kwargs: P.kwargs) -> T:
        found = (top, key, args)
        if found not in answers:
            answers[found] = ask(*args, **kwargs)
        return answers[found]

    return asked


def _listed(
    find_branches: Callable[[str], list[str]], answers: dict[tuple[object, ...], Any], top: Path
) -> Callable[[str], list[str]]:
    """The find_branches that lists every branch once and filters it for a pattern of literals
    and stars; any other pattern (a class, a `?`, an escape, a double star) goes to the port."""
    every = _once(answers, "find_branches", top, find_branches)

    def find(pattern: str) -> list[str]:
        if SIMPLE.fullmatch(pattern) is None or "**" in pattern:
            return every(pattern)
        return [name for name in every(ALL) if fnmatchcase(name, pattern)]

    return find


def _added(
    add_worktree: Callable[[str, Path, str], None], forget: Forget
) -> Callable[[str, Path, str], None]:
    """The step that adds a worktree, forgetting every answer kept once it has."""

    def add(branch: str, path: Path, commit: str) -> None:
        try:
            add_worktree(branch, path, commit)
        finally:
            forget()

    return add


def _remembering(
    work_tree: WorkTree, answers: dict[tuple[object, ...], Any], forget: Forget
) -> WorkTree:
    """The work tree whose reads are kept in answers and whose add of a worktree forgets them."""
    once = partial(_once, answers, top=work_tree.path)
    return replace(
        work_tree,
        add_worktree=_added(work_tree.add_worktree, forget),
        current_branch=once("current_branch", ask=work_tree.current_branch),
        find_branches=_listed(work_tree.find_branches, answers, work_tree.path),
        find_worktree=once("find_worktree", ask=work_tree.find_worktree),
        find_worktrees=once("find_worktrees", ask=work_tree.find_worktrees),
        ignores=once("ignores", ask=work_tree.ignores),
    )


def remembered(open_git: OpenGit) -> OpenGit:
    """The open_git that asks the one it wraps once per directory and keeps what it answers.

    A directory with no work tree is kept as none. A list answered is the same list each time,
    so a caller never changes one.
    """
    opened: dict[Path, WorkTree | None] = {}
    answers: dict[tuple[object, ...], Any] = {}

    def forget() -> None:
        opened.clear()
        answers.clear()

    def open_remembered(directory: Path) -> WorkTree | None:
        if directory not in opened:
            work_tree = open_git(directory)
            kept = None if work_tree is None else _remembering(work_tree, answers, forget)
            opened[directory] = kept
        return opened[directory]

    return open_remembered
