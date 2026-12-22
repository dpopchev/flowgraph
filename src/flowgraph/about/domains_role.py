"""The listing of the homes of a term, with the name read as a role of a package left out (S-0392).

A name that more than half the packages of the region hold as a file is a role of a package, as
model: the domains of it that hold no class named after the term are not listed, only counted.
Pure: the files are given as their texts.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

from flowgraph.about.domains import Domain, homes_of, kept_paths, top_package
from flowgraph.shortfall.modules import normal


@dataclass(frozen=True)
class Role:
    """A name read as a role of a package: the packages that hold it as a file, the packages of
    the region, and the domains left out of the listing for holding no class named after it."""

    held: int
    packages: int
    left: int


@dataclass(frozen=True)
class Listing:
    """The domains to list, the role the name is read as (None for none), and the files of the
    homes that are not valid Python."""

    domains: tuple[Domain, ...]
    role: Role | None
    unread: tuple[str, ...]


def listing_of(term: str, texts: Mapping[str, str]) -> Listing:
    """The homes of the term, less the domains of a role.

    A package of the region is a folder with Python files directly in it, the top package and the
    source folder itself not counted, since a loose module can hold no file. The name is a role
    when more than half the packages hold it as a file; the domains with no class named after the
    term are then left out and counted, the others listed.
    """
    found = homes_of(term, texts)
    unread = tuple(path for each in found for home in each.homes for path in home.unread)
    paths = kept_paths(texts)
    top = top_package(paths)
    packages = {parts[:-1] for parts in paths if len(parts) > 2 and parts[:-1] != top}
    wanted = normal(term)
    held = {
        parts[:-1]
        for parts in paths
        if parts[:-1] in packages and normal(PurePosixPath(*parts).stem) == wanted
    }
    if not packages or 2 * len(held) <= len(packages):
        return Listing(tuple(found), None, unread)
    shown = tuple(each for each in found if any(home.files for home in each.homes))
    if len(shown) == len(found):
        return Listing(shown, None, unread)
    return Listing(shown, Role(len(held), len(packages), len(found) - len(shown)), unread)
