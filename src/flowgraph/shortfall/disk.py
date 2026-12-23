"""The one effect of the paths read: the work tree of the record and the files it holds on disk."""

from collections.abc import Callable, Sequence
from pathlib import Path

from flowgraph.development.commit import OpenGit
from flowgraph.shortfall.docs import Doc
from flowgraph.shortfall.modules import Modules, read_modules
from flowgraph.shortfall.paths import Exists

# The docs of the work tree of the record, read when a kind asks for them.
type Listing = Callable[[], list[Doc]]


def tree_root(record: Path, open_git: OpenGit) -> Path:
    """The top of the git work tree that keeps the record; the parent of the record outside one."""
    work_tree = open_git(record)
    return record.resolve().parent if work_tree is None else work_tree.path


def on_disk(root: Path) -> Exists:
    """The check of a path from the root: True when a file or a folder of that name is there."""
    return lambda path: (root / path).exists()


def first_heading(path: Path) -> str:
    """The text of the first line that starts with "# " in the file, or empty when it has none."""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def read_docs(root: Path) -> list[Doc]:
    """The docs of the root: README.md and every *.md under docs/, by path from the root."""
    files = [root / "README.md", *sorted((root / "docs").rglob("*.md"))]
    return [
        Doc(path.relative_to(root).as_posix(), first_heading(path))
        for path in files
        if path.is_file()
    ]


def modules_on(root: Path, exclude: Sequence[str] = ()) -> Modules:
    """The modules under src/ of the root, read from the disk, those under an excluded path not."""
    return read_modules(root, exclude)


def docs_on(root: Path) -> Listing:
    """The listing of the docs of the root, read from the disk each time it is asked."""
    return lambda: read_docs(root)
