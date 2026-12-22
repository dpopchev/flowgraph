"""The defaults of the git steps of a WorkTree built without them: each answers nothing.

Each stands in for a step open_git of flowgraph.development.commit binds to git, so a WorkTree
of a test is built with the steps it needs alone.
"""

from collections.abc import Iterable, Sequence
from contextlib import AbstractContextManager
from datetime import datetime
from pathlib import Path

from flowgraph.development.git import GitError
from flowgraph.development.ignore_git import IgnoreRule


def ignores_nothing(path: Path) -> bool:
    """The `ignores` of a work tree built without it: git ignores no path there."""
    return False


def ignores_no_folder(folder: Path) -> None:
    """The `ignore_folder` of a work tree built without it: it writes no line, as when the
    repository ignores the folder already."""
    return None


def names_no_rule(path: Path) -> IgnoreRule | None:
    """The `ignore_rule` of a work tree built without it: no rule is read for a path."""
    return None


def keeps_sha(commit: str) -> str:
    """The `short_sha` of a work tree built without it: the sha as it is, none abbreviated."""
    return commit


def knows_no_commit(commit: str) -> None:
    """The `changed_files` of a work tree built without it: it knows no commit."""
    return None


def knows_no_commits(commits: Iterable[str]) -> dict[str, list[str] | None]:
    """The `changed_files_of` of a work tree built without it: it knows no commit."""
    return {commit: None for commit in commits if commit}


def reads_no_sources(commits: Iterable[str]) -> dict[str, tuple[str | None, str | None]]:
    """The `sources_of` of a work tree built without it: no source is read."""
    return {}


def reads_no_tree(ref: str, record: str) -> dict[str, str] | None:
    """The `tree_at` of a work tree built without it: no ref is known, so nothing is read."""
    return None


def knows_no_changes(since: datetime) -> list[tuple[datetime, list[str]]]:
    """The `changes_since` of a work tree built without it: no commit is read."""
    return []


def touches_no_path(path: str) -> bool:
    """The `touched_path` of a work tree built without it: no commit touched a path."""
    return False


def renames_nothing() -> dict[str, str]:
    """The `renamed` of a work tree built without it: no path was renamed."""
    return {}


def lists_no_change() -> list[str]:
    """The `uncommitted_files` or `branch_files` of a work tree built without it: it lists no
    file."""
    return []


def lists_no_region_files(regions: Sequence[str]) -> list[str]:
    """The `source_files` of a work tree built without it: it lists no file."""
    return []


def lists_no_subject(commit: str) -> list[tuple[str, str]]:
    """The `first_parent_subjects` of a work tree built without it: it lists no commit."""
    return []


def checks_out_nothing(commit: str) -> AbstractContextManager[Path]:
    """The `checked_out_at` of a work tree built without it: it checks no commit out."""
    raise GitError("no work tree to check a commit out in")


def checks_out_no_tests(
    parent: str, commit: str, paths: Sequence[str]
) -> AbstractContextManager[Path]:
    """The `checked_out_with_tests` of a work tree built without it: it checks no commit out."""
    raise GitError("no work tree to check a commit out in")


def holds_nowhere(ref: str, commit: str) -> bool | None:
    """The `holds_in` of a work tree built without it: no ref holds a commit git knows."""
    return None


def tracks_nothing(branch: str) -> str | None:
    """The `tracking_ref` of a work tree built without it: no branch tracks a ref."""
    return None


def lists_no_tracked_change() -> list[str]:
    """The `tracked_changes` of a work tree built without it: no tracked file differs."""
    return []


def holds_no_branch(branch: str) -> bool:
    """The `holds_branch` of a work tree built without it: HEAD holds no branch."""
    return False


def merges_nothing(branch: str, message: str) -> list[str]:
    """The `merge_branch` of a work tree built without it: nothing merges, no file conflicts."""
    return []


def knows_identity() -> bool:
    """The `identity_known` of a work tree built without it: git has an identity there."""
    return True
