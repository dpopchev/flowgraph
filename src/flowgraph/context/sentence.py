"""The first sentence of the text of a line, the summary fgraph context prints."""

import re

# The characters a first sentence is cut to, its three dots included.
SENTENCE_WIDTH = 200
# A full stop, then whitespace, then a capital letter: a ref, a path or a version holds none.
_END = re.compile(r"\.(?=\s+[A-Z])")


def first_sentence(text: str) -> str:
    """The first sentence of a text on one line, cut to 200 characters with three dots.

    Whitespace runs become one space; the sentence ends at a full stop followed by whitespace and
    a capital letter, or at the end of the text.
    """
    one = " ".join(text.split())
    found = _END.search(one)
    sentence = one[: found.end()] if found else one
    if len(sentence) > SENTENCE_WIDTH:
        return sentence[: SENTENCE_WIDTH - 3] + "..."
    return sentence
