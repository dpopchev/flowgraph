"""The terms no module is named after and the packages named after no term.

A view that writes nothing. The modules are read from the disk under src/, every path there
(read_modules) or the files git listed (listed_modules), the two effects; modules_of builds them
from texts and the two readers are pure over what was read and the terms given.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from flowgraph.shortfall.exclude import is_excluded, kept
from flowgraph.shortfall.model import Finding
from flowgraph.shortfall.parts import class_names, matches, wholes_of


@dataclass(frozen=True)
class Modules:
    """What the disk under src/ names: its packages, every file stem and folder name, and types.

    types maps the name of a module or folder to the top-level classes of its files, a folder read
    whole; a module or folder with no class has no entry.
    """

    packages: frozenset[str]
    names: frozenset[str]
    types: Mapping[str, frozenset[str]] = field(default_factory=dict)


def normal(name: str) -> str:
    """The name compared: lowercase, a hyphen read as an underscore, one trailing s dropped."""
    lowered = name.lower().replace("-", "_")
    return lowered.removesuffix("s")


def _kept(path: Path) -> bool:
    """A path whose name is read: names starting with _ or . are skipped."""
    return not path.name.startswith(("_", "."))


def _classes(text: str) -> list[str]:
    """The top-level classes of a Python text; none when it is not Python."""
    try:
        return class_names(text)
    except SyntaxError, ValueError:
        return []


def _types(texts: Mapping[tuple[str, ...], str]) -> dict[str, frozenset[str]]:
    """The classes of each kept .py file, under its stem and under each kept folder above it.

    The texts are by the parts of the path under src/.
    """
    held: dict[str, set[str]] = {}
    for below, text in sorted(texts.items()):
        if not all(_kept(Path(part)) for part in below):
            continue
        for name in (Path(below[-1]).stem, *below[:-1]):
            held.setdefault(name, set()).update(_classes(text))
    return {name: frozenset(each) for name, each in held.items() if each}


def _modules(
    entries: Mapping[tuple[str, ...], bool], texts: Mapping[tuple[str, ...], str]
) -> Modules:
    """The Modules of the entries under src/, by the parts of their paths, each true for a folder.

    A package is each folder directly under a folder of src/; a name is every file stem and folder
    name at any depth. Names starting with _ or . are skipped. The types of a module or folder are
    the top-level classes of its files, a file that is not valid Python skipped.
    """
    packages = frozenset(
        below[1]
        for below, folder in entries.items()
        if folder and len(below) == 2 and _kept(Path(below[0])) and _kept(Path(below[1]))
    )
    names = frozenset(
        below[-1] if folder else Path(below[-1]).stem
        for below, folder in entries.items()
        if _kept(Path(below[-1]))
    )
    return Modules(packages, names, _types(texts))


def modules_of(texts: Mapping[str, str], exclude: Sequence[str] = ()) -> Modules:
    """The Modules of the files given as their texts by path from the top of a work tree.

    A file under an excluded path is not read (S-0402).

    The same answer as read_modules for the same files, but for the folders with no file, which a
    text cannot name: git holds none. Every file under src/ names its stem and its folders,
    whatever its language, and only the text of a .py file is read for its types (S-0331#3); a
    path outside src/ is not read.
    """
    held = {
        PurePosixPath(path).parts[1:]: text
        for path, text in texts.items()
        if path.startswith("src/") and path.rstrip("/") != "src" and not is_excluded(path, exclude)
    }
    entries = {
        below[:size]: size < len(below) for below in held for size in range(1, len(below) + 1)
    }
    python = {below: text for below, text in held.items() if below[-1].endswith(".py")}
    return _modules(entries, python)


def listed_modules(root: Path, paths: Iterable[str], exclude: Sequence[str] = ()) -> Modules:
    """Adapter: the Modules of the files listed by path from the root, as modules_of reads them.

    A file under an excluded path is neither read nor named.

    The text of each Python file is read from the disk; a link or any other file is a name alone,
    as git holds a link as the path it points to.
    """
    return modules_of({path: _source(root / path) for path in kept(paths, exclude)}, exclude)


def _source(path: Path) -> str:
    """The text of a Python file that is no link; empty for any other path."""
    if path.suffix != ".py" or path.is_symlink():
        return ""
    return _text(path)


def read_modules(root: Path, exclude: Sequence[str] = ()) -> Modules:
    """The packages, names and types of the folders under root/src; no src/, nothing known.

    An entry under an excluded path, a folder or a file, is neither read nor named (S-0402).
    """
    source = root / "src"
    if not source.is_dir():
        return Modules(frozenset(), frozenset())
    entries = {
        path.relative_to(source).parts: path.is_dir()
        for path in source.rglob("*")
        if not is_excluded(path.relative_to(root).as_posix(), exclude)
    }
    texts = {
        path.relative_to(source).parts: _text(path)
        for path in source.rglob("*.py")
        if path.is_file() and not is_excluded(path.relative_to(root).as_posix(), exclude)
    }
    return _modules(entries, texts)


def _text(path: Path) -> str:
    """The text of a file; empty when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except ValueError, OSError:
        return ""


def _covered(term: str, modules: Modules, part_of: Mapping[str, Sequence[str]]) -> bool:
    """Whether the module of a part-of ancestor of the term defines a type named after it."""
    held: dict[str, set[str]] = {}
    for name, types in modules.types.items():
        held.setdefault(normal(name), set()).update(types)
    return any(
        matches(type_name, term)
        for whole in wholes_of(term, part_of)
        for type_name in held.get(normal(whole), ())
    )


def terms_no_module(
    terms: Iterable[tuple[str, str]],
    modules: Modules,
    part_of: Mapping[str, Sequence[str]] | None = None,
) -> list[Finding]:
    """The terms, as (name, meaning), that no module covers, sorted by name.

    A term and a name match when their normal forms are equal; a part-of term is also covered when
    the module of one of its wholes defines a type named after it. The title is the meaning.
    """
    named = {normal(name) for name in modules.names}
    wholes = part_of or {}
    return [
        Finding(name, None, meaning)
        for name, meaning in sorted(terms)
        if normal(name) not in named and not _covered(name, modules, wholes)
    ]


def packages_no_term(terms: Iterable[str], modules: Modules) -> list[Finding]:
    """The packages that no term matches by its normal form, sorted by name; the title is empty."""
    named = {normal(name) for name in terms}
    return [
        Finding(package, None, "")
        for package in sorted(modules.packages)
        if normal(package) not in named
    ]
