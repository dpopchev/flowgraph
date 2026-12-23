"""The words a tool of fgraph mcp takes that its listing says in the description, not as an enum.

Each argument is typed by the Enum of its words, so a word outside them is refused, but the tool is
listed as the string it was listed as, which keeps the size of the listed tools (B-0154#2).
"""

from typing import Annotated

from pydantic import WithJsonSchema

from flowgraph.side import TermOf
from flowgraph.term.category import Category
from flowgraph.work_item import Complexity

LISTED_STRING = WithJsonSchema({"type": "string"})

# The complexity of an item, the side of a term and the category of a term, each listed as a string.
ComplexityWord = Annotated[Complexity, LISTED_STRING]
SideWord = Annotated[TermOf, LISTED_STRING]
CategoryWord = Annotated[Category, LISTED_STRING]
