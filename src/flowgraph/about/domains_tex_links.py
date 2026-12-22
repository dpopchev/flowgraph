r"""The references and the inputs between folders of text files, for fgraph about TERM --domains:
pure (S-0391).

A reference is \ref, \eqref, \autoref, \cref or \Cref, a comma list split; it relates the folder
that holds it to the domain folder that holds the \label of that name. An input is \input or
\include; its target is resolved to a text file of the regions by its path, then relative to the
file that holds it, then by a file stem that is unique, and a target that is a macro or resolves to
no file is skipped. Only a folder that is a domain of a term of the vocabulary is related, and one
into its own folder is no relation. A comment is stripped first. The files are given as their texts.
"""

import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from posixpath import dirname, normpath

from flowgraph.about.domains import Domain, folders_of, name_of, read_paths
from flowgraph.about.domains_tex import TEXT, labels_of, uncommented

_REFERENCE = re.compile(r"\\(?:ref|eqref|autoref|cref|Cref)\s*\{([^{}]*)\}")
_INPUT = re.compile(r"\\(?:input|include)\s*\{([^{}]*)\}")


@dataclass(frozen=True)
class TextLink:
    """A term related to the term of a domain: the labels it refers of its folders and the files
    of them it inputs, each once, in the order they are found."""

    term: str
    labels: tuple[str, ...]
    inputs: tuple[str, ...]


@dataclass(frozen=True)
class TextRelating:
    """A folder that refers to a label of the domain or inputs a file of it: those labels and
    files of the domain, each once."""

    domain: str
    labels: tuple[str, ...]
    inputs: tuple[str, ...]


@dataclass(frozen=True)
class TextRelation:
    """What relates a folder of text files: the terms it relates, the folders that relate to it."""

    links: tuple[TextLink, ...]
    related_by: tuple[TextRelating, ...]


type TextRelations = Mapping[str, TextRelation]


@dataclass
class _Edge:
    """The labels and the files one folder takes of another, in the order they are found."""

    labels: dict[str, None] = field(default_factory=dict)
    inputs: dict[str, None] = field(default_factory=dict)


def _folder_of(path: str, folders: Mapping[str, str]) -> str | None:
    """The outermost domain folder that holds the file, None when no one does."""
    return next((one for one in sorted(folders, key=len) if path.startswith(one + "/")), None)


def _target(name: str, here: str, files: Sequence[str]) -> str | None:
    """The text file an input names: by its path, then relative to the file that holds it, then by
    a file stem that is unique; None for a macro or a name that resolves to no file."""
    wanted = name.strip()
    if not wanted or "\\" in wanted:
        return None
    wanted = wanted if wanted.endswith(TEXT) else wanted + TEXT
    for found in (normpath(wanted), normpath(f"{dirname(here)}/{wanted}")):
        if found in files:
            return found
    stems = [each for each in files if "/" not in wanted and each.rsplit("/", 1)[-1] == wanted]
    return stems[0] if len(stems) == 1 else None


def _edges(folders: Mapping[str, str], texts: Mapping[str, str]) -> dict[tuple[str, str], _Edge]:
    """The labels referred and the files input from one domain folder into another, by the pair."""
    files = sorted(path for path in texts if path.endswith(TEXT))
    kept = {path: uncommented(texts[path]) for path in files}
    owner: dict[str, str] = {}
    for path in files:
        folder = _folder_of(path, folders)
        if folder:
            for label in labels_of(kept[path]):
                owner.setdefault(label, folder)
    edges: dict[tuple[str, str], _Edge] = defaultdict(_Edge)
    for path in files:
        here = _folder_of(path, folders)
        if here is None:
            continue
        for group in _REFERENCE.findall(kept[path]):
            for label in (one.strip() for one in group.split(",")):
                there = owner.get(label)
                if there and there != here:
                    edges[(here, there)].labels[label] = None
        for name in _INPUT.findall(kept[path]):
            target = _target(name, path, files)
            there = target and _folder_of(target, folders)
            if target and there and there != here:
                edges[(here, there)].inputs[target] = None
    return edges


def text_relations_of(
    domains: Sequence[Domain], vocabulary: Sequence[str], texts: Mapping[str, str]
) -> TextRelations:
    """The terms each text folder of the domains relates and the folders that relate to it.

    The folders are the outermost ones named after a term of the vocabulary; a domain with no text
    home has no entry, and one with no reference and no input has an entry with nothing in it.
    """
    read = read_paths(texts)
    folders = {
        "/".join(found): term for term in vocabulary for found in folders_of(name_of(term), read)
    }
    edges = _edges(folders, texts)
    mine = {each.path for each in domains if any(home.text for home in each.homes)}
    out: dict[str, TextRelation] = {}
    for folder in sorted(mine):
        by_term: dict[str, _Edge] = defaultdict(_Edge)
        for (here, there), edge in edges.items():
            if here == folder:
                by_term[folders[there]].labels.update(edge.labels)
                by_term[folders[there]].inputs.update(edge.inputs)
        links = sorted(
            by_term.items(), key=lambda pair: (-len(pair[1].labels) - len(pair[1].inputs), pair[0])
        )
        out[folder] = TextRelation(
            tuple(TextLink(term, tuple(e.labels), tuple(e.inputs)) for term, e in links),
            tuple(
                TextRelating(here, tuple(edge.labels), tuple(edge.inputs))
                for (here, there), edge in sorted(edges.items())
                if there == folder
            ),
        )
    return out
