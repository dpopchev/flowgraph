"""The reads of fgraph mcp, as docs/reference.md lists them, are the tools the server runs as
reads, and their count is the count the page gives (U-0156)."""

import re
from pathlib import Path

from flowgraph.mcp.reads import READ_TOOLS

REFERENCE = Path(__file__).parents[2] / "docs" / "reference.md"
READS = re.compile(r"the (\w+) reads of fgraph mcp are (.*?), the six")
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def listed() -> tuple[str, list[str]]:
    """The count word and the names of the reads the page gives, its line breaks as spaces."""
    text = " ".join(REFERENCE.read_text(encoding="utf-8").split())
    found = READS.search(text)
    return ("", []) if found is None else (found.group(1), re.split(r", | and ", found.group(2)))


def test_the_reads_the_reference_lists_are_the_read_tools_of_the_server() -> None:
    count, names = listed()
    assert (count, sorted(names)) == (WORDS[len(READ_TOOLS)], sorted(t.name for t in READ_TOOLS))
