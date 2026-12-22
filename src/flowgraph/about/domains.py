"""The homes of a term in the domains of the regions: a pure read of the files (S-0387, S-0391).

A domain is a package of a region at any depth; a home is a file or a folder named after the
term, read by the name rule of fgraph shortfall. The files are given as their texts.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import PurePosixPath

from flowgraph.about.domains_tex import TEXT, text_read
from flowgraph.about.model import types_of
from flowgraph.about.modelled import ModelFile
from flowgraph.shortfall.modules import normal
from flowgraph.shortfall.parts import matches

SOURCE = "src"

# The number a folder or a file is ordered by, with the one mark that joins it to its name.
_PREFIX = re.compile(r"^[0-9]+[_.-]")


def name_of(name: str) -> str:
    """The name compared to a term: its number prefix dropped, then lowercase and singular.

    10_search, 43-search and 01.search are search; a name that is only digits is kept.
    """
    return normal(_PREFIX.sub("", name) or name)


@dataclass(frozen=True)
class Home:
    """A file or a folder named after the term, with the modules of it that define its class.

    A folder path ends with a slash; files holds, in path order, each module of the home with a
    class named after the term, and none when the home defines no such class. Then defined holds,
    in path order, the public classes its modules define, and unread the modules that are not valid
    Python (S-0392). A folder that holds text files has text set, with the headings then the labels
    of its files, and code is False for one that holds no Python file (S-0396).
    """

    path: str
    files: tuple[ModelFile, ...]
    defined: tuple[str, ...] = ()
    unread: tuple[str, ...] = ()
    headings: tuple[str, ...] = ()
    labels: tuple[str, ...] = ()
    text: bool = False
    code: bool = True


@dataclass(frozen=True)
class Domain:
    """A package of the region that holds homes of a term: its path from the top, its homes."""

    path: str
    homes: tuple[Home, ...]


def _kept(parts: tuple[str, ...]) -> bool:
    """A path whose every name is read: names starting with _ or . are skipped."""
    return not any(part.startswith(("_", ".")) for part in parts)


def kept_paths(texts: Mapping[str, str]) -> list[tuple[str, ...]]:
    """The parts of the paths of the .py files of the regions that are read, sorted.

    The texts are by path from the top of the work tree, those of the files of the regions alone.
    """
    return sorted(
        parts
        for parts in (PurePosixPath(path).parts for path in texts)
        if len(parts) > 1 and parts[-1].endswith(".py") and _kept(parts)
    )


def read_paths(texts: Mapping[str, str]) -> list[tuple[str, ...]]:
    """The parts of the paths of the .py and .tex files of the regions that are read, sorted."""
    return sorted(
        parts
        for parts in (PurePosixPath(path).parts for path in texts)
        if len(parts) > 1 and parts[-1].endswith((".py", TEXT)) and _kept(parts)
    )


def top_package(paths: list[tuple[str, ...]]) -> tuple[str, ...] | None:
    """The one folder of src/ that holds the files read, None when src/ holds none or several."""
    folders = {parts[:2] for parts in paths if len(parts) > 2}
    return next(iter(folders)) if len(folders) == 1 else None


def top_packages(paths: list[tuple[str, ...]]) -> frozenset[tuple[str, ...]]:
    """The top package of each region: the one folder that holds the files read in the region."""
    regions = {parts[0] for parts in paths}
    tops = (top_package([parts for parts in paths if parts[0] == one]) for one in regions)
    return frozenset(top for top in tops if top is not None)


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


def folders_of(wanted: str, paths: list[tuple[str, ...]]) -> set[tuple[str, ...]]:
    """The outermost folders of the regions named after the term, by the parts of their paths.

    A region folder is one itself, but src, the source folder, which holds the packages.
    """
    found = {
        parts[:size]
        for parts in paths
        for size in range(2 if parts[0] == SOURCE else 1, len(parts))
        if name_of(parts[size - 1]) == wanted
    }
    return {each for each in found if not any(each[:size] in found for size in range(1, len(each)))}


def homes_of(term: str, texts: Mapping[str, str]) -> list[Domain]:
    """The domains that hold a home of the term, by path, each with its homes, from the texts.

    The texts are by path from the top of the work tree, every file git tracks in a region. Only
    .py files are read, and the .tex files of a folder named after the term; a name starting with
    _ or . is skipped, a file in a folder named after the term is read as that folder's, and a
    file that is not valid Python holds no class. A loose module of the top package, or of a region
    when it holds no one top package, is its own domain.
    """
    wanted = name_of(term)
    paths = kept_paths(texts)
    tops = top_packages(paths)
    read = read_paths(texts)
    folders = folders_of(wanted, read)
    held: dict[str, list[Home]] = {}
    for folder in sorted(folders):
        under = ["/".join(parts) for parts in read if parts[: len(folder)] == folder]
        files = [each for each in under if each.endswith(".py")]
        path = "/".join(folder)
        home = _home(term, path + "/", files, texts)
        if len(files) < len(under):
            headings, labels = text_read([each for each in under if each.endswith(TEXT)], texts)
            home = replace(home, headings=headings, labels=labels, text=True, code=bool(files))
        held.setdefault(path, []).append(home)
    for parts in paths:
        if name_of(PurePosixPath(*parts).stem) != wanted:
            continue
        if any(parts[: len(folder)] == folder for folder in folders):
            continue
        path = "/".join(parts)
        loose = parts[:-1] in tops or len(parts) == 2
        domain = path if loose else "/".join(parts[:-1])
        held.setdefault(domain, []).append(_home(term, path, [path], texts))
    return [
        Domain(path, tuple(sorted(held[path], key=lambda each: each.path))) for path in sorted(held)
    ]
