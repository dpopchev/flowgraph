"""The model of a term read from the disk: the types of the modules named after it (S-0294).

The one effect of the model. A term matches a module by the name rule of fgraph shortfall.
"""

from dataclasses import dataclass
from pathlib import Path

from flowgraph.about.model import ModelType, types_of
from flowgraph.shortfall.modules import normal


@dataclass(frozen=True)
class ModelFile:
    """A module read: its posix path from the root and the types it defines."""

    path: str
    types: tuple[ModelType, ...]


def _kept(path: Path) -> bool:
    """A path whose name is read: names starting with _ or . are skipped, as shortfall skips."""
    return not path.name.startswith(("_", "."))


def _matched(name: str, source: Path) -> set[Path]:
    """The Python files under source named after the term: by stem, or under a folder so named."""
    wanted = normal(name)
    found: set[Path] = set()
    for path in source.rglob("*"):
        if not _kept(path) or normal(path.stem if path.is_file() else path.name) != wanted:
            continue
        found |= {path} if path.is_file() else set(path.rglob("*.py"))
    return {path for path in found if path.suffix == ".py" and _kept(path)}


def read_model(name: str, root: Path) -> tuple[list[ModelFile], list[str]]:
    """The modules named after the term under root/src, sorted by path, and the paths left out.

    A file that is not valid Python is left out of the first list and its path joins the second.
    """
    source = root / "src"
    if not source.is_dir():
        return [], []
    read: list[ModelFile] = []
    unread: list[str] = []
    for path in sorted(_matched(name, source)):
        posix = path.relative_to(root).as_posix()
        try:
            read.append(ModelFile(posix, tuple(types_of(path.read_text(encoding="utf-8")))))
        except SyntaxError, ValueError:  # a null byte or bytes that are no UTF-8 are no Python
            unread.append(posix)
    return read, unread
