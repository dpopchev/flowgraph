"""The context of a session start, read from the record: the shell of the context."""

from flowgraph.across.knowledge_list import knowledge_text, listed_knowledge
from flowgraph.context.model import context_text, make_budget
from flowgraph.record.store import Store
from flowgraph.status import Tops, status_item
from flowgraph.status.next import StartLimit

# The characters a question is cut to, its three dots included.
WIDTH = 150


def cut_question(line: str) -> str:
    """The line of a question as one line of at most 150 characters, and its newline.

    A newline inside it is turned into a space; a longer line is cut to its first 147 characters
    and three dots.
    """
    one = line.removesuffix("\n").replace("\n", " ")
    if len(one) > WIDTH:
        one = one[: WIDTH - 3] + "..."
    return one + "\n"


def context_output(budget: str, store: Store, tops: Tops, limit: StartLimit) -> str:
    """The status, the open questions newest first and a closing line, under the budget.

    Raises ContextBudgetError for a budget that is no whole number of 1 or more, or under what
    the status and the closing line take; nothing is written.
    """
    bound = make_budget(budget)
    live = listed_knowledge(None, None, store, None, True)
    opened = [entry for entry in live if entry.mark == "open"]
    questions = [cut_question(knowledge_text([entry], None, None)) for entry in opened]
    return context_text(status_item(store, tops, limit), questions, len(live) - len(opened), bound)
