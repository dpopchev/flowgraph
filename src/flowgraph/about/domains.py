"""The homes of a term in the domains of the source region: a pure read of the files (S-0387).

A domain is a package of the region at any depth; a home is a file or a folder named after the
term, read by the name rule of fgraph shortfall. The files are given as their texts.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

from flowgraph.about.model import types_of
from flowgraph.about.modelled import ModelFile
from flowgraph.shortfall.modules import normal
from flowgraph.shortfall.parts import matches

SOURCE = "src"


@dataclass(frozen=True)
class Home:
    """A file or a folder named after the term, with the modules of it that define its class.

    A folder path ends with a slash; files holds, in path order, each module of the home with a
    class named after the term, and none when the home defines no such class. Then defined holds,
    in path order, the public classes its modules define, and unread the modules that are not valid
    Python (S-0392).
    """

    path: str
    files: tuple[ModelFile, ...]
    defined: tuple[str, ...] = ()
    unread: tuple[str, ...] = ()


@dataclass(frozen=True)
class Domain:
    """A package of the region that holds homes of a term: its path from the top, its homes."""

    path: str
    homes: tuple[Home, ...]


def _kept(parts: tuple[str, ...]) -> bool:
    """A path whose every name is read: names starting with _ or . are skipped."""
    return not any(part.startswith(("_", ".")) for part in parts)


def kept_paths(texts: Mapping[str, str]) -> list[tuple[str, ...]]:
    """The parts of the paths of the .py files under src/ that are read, sorted."""
    return sorted(
        parts
        for parts in (PurePosixPath(path).parts for path in texts)
        if parts[0] == SOURCE and parts[-1].endswith(".py") and _kept(parts)
    )


def top_package(paths: list[tuple[str, ...]]) -> tuple[str, ...] | None:
    """The one folder of src/ that holds the files read, None when src/ holds none or several."""
    folders = {parts[:2] for parts in paths if len(parts) > 2}
    return next(iter(folders)) if len(folders) == 1 else None


def _home(term: str, path: str, files: list[str], texts: Mapping[str, str]) -> Home:
    """The home at the path: the classes named after the term, else those defined."""
    shaped: list[ModelFile] = []
    defined: list[str] = []
    unread: list[str] = []
    for each in files:
        try:
            types = types_of(texts[each])
        except SyntaxError, ValueError:
            unread.append(each)
            continue
        named = tuple(kind for kind in types if matches(kind.name, term))
        if named:
            shaped.append(ModelFile(each, named))
        defined += [kind.name for kind in types if not kind.name.startswith("_")]
    return Home(path, tuple(shaped), () if shaped else tuple(defined), tuple(unread))


def _folders(wanted: str, paths: list[tuple[str, ...]]) -> set[tuple[str, ...]]:
    """The outermost folders below src/ named after the term, by the parts of their paths."""
    found = {
        parts[:size]
        for parts in paths
        for size in range(2, len(parts))
        if normal(parts[size - 1]) == wanted
    }
    return {each for each in found if not any(each[:size] in found for size in range(2, len(each)))}


def homes_of(term: str, texts: Mapping[str, str]) -> list[Domain]:
    """The domains that hold a home of the term, by path, each with its homes, from the texts.

    The texts are by path from the top of the work tree, every file git tracks. Only .py files
    under src/ are read; a name starting with _ or . is skipped, a file in a folder named after
    the term is read as that folder's, and a file that is not valid Python holds no class. A
    loose module of the top package, or of src/ when it holds no one top package, is its own domain.
    """
    wanted = normal(term)
    paths = kept_paths(texts)
    top = top_package(paths)
    folders = _folders(wanted, paths)
    held: dict[str, list[Home]] = {}
    for folder in sorted(folders):
        files = ["/".join(parts) for parts in paths if parts[: len(folder)] == folder]
        path = "/".join(folder)
        held.setdefault(path, []).append(_home(term, path + "/", files, texts))
    for parts in paths:
        if normal(PurePosixPath(*parts).stem) != wanted:
            continue
        if any(parts[: len(folder)] == folder for folder in folders):
            continue
        path = "/".join(parts)
        loose = parts[:-1] == top or len(parts) == 2
        domain = path if loose else "/".join(parts[:-1])
        held.setdefault(domain, []).append(_home(term, path, [path], texts))
    return [
        Domain(path, tuple(sorted(held[path], key=lambda each: each.path))) for path in sorted(held)
    ]
