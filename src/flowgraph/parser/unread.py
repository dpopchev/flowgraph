"""What a command that does not yet read a Risk says of one: a warning, or a refusal of a change.

KINDS of flowgraph.store.store, which such a command reads, holds no Risk. A command that lists the
record leaves every Risk out and warns after its output, one that only reads, given a Risk, warns
alone, and one that would change a Risk or name it in an item is refused before it writes (S-0317).
A command leaves this module once it reads HELD_KINDS in place of KINDS.
"""

import argparse

from flowgraph.across.feature_item import is_feature_id
from flowgraph.criterion import not_implemented
from flowgraph.development.commit import Said
from flowgraph.item.id import ItemIdError
from flowgraph.risk import RISK, is_risk_id
from flowgraph.store.store import Store
from flowgraph.term import is_term_name
from flowgraph.work_item import WorkItemRow, parse_work_item_id

# The commands that only read and, given a Risk, do not read it yet.
READERS = ("about", "brief")

# The commands that would change the Risk they are given.
CHANGERS = (
    "amend",
    "start",
    "block",
    "unblock",
    "complete",
    "land",
    "remove",
    "note",
    "hand",
)

# The options of a relation that takes no Risk yet, by the argument each is parsed into.
RELATIONS = ("depends_on", "filed_during", "amends", "superseded_by")

# The commands that list the record and leave every Risk out.
LISTINGS = ("status", "context", "watch", "graph", "shortfall", "tracker")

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


def _given(args: argparse.Namespace) -> list[str]:
    """The ids of the Risks the arguments name where none is read yet, each once, as given."""
    takes = args.command in (*READERS, *CHANGERS)
    texts = _texts(getattr(args, "id", None)) if takes else []
    if args.command == "add" and args.kind == "task":
        texts += _texts(args.parent)
    for relation in RELATIONS:
        texts += _texts(getattr(args, relation, None))
    return list(dict.fromkeys(text for text in texts if is_risk_id(text)))


def _left_out(args: argparse.Namespace, store: Store) -> list[WorkItemRow]:
    """The rows of the Risks the output of the command leaves out; none for one that lists none.

    A term lists the Risks about it, but not through the edges of --through.
    """
    if args.command in LISTINGS:
        return store.find_work_item_rows(RISK)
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

    Raises RiskUnreadError for a command that would change a Risk, the remove of the Feature it is
    under among them, or write an item that names one, WorkItemNotFoundError for a Risk the record
    holds none of and WorkItemFileError for a file of a Risk that holds none, read here so a
    listing is refused before its output.
    """
    given = _given(args)
    for text in given:
        store.load_work_item(parse_work_item_id(RISK, text))
    nothing = f"nothing is done with {', '.join(given)}"
    if given and args.command in READERS:
        return Said("", f"{not_implemented(f'fgraph {args.command} of a Risk: {nothing}')}\n")
    if given:
        command = f"add {args.kind}" if args.command == "add" else args.command
        raise RiskUnreadError(f"fgraph {command} does not take a Risk yet: {nothing}")
    if args.command == "remove" and is_feature_id(args.id):
        under = [row.id for row in store.find_work_item_rows(RISK) if row.parent == args.id]
        if under:
            kept = f"{args.id} is kept, {_are(under, 'under it')}"
            raise RiskUnreadError(f"fgraph remove does not take a Risk yet: {kept}")
    _left_out(args, store)
    return None


def _are(ids: list[str], where: str) -> str:
    """The ids and where they are, as `R-0001 is under it` and `R-0001, R-0002 are under it`."""
    return f"{', '.join(ids)} {'is' if len(ids) == 1 else 'are'} {where}"


def risks_left_out(args: argparse.Namespace, store: Store) -> str:
    """The warning of a command whose output leaves Risks out, naming each; "" for none."""
    left = [] if _given(args) else [row.id for row in _left_out(args, store)]
    if not left:
        return ""
    return f"{not_implemented(f'fgraph {args.command} of a Risk: {_are(left, "left out")}')}\n"
