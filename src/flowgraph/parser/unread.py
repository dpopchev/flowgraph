"""What a command that does not yet read a Risk says of one: a warning, or a refusal of a change.

KINDS of flowgraph.store.store, which such a command reads, holds no Risk. A command that lists the
record leaves every Risk out and warns after its output, one that only reads, given a Risk, warns
alone, and one that would change a Risk or name it in an item is refused before it writes (S-0317).
A command leaves this module once it reads HELD_KINDS in place of KINDS.
"""

import argparse
import re

from flowgraph.criterion import not_implemented
from flowgraph.development.commit import Said
from flowgraph.item.id import ItemIdError
from flowgraph.risk import RISK, is_risk_id
from flowgraph.status.rows import COMPLETED
from flowgraph.store.store import Store
from flowgraph.term import is_term_name
from flowgraph.work_item import WorkItemRow, parse_work_item_id

# The commands that only read and, given a Risk, do not read it yet.
READERS = ("about", "brief")

# The commands that would change the Risk they are given.
CHANGERS = ("start", "block", "unblock", "land", "hand")

# The answer of a complete of a Risk that is not taken yet: it writes nothing and exits 2.
NOT_TAKEN = "occurred"

# The options of a relation that takes no Risk yet, by the argument each is parsed into.
RELATIONS = ("depends_on", "filed_during", "amends", "superseded_by")

# The commands that list the record and leave every Risk out; knowledge leaves out those that
# keep a line and are not completed, as it lists the lines of a completed one.
LISTINGS = ("watch", "graph", "shortfall", "tracker")

# The ref of a line a Risk keeps, as written or in any spelling of its id: `R-0001#2`, `r1#2`.
LINE_OF_RISK = re.compile(r"[Rr]-?\d+#\d+")

# The commands that list what is under the Feature they are given, and those that list what was
# filed during the work item they are given.
UNDER = ("show", "about", "goal")
DURING = ("show", "about")


class RiskUnreadError(ItemIdError):
    """A command that would change a Risk, or write an item that names one, and takes none yet."""


def _texts(value: object) -> list[str]:
    """The texts an argument holds: its one text, those of a list, none for any other."""
    if isinstance(value, str):
        return [value]
    return [each for each in value if isinstance(each, str)] if isinstance(value, list) else []


def _named(args: argparse.Namespace) -> list[tuple[str, str]]:
    """The Risks the arguments name where none is read yet, each as its option and its text.

    The option is empty for the item the command is given and the parent of a Task, and is the
    option of a relation, as --depends-on, for a Risk that one names.
    """
    progress = args.command == "note" and args.progress is not None
    takes = args.command in (*READERS, *CHANGERS) or progress
    named = [("", text) for text in _texts(getattr(args, "id", None))] if takes else []
    if args.command == "add" and args.kind == "task":
        named += [("", text) for text in _texts(args.parent)]
    for relation in RELATIONS:
        option = "--" + relation.replace("_", "-")
        named += [(option, text) for text in _texts(getattr(args, relation, None))]
    return [(option, text) for option, text in named if is_risk_id(text)]


def _given(args: argparse.Namespace) -> list[str]:
    """The ids of the Risks the arguments name where none is read yet, each once, as given."""
    return list(dict.fromkeys(text for _, text in _named(args)))


def _line_of_risk(args: argparse.Namespace) -> str:
    """The ref of a line of a Risk a place or a show is given, as given; "" for any other."""
    if args.command not in ("place", "show"):
        return ""
    named = args.ref if args.command == "place" else args.id
    return named if isinstance(named, str) and LINE_OF_RISK.fullmatch(named) else ""


def _left_out(args: argparse.Namespace, store: Store) -> list[WorkItemRow]:
    """The rows of the Risks the output of the command leaves out; none for one that lists none.

    A term lists the Risks about it, but not through the edges of --through.
    """
    if args.command in LISTINGS:
        return store.find_work_item_rows(RISK)
    if args.command == "knowledge":
        return [
            row
            for row in store.find_work_item_rows(RISK)
            if row.state != COMPLETED
            and store.load_work_item(parse_work_item_id(RISK, row.id)).knowledge
        ]
    if args.command not in UNDER:
        return []
    named = _texts(args.id)
    if not getattr(args, "through", False):
        during = named if args.command in DURING else []
        rows = store.find_work_item_rows(RISK)
        return [row for row in rows if row.parent in named or row.filed_during in during]
    if len(named) > 1 or not is_term_name(named[0]):
        return []
    return [row for row in store.find_work_item_rows(RISK) if named[0] in row.about]


def risk_said(args: argparse.Namespace, store: Store) -> Said | None:
    """The warning of a command that only reads, given a Risk, with no output; None for the rest.

    A complete of a Risk with the answer occurred is the exception: its warning is on the error
    output with the exit status 2, as a command that changes nothing it should change exits.
    Raises RiskUnreadError for a command that would change a Risk or write an item that names
    one, WorkItemNotFoundError for a Risk the record holds none of and WorkItemFileError for a
    file of a Risk that holds none, read here so a listing is refused before its output.
    """
    given = _given(args)
    for text in given:
        store.load_work_item(parse_work_item_id(RISK, text))
    if args.command == "complete" and args.answer == NOT_TAKEN and is_risk_id(args.id):
        store.load_work_item(parse_work_item_id(RISK, args.id))
        what = (
            f"fgraph complete of a Risk with the answer {NOT_TAKEN}: nothing is done with {args.id}"
        )
        return Said("", f"{not_implemented(what)}\n", 2)
    line = _line_of_risk(args)
    if line:
        nothing = f"nothing is done with {line}"
        if args.command == "place":
            raise RiskUnreadError(f"fgraph place does not take a Risk yet: {nothing}")
        return Said("", f"{not_implemented(f'fgraph show of a line of a Risk: {nothing}')}\n")
    nothing = f"nothing is done with {', '.join(given)}"
    if given and args.command in READERS:
        return Said("", f"{not_implemented(f'fgraph {args.command} of a Risk: {nothing}')}\n")
    if given:
        raise RiskUnreadError(f"fgraph {_refused(args)} does not take a Risk yet: {nothing}")
    _left_out(args, store)
    return None


def _refused(args: argparse.Namespace) -> str:
    """What a refusal names that takes no Risk yet: the command, or its option of a relation.

    An add names its kind, a note of a progress line its option, and a Risk named by a relation
    only, as amend R-0001 --depends-on R-0002, the option, since the command takes a Risk.
    """
    named = _named(args)
    command = f"add {args.kind}" if args.command == "add" else args.command
    if args.command == "note":
        return "note --progress"
    if any(not option for option, _ in named):
        return command
    return f"{command} {named[0][0]}"


def _are(ids: list[str], where: str) -> str:
    """The ids and where they are, as `R-0001 is under it` and `R-0001, R-0002 are under it`."""
    return f"{', '.join(ids)} {'is' if len(ids) == 1 else 'are'} {where}"


def risks_left_out(args: argparse.Namespace, store: Store) -> str:
    """The warning of a command whose output leaves Risks out, naming each; "" for none."""
    left = [] if _given(args) else [row.id for row in _left_out(args, store)]
    if not left:
        return ""
    return f"{not_implemented(f'fgraph {args.command} of a Risk: {_are(left, "left out")}')}\n"
