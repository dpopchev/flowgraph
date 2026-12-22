"""The project terms nothing is about: no item, no knowledge line; a view that writes nothing."""

from flowgraph.across.knowledge_list import collected
from flowgraph.edge_kind import EdgeKind
from flowgraph.graph import nodes_and_edges
from flowgraph.shortfall.model import Finding
from flowgraph.store.store import Store
from flowgraph.term.process import TermOf, term_of


def terms_nothing_is_about(store: Store) -> list[Finding]:
    """The project terms no item or knowledge line is about, by name; process terms are left out."""
    _, edges = nodes_and_edges(store)
    named = {end for kind, _, end in edges if kind == EdgeKind.ABOUT}
    named |= {term for entry in collected(store) for term in entry.about}
    held = [store.terms.load_term(name) for name in sorted(store.terms.find_term_names())]
    return [
        Finding(term.name, None, term.meaning)
        for term in held
        if term_of(term.name, term.side) is TermOf.PROJECT and term.name not in named
    ]
