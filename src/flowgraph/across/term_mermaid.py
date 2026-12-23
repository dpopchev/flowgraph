"""The Mermaid flowchart of the terms of fgraph terms --format mermaid (S-0296).

One node per term, its id the prefix t_ and the name with each - written _, its label the name in
quotes; one edge per relation whose two ends are drawn, is-a before part-of, then the relations a
user declared, each labelled by its name. A workflow named alone is drawn with its activities and
who does each (S-0346). The lines are checked by their text, no renderer being run.
"""

from collections.abc import Sequence

from flowgraph.across.term_item import terms_held
from flowgraph.store.store import Store
from flowgraph.term import Term
from flowgraph.term.category import Category
from flowgraph.term.relation import RelationKind
from flowgraph.term.workflow import activities

HEADER = "flowchart TD"


def node_id(name: str) -> str:
    """The id of the node of a term: the prefix t_, then the name with _ for each -."""
    return "t_" + name.replace("-", "_")


def terms_mermaid(store: Store, names: Sequence[str] = (), category: Category | None = None) -> str:
    """The flowchart of the terms of the record, or of the names given, one line each and a newline.

    The node of a term with a category ends in `:::` and the category, a class no style is
    declared for; with a category given, the terms of it alone. One name alone that is a workflow
    draws it with its activities and the terms each is done-by.

    Raises TermNotFoundError for a name the record holds no term of.
    """
    terms = terms_held(store, _widened(store, names), category)
    drawn = {term.name for term in terms}
    lines = [HEADER]
    lines += [_node(term) for term in sorted(terms, key=_name)]
    edges = sorted(
        (term.name, kind, target)
        for term in terms
        for kind, targets in (
            (RelationKind.IS_A, term.is_a),
            (RelationKind.PART_OF, term.part_of),
        )
        for target in targets
        if target in drawn
    )
    edges += sorted(
        (term.name, by, to) for term in terms for by, to in term.relations if to in drawn
    )
    lines += [
        f"  {node_id(source)} -->|{kind}| {node_id(target)}" for source, kind, target in edges
    ]
    return "\n".join(lines) + "\n"


def _widened(store: Store, names: Sequence[str]) -> list[str]:
    """The names given; for one workflow named alone, it with its activities and their actors."""
    if len(set(names)) != 1 or store.terms.load_term(names[0]).category is not Category.WORKFLOW:
        return list(names)
    held = {each: store.terms.load_term(each) for each in store.terms.find_term_names()}
    listed = activities(names[0], held)
    return [names[0], *(each.name for each in listed), *(n for each in listed for n in each.actors)]


def _node(term: Term) -> str:
    """The line of the node of a term, with its category as the class when it has one."""
    kept = "" if term.category is None else f":::{term.category.value}"
    return f'  {node_id(term.name)}["{term.name}"]{kept}'


def _name(term: Term) -> str:
    """The name of a term, the key of its node's order."""
    return term.name
