"""The one effect of the paths read: the work tree of the record and the files it holds on disk."""

from pathlib import Path

from flowgraph.development.commit import OpenGit
from flowgraph.shortfall.paths import Exists


def tree_root(record: Path, open_git: OpenGit) -> Path:
    """The top of the git work tree that keeps the record; the parent of the record outside one."""
    work_tree = open_git(record)
    return record.resolve().parent if work_tree is None else work_tree.path


def on_disk(root: Path) -> Exists:
    """The check of a path from the root: True when a file or a folder of that name is there."""
    return lambda path: (root / path).exists()
