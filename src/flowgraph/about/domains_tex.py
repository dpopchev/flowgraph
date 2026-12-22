r"""The read of a folder of text files for fgraph about TERM --domains: pure (S-0396).

Text is a file ending .tex. A heading is a \chapter, a \section or a \subsection, starred or with a
[short] title; a \paragraph is none. A label is a \label. A comment is stripped first.
"""

import re
from collections.abc import Iterable, Mapping

TEXT = ".tex"

_COMMENT = re.compile(r"(?<!\\)%.*")
_HEADING = re.compile(r"\\(?:chapter|section|subsection)\*?(?:\[[^\]]*\])?\s*\{")
_LABEL = re.compile(r"\\label\s*\{([^{}]*)\}")


def uncommented(text: str) -> str:
    """The text with each comment, from a % that is not escaped to the end of its line, cut."""
    return _COMMENT.sub("", text)


def _group(text: str, start: int) -> str:
    """The text of the braces opened just before start, its inner braces kept; the rest of the
    text when they never close."""
    depth = 1
    for index in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[index], 0)
        if depth == 0:
            return text[start:index]
    return text[start:]


def headings_of(text: str) -> list[str]:
    """The titles of the headings of one text file in the order they stand, spaces folded."""
    kept = uncommented(text)
    return [" ".join(_group(kept, found.end()).split()) for found in _HEADING.finditer(kept)]


def labels_of(text: str) -> list[str]:
    """The labels of one text file in the order they stand."""
    return [found.group(1).strip() for found in _LABEL.finditer(uncommented(text))]


def text_read(paths: Iterable[str], texts: Mapping[str, str]) -> tuple[tuple[str, ...], ...]:
    """The headings, then the labels, over the text files given, read in path order."""
    ordered = sorted(paths)
    return (
        tuple(one for each in ordered for one in headings_of(texts[each])),
        tuple(one for each in ordered for one in labels_of(texts[each])),
    )
