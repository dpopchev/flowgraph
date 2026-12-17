"""The words of a text that may name a file, read as a Task's brief reads them (B-0053, B-0132).

Plain text rules, kept in the work item layer so that the overlap of started work items and the
status that lists them read the same words as the scope of a commit does.
"""

import re

from flowgraph.record.config_file import dotted_keys

# The words that end what a text names: a text is read up to the first of them, alone (B-0053).
OUT_OF_BOUNDS = "Out of bounds:"
# The words that end what a text names the same way: the files after them are read, never changed.
READ_ONLY = "Read only:"
_OPENING = "([{<\"'`"
_CLOSING = ")]}>\"'`,;:.!?"
_LINE_OR_TEST = re.compile(r":(?=[0-9:])")
_GLOB = re.compile(r"[*?[]")
# One name with an extension of two characters or more, as a.py: its stem starts with a letter or
# underscore and holds no dot, so 0.x and 1.2.beta name no file.
_EXTENSION = re.compile(r"[A-Za-z_][^.]*\.[A-Za-z][A-Za-z0-9]+")
# The dotted keys of the configuration, as delivery.push: a word that is one names no file (B-0226).
_CONFIG_KEYS = dotted_keys()


def path_words(text: str) -> frozenset[str]:
    """The words of the text that may name a path, cleaned of the punctuation around them.

    The brackets and quotes at the start of a word and the punctuation at its end are stripped,
    one leading ./ is dropped, and a line number or a test name after a colon is cut, so
    src/a.py:12 and src/a.py::test_x are read as src/a.py. A word holding *, ? or [ is a glob
    naming a kind of file, never one file, so it is left out (B-0171). The text is read up to the
    words Read only: alone, so a file a Task cites as read names no file (B-0195).
    """
    words = (
        word.lstrip(_OPENING).rstrip(_CLOSING) for word in text.partition(READ_ONLY)[0].split()
    )
    cleaned = (_LINE_OR_TEST.split(word.removeprefix("./"), maxsplit=1)[0] for word in words)
    return frozenset(word for word in cleaned if word and not _GLOB.search(word))


def names_path(word: str) -> bool:
    """Whether a word names a path: a word with a slash and no URL, or one name with an extension.

    A word holding :// is a URL and names no path; a dotted version such as 0.x names none either,
    nor a dotted key of the configuration such as delivery.push (B-0226).
    """
    if "://" in word or word in _CONFIG_KEYS:
        return False
    return "/" in word or _EXTENSION.fullmatch(word) is not None
