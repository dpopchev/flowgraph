"""The words of a text that may name a file, read as a Task's brief reads them (B-0053, B-0132).

Plain text rules, kept in the work item layer so that the overlap of started work items and the
status that lists them read the same words as the scope of a commit does.
"""

import re

# The words that end what a text names: a text is read up to the first of them, alone (B-0053).
OUT_OF_BOUNDS = "Out of bounds:"
_OPENING = "([{<\"'`"
_CLOSING = ")]}>\"'`,;:.!?"
_LINE_OR_TEST = re.compile(r":(?=[0-9:])")


def path_words(text: str) -> frozenset[str]:
    """The words of the text that may name a path, cleaned of the punctuation around them.

    The brackets and quotes at the start of a word and the punctuation at its end are stripped,
    one leading ./ is dropped, and a line number or a test name after a colon is cut, so
    src/a.py:12 and src/a.py::test_x are read as src/a.py.
    """
    words = (word.lstrip(_OPENING).rstrip(_CLOSING) for word in text.split())
    cleaned = (_LINE_OR_TEST.split(word.removeprefix("./"), maxsplit=1)[0] for word in words)
    return frozenset(word for word in cleaned if word)
