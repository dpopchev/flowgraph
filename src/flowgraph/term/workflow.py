"""A workflow read as its activities in order, each with who does it (S-0346).

The activities of a workflow are the terms of the category activity that are part of it. Their
order is that of the declared relation followed-by between two of them, and who does an activity
is each term it is done-by; the two names are fixed here, and no other relation is read as either.
Pure: it reads plain data and changes nothing. A loop is read, and each activity is listed once.
"""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from flowgraph.term.category import Category
from flowgraph.term.model import Term

# The declared relation from an activity to the one done after it.
FOLLOWED_BY = "followed-by"

# The declared relation from an activity to who does it.
DONE_BY = "done-by"

# One activity followed by another: the first, then the second.
type Step = tuple[str, str]


@dataclass(frozen=True)
class Activity:
    """An activity in its place: who does it, those after it and those it goes back to."""

    name: str
    actors: tuple[str, ...]
    then: tuple[str, ...]
    back_to: tuple[str, ...]


def in_order(names: Sequence[str], steps: Collection[Step]) -> list[str]:
    """The names in order, each once: each after every name that leads to it.

    The names come in the order their terms were added, and a tie goes to the one given first.
    Where loops leave no name all of whose leaders are listed, the next is the first given of the
    names on a loop that a listed name leads to, else of the names on a loop. A name joined to no
    other comes last; a step of a name to itself, or to a name not given, joins none.
    """
    kept = {(a, b) for a, b in steps if a != b and a in names and b in names}
    joined = [name for name in names if any(name in step for step in kept)]
    leaders = {name: {first for first, then in kept if then == name} for name in joined}
    looped = [name for name in joined if name in _reached(name, kept)]
    listed: list[str] = []
    left = list(joined)
    while left:
        done = set(listed)
        ready = [each for each in left if leaders[each] <= done]
        on_loop = [each for each in looped if each in left]
        entered = [each for each in on_loop if leaders[each] & done]
        listed.append((ready or entered or on_loop)[0])
        left.remove(listed[-1])
    return [*listed, *(name for name in names if name not in joined)]


def _reached(name: str, steps: Collection[Step]) -> set[str]:
    """Every name the steps lead to from the name, one step or more."""
    reached: set[str] = set()
    pending = [name]
    for current in pending:  # the list grows while it is read
        for first, then in steps:
            if first == current and then not in reached:
                reached.add(then)
                pending.append(then)
    return reached


def activities(workflow: str, terms: Mapping[str, Term]) -> list[Activity]:
    """The activities of the workflow in order, each with its actors and its steps.

    Ties and loops go to the activity added first, then by name. The steps after an activity and
    back from it are each in the order of the workflow; a step to a term of no activity of this
    workflow is left out.
    """
    names = [
        term.name
        for term in sorted(terms.values(), key=lambda each: (each.added, each.name))
        if workflow in term.part_of and term.category is Category.ACTIVITY
    ]
    steps = [(name, to) for name in names for by, to in terms[name].relations if by == FOLLOWED_BY]
    place = {name: at for at, name in enumerate(in_order(names, steps))}
    return [
        Activity(
            name,
            tuple(to for by, to in terms[name].relations if by == DONE_BY),
            _after(name, steps, place, back=False),
            _after(name, steps, place, back=True),
        )
        for name in place
    ]


def _after(
    name: str, steps: Collection[Step], place: Mapping[str, int], back: bool
) -> tuple[str, ...]:
    """The activities the steps of the name lead to: those at or before its place when back."""
    ends = [to for first, to in steps if first == name and to in place]
    return tuple(
        sorted((to for to in ends if (place[to] <= place[name]) == back), key=place.__getitem__)
    )
