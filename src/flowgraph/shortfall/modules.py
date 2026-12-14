"""The terms no module is named after and the packages named after no term.

A view that writes nothing. The modules are read from the disk under src/ (read_modules, the one
effect); the two readers are pure over what it read and the terms given.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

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


def _classes(path: Path) -> list[str]:
    """The top-level classes of a Python file; none when it cannot be read or is not Python."""
    try:
        return class_names(path.read_text(encoding="utf-8"))
    except SyntaxError, ValueError, OSError:
        return []


def _types(source: Path) -> dict[str, frozenset[str]]:
    """The classes of each kept .py file, under its stem and under each kept folder above it."""
    held: dict[str, set[str]] = {}
    for path in sorted(source.rglob("*.py")):
        below = path.relative_to(source).parts
        if not all(_kept(Path(part)) for part in below):
            continue
        for name in (path.stem, *below[:-1]):
            held.setdefault(name, set()).update(_classes(path))
    return {name: frozenset(each) for name, each in held.items() if each}


def read_modules(root: Path) -> Modules:
    """The packages, names and types of the folders under root/src; no src/, nothing known.

    A package is each folder directly under a folder of src/; a name is every file stem and folder
    name at any depth. Names starting with _ or . are skipped. The types of a module or folder are
    the top-level classes of its files, a file that is not valid Python skipped.
    """
    source = root / "src"
    if not source.is_dir():
        return Modules(frozenset(), frozenset())
    packages = frozenset(
        package.name
        for top in source.iterdir()
        if top.is_dir() and _kept(top)
        for package in top.iterdir()
        if package.is_dir() and _kept(package)
    )
    names = frozenset(
        (path.name if path.is_dir() else path.stem) for path in source.rglob("*") if _kept(path)
    )
    return Modules(packages, names, _types(source))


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
