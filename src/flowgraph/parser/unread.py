"""What a command that does not yet read a Risk says of one: a warning, or a refusal of a change.

KINDS of flowgraph.store.store, which such a command reads, holds no Risk. A command that lists the
record leaves every Risk out and warns after its output, one that only reads, given a Risk, warns
alone, and one that would change a Risk or name it in an item is refused before it writes (S-0317).
A command leaves this module once it reads HELD_KINDS in place of KINDS.
"""

import argparse

from flowgraph.criterion import not_implemented
from flowgraph.development.commit import Said
from flowgraph.item.id import ItemIdError
from flowgraph.risk import RISK, is_risk_id
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemRow, parse_work_item_id

# The options of a relation that takes no Risk yet, by the argument each is parsed into.
RELATIONS = ("depends_on", "amends", "superseded_by")

# The commands that list the record and leave every Risk out.
LISTINGS = ("watch",)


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
    named: list[tuple[str, str]] = []
    for relation in RELATIONS:
        option = "--" + relation.replace("_", "-")
        named += [(option, text) for text in _texts(getattr(args, relation, None))]
    return [(option, text) for option, text in named if is_risk_id(text)]


def _given(args: argparse.Namespace) -> list[str]:
    """The ids of the Risks the arguments name where none is read yet, each once, as given."""
    return list(dict.fromkeys(text for _, text in _named(args)))


def _left_out(args: argparse.Namespace, store: Store) -> list[WorkItemRow]:
    """The rows of the Risks the output of the command leaves out; none for one that lists none."""
    return store.find_work_item_rows(RISK) if args.command in LISTINGS else []


def risk_said(args: argparse.Namespace, store: Store) -> Said | None:
    """The warning of a command that only reads, given a Risk, with no output; None for the rest.

    Raises RiskUnreadError for a command that would change a Risk or write an item that names
    one, WorkItemNotFoundError for a Risk the record holds none of and WorkItemFileError for a
    file of a Risk that holds none, read here so a listing is refused before its output.
    """
    given = _given(args)
    for text in given:
        store.load_work_item(parse_work_item_id(RISK, text))
    nothing = f"nothing is done with {', '.join(given)}"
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
