"""The gaps a state has that the state of a ref has not, of the kinds term-no-module and
package-no-term (S-0331).

Pure over the terms and the modules of two states: a gap is new when its subject is in the list of
the state now and not in that of the ref. A view that writes nothing.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass

from flowgraph.output_format import OutputFormat
from flowgraph.shortfall.document import ShortfallFormatError
from flowgraph.shortfall.model import Finding, Kind
from flowgraph.shortfall.modules import Modules, modules_of, packages_no_term, terms_no_module
from flowgraph.store.store import Store
from flowgraph.term import Term
from flowgraph.term.model import TERMS, parse_term
from flowgraph.term.process import TermOf, term_of

KINDS = (Kind.TERM_NO_MODULE, Kind.PACKAGE_NO_TERM)


class UnknownRefError(ValueError):
    """A ref git does not know; the message names it. A usage refusal of the command line."""

    def __init__(self, ref: str) -> None:
        super().__init__(f"{ref} is a ref git does not know")


class NoWorkTreeError(ValueError):
    """A record in no git work tree, where a ref has no meaning. A usage refusal of the command."""

    def __init__(self) -> None:
        super().__init__("fgraph shortfall --since needs the record inside a git work tree")


@dataclass(frozen=True)
class State:
    """What the gaps are read from: the terms of a record and the modules under src/."""

    terms: tuple[Term, ...]
    modules: Modules


def state_now(store: Store, modules: Modules) -> State:
    """The state of the record as the store holds it and the modules given, read from the disk."""
    names = sorted(store.terms.find_term_names())
    return State(tuple(store.terms.load_term(name) for name in names), modules)


def state_of(
    tree: Mapping[str, str] | None, record: str, ref: str, exclude: Sequence[str] = ()
) -> State:
    """The state a ref held, from the texts of its files by path from the top of the work tree.

    The terms are the files of the folder terms of the record; the modules are those of the Python
    files under src/, those under an excluded path left out (S-0402). Raises UnknownRefError
    naming the ref when the tree is None.
    """
    if tree is None:
        raise UnknownRefError(ref)
    folder = f"{record}/{TERMS}/"
    terms = tuple(
        parse_term(text, path) for path, text in sorted(tree.items()) if path.startswith(folder)
    )
    return State(terms, modules_of(tree, exclude))


def _project(state: State) -> list[tuple[str, str]]:
    """The project terms of the state as (name, meaning); those of the process and those with a
    category, which name the business and no module, are left out."""
    return [
        (term.name, term.meaning)
        for term in state.terms
        if term_of(term.name, term.side) is TermOf.PROJECT and term.category is None
    ]


def gaps(state: State) -> dict[Kind, list[Finding]]:
    """The gaps of the two kinds the state has, as fgraph shortfall reads them.

    With no module known the terms with no module are none, as the read of the disk has it.
    """
    part_of = {term.name: term.part_of for term in state.terms}
    names = [term.name for term in state.terms]
    return {
        Kind.TERM_NO_MODULE: terms_no_module(_project(state), state.modules, part_of)
        if state.modules.names
        else [],
        Kind.PACKAGE_NO_TERM: packages_no_term(names, state.modules),
    }


def new_gaps(now: State, then: State) -> dict[Kind, list[Finding]]:
    """The gaps of the state now whose subject the state of the ref does not have, by kind.

    A ref with no name under src/ holds each of its project terms as a gap already (S-0340,
    B-0216#4): none of them has a module there, so only a term the state now adds is a new gap.
    """
    held = gaps(then)
    if not then.modules.names:
        held[Kind.TERM_NO_MODULE] = terms_no_module(_project(then), then.modules)
    return {
        kind: [each for each in found if each.subject not in {old.subject for old in held[kind]}]
        for kind, found in gaps(now).items()
    }


def _kind_text(kind: Kind, found: list[Finding]) -> str:
    """One kind: its heading with its count, then one line a finding, its title after it."""
    lines = [f"{each.subject}  {each.title}".rstrip() for each in found]
    return "".join(f"{line}\n" for line in (f"{kind} ({len(found)})", *(f"  {x}" for x in lines)))


def since_output(format_: str, ref: str, now: State, then: State) -> tuple[str, int]:
    """What fgraph shortfall --since prints in that format and its exit status.

    The text names each kind with its new gaps, or says there is none; the JSON holds the two kinds
    whatever they found. The status is 1 with a new gap and 0 with none.
    Raises ShortfallFormatError naming the word and the two formats when it is neither.
    """
    if format_ not in (OutputFormat.TEXT, OutputFormat.JSON):
        raise ShortfallFormatError(
            f"--format {format_!r} is not {OutputFormat.TEXT} or {OutputFormat.JSON}, "
            "the two formats of shortfall"
        )
    found = new_gaps(now, then)
    status = 1 if any(found.values()) else 0
    if format_ == OutputFormat.JSON:
        document = {
            "kinds": [
                {
                    "kind": str(kind),
                    "found": [
                        {key: value for key, value in asdict(each).items() if key != "moved_to"}
                        for each in found[kind]
                    ],
                }
                for kind in KINDS
            ]
        }
        return json.dumps(document, indent=2, sort_keys=True) + "\n", status
    if not status:
        return f"no new gap since {ref}\n", 0
    return "".join(_kind_text(kind, found[kind]) for kind in KINDS), 1
