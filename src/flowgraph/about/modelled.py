"""The model of a term read from the disk: the types of the modules named after it (S-0294).

The one effect of the model. A term matches a module by the name rule of fgraph shortfall.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from flowgraph.about.model import ModelType, types_of
from flowgraph.shortfall.modules import normal
from flowgraph.shortfall.parts import matches, wholes_of


@dataclass(frozen=True)
class ModelFile:
    """A module read: its posix path, the types it defines, and the whole whose module it is.

    via is the term whose module held the types, empty for the module of the term itself.
    """

    path: str
    types: tuple[ModelType, ...]
    via: str | None = None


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


def read_part_model(
    name: str, root: Path, part_of: Mapping[str, Sequence[str]]
) -> tuple[list[ModelFile], list[str]]:
    """The types named after the term in the modules of its part-of ancestors, nearest first.

    Each hit carries the whole whose module held it as via; a module with no such type is left
    out, and a module that is not valid Python joins the unread paths.
    """
    found: list[ModelFile] = []
    unread: list[str] = []
    for whole in wholes_of(name, part_of):
        files, left = read_model(whole, root)
        unread += [path for path in left if path not in unread]
        for each in files:
            types = tuple(kind for kind in each.types if matches(kind.name, name))
            if types:
                found.append(replace(each, types=types, via=whole))
    return found, unread
