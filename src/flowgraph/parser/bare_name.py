"""The bare file names of a brief: a name after a path with a slash, read as a path in its folder.

A brief may name a group as "Changes tests/item/a.py, b.py": the names after the first path of the
group are in its folder. Such a bare name is given the path it means, from the repository root, so
a warning can write that path out. The texts are read up to Out of bounds, as the brief is.
"""

import re
from pathlib import Path

from flowgraph.work_item.paths import OUT_OF_BOUNDS, names_path, path_words

EXTENSIONS = frozenset(
    {
        "py",
        "md",
        "toml",
        "json",
        "txt",
        "sh",
        "yml",
        "yaml",
        "ini",
        "cfg",
        "lock",
        "csv",
        "html",
        "ts",
        "js",
        "rs",
    }
)
_SEPARATOR = re.compile(r"\s*,\s*|\s+(?:and|or)\s+")
LINE = (
    "fgraph: warning: {task}: {name} names no file: write its path from the repository root, "
    "as {path}\n"
)


def segments(text: str) -> list[str]:
    """The parts of a text read up to Out of bounds, cut at each comma, and, or or."""
    return _SEPARATOR.split(text.partition(OUT_OF_BOUNDS)[0])


def folder_of(segment: str) -> str | None:
    """The folder of the first path with a slash that a segment names, else None."""
    paths = sorted(word for word in path_words(segment) if "/" in word and names_path(word))
    return paths[0].rpartition("/")[0] if paths else None


def bare_word(segment: str) -> str | None:
    """The segment's one word when it is a bare file name with a known extension, else None."""
    words = path_words(segment)
    if len(words) != 1:
        return None
    (word,) = words
    stem, dot, extension = word.rpartition(".")
    if "/" in word or "://" in word or not stem or not dot or extension not in EXTENSIONS:
        return None
    return word


def bare_names(texts: tuple[str, ...], root: Path) -> list[tuple[str, str]]:
    """The bare names of the texts, each with the path it means, in the order named, once each.

    A bare name follows a path with a slash after a comma, and or or, and means its name in the
    folder of that path. It is not bare when the path it means is written in the texts, or when
    the name is a file at the root of the repository.
    """
    written = frozenset(
        word for text in texts for word in path_words(text.partition(OUT_OF_BOUNDS)[0])
    )
    found: dict[str, str] = {}
    for text in texts:
        folder: str | None = None
        for segment in segments(text):
            name = bare_word(segment)
            if name is None:
                folder = folder_of(segment) or folder
                continue
            path = f"{folder}/{name}" if folder else name
            if folder and path not in written and not (root / name).is_file():
                found.setdefault(name, path)
    return list(found.items())


def bare_warning(task: str, pair: tuple[str, str]) -> str:
    """The line of a bare name of a Task: the name, and the path it means, one line."""
    name, path = pair
    return LINE.format(task=task, name=name, path=path)
