"""The context of a session start, read from the record: the shell of the context."""

from flowgraph.across.knowledge_list import KnowledgeEntry, knowledge_text, listed_knowledge
from flowgraph.context.model import make_budget, session_text
from flowgraph.status import Tops, status_item
from flowgraph.status.next import StartLimit
from flowgraph.store.store import Store
from flowgraph.term.process import TermOf, term_of

# The characters a question is cut to, its three dots included.
WIDTH = 150
# The characters the text of a standing line is cut to, its three dots included.
STANDING_WIDTH = 100


def cut_question(line: str) -> str:
    """The line of a question as one line of at most 150 characters, and its newline.

    A newline inside it is turned into a space; a longer line is cut to its first 147 characters
    and three dots.
    """
    one = line.removesuffix("\n").replace("\n", " ")
    if len(one) > WIDTH:
        one = one[: WIDTH - 3] + "..."
    return one + "\n"


def standing_line(entry: KnowledgeEntry) -> str:
    """The line of a standing line: its ref, its files, its terms and its text cut short.

    The files and the terms read "no file" and "no term" when none; the text is turned onto one
    line and cut to 100 characters, its three dots included, and the head is kept whole.
    """
    files = ", ".join(entry.governs) or "no file"
    terms = ", ".join(entry.about) or "no term"
    one = entry.text.replace("\n", " ")
    if len(one) > STANDING_WIDTH:
        one = one[: STANDING_WIDTH - 3] + "..."
    return f"{entry.ref}  {files}  {terms}  {one}\n"


def context_output(budget: str, store: Store, tops: Tops, limit: StartLimit) -> str:
    """The status, the term names, the standing lines and the open questions, under the budget.

    The term names are sorted by name, the project ones apart from the process ones; the standing
    lines and the open questions are newest first. Raises ContextBudgetError for a budget that is
    no whole number of 1 or more, or under the status headers and the closing lines; a status
    longer than the budget is cut to its headers and the item lines that fit; nothing is written.
    """
    bound = make_budget(budget)
    live = listed_knowledge(None, None, store, None, True)
    opened = [entry for entry in live if entry.mark == "open"]
    standing = [entry for entry in live if entry.mark == "standing"]
    questions = [cut_question(knowledge_text([entry], None, None)) for entry in opened]
    names = sorted(store.terms.find_term_names())
    project = [name for name in names if term_of(name) is TermOf.PROJECT]
    process = [name for name in names if term_of(name) is TermOf.PROCESS]
    return session_text(
        status_item(store, tops, limit),
        project,
        process,
        [standing_line(entry) for entry in standing],
        questions,
        len(live) - len(opened) - len(standing),
        bound,
    )
