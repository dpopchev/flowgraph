"""The terms no module is named after and the packages named after no term.

A view that writes nothing. The modules are read from the disk under src/ (read_modules, the one
effect); the two readers are pure over what it read and the terms given.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from flowgraph.shortfall.model import Finding


@dataclass(frozen=True)
class Modules:
    """What the disk under src/ names: its packages, and every file stem and folder name."""

    packages: frozenset[str]
    names: frozenset[str]


def normal(name: str) -> str:
    """The name compared: lowercase, a hyphen read as an underscore, one trailing s dropped."""
    lowered = name.lower().replace("-", "_")
    return lowered.removesuffix("s")


def _kept(path: Path) -> bool:
    """A path whose name is read: names starting with _ or . are skipped."""
    return not path.name.startswith(("_", "."))


def read_modules(root: Path) -> Modules:
    """The packages and names of the folders under root/src; no src/, nothing known.

    A package is each folder directly under a folder of src/; a name is every file stem and folder
    name at any depth. Names starting with _ or . are skipped.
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
    return Modules(packages, names)


def terms_no_module(terms: Iterable[tuple[str, str]], modules: Modules) -> list[Finding]:
    """The terms, as (name, meaning), that no file stem or folder name matches, sorted by name.

    A term and a name match when their normal forms are equal; the title is the meaning.
    """
    named = {normal(name) for name in modules.names}
    return [
        Finding(name, None, meaning) for name, meaning in sorted(terms) if normal(name) not in named
    ]


def packages_no_term(terms: Iterable[str], modules: Modules) -> list[Finding]:
    """The packages that no term matches by its normal form, sorted by name; the title is empty."""
    named = {normal(name) for name in terms}
    return [
        Finding(package, None, "")
        for package in sorted(modules.packages)
        if normal(package) not in named
    ]
