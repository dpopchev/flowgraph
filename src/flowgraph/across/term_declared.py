"""Two terms related by a relation a user declares: a term of the category relation names it.

It runs on the store of a record, as relate_term_item does for is-a and part-of, which hands it any
other word. A relation is checked as declared at the write; it may close a cycle and relate a
term to itself.
"""

from flowgraph.item.commands import MESSAGE, Written
from flowgraph.store.store import Store
from flowgraph.term import TermError
from flowgraph.term.category import Category
from flowgraph.term.declared import declare, undeclare


def declared_relation(word: str, store: Store) -> None:
    """Pass when the word is a term of the category relation.

    Raises TermError naming how to declare it: as a term, then given the category relation.
    """
    given = f"fgraph amend {word} --category relation"
    if word not in store.terms.find_term_names():
        raise TermError(
            f"{word!r} is no kind of relation: is-a, part-of or a term of the category relation, "
            f"declared with fgraph add term {word} --means TEXT, then {given}"
        )
    if store.terms.load_term(word).category is not Category.RELATION:
        raise TermError(f"{word!r} is no term of the category relation: declare it with {given}")


def relate_declared(
    first: str, relation: str, second: str, store: Store, remove: bool = False
) -> Written:
    """Relate the first term to the second by the declared relation, or take it back; what it says.

    Raises TermNotFoundError for a term the record holds none of and TermError for a word that is
    no declared relation, a relation held already and one to take back that is not held; nothing
    is saved then.
    """
    term = store.terms.load_term(first)
    store.terms.load_term(second)
    if remove:
        store.terms.save_term(undeclare(term, relation, second))
        said = f"unrelated {first} {relation} {second}\n"
        return Written(said, MESSAGE.format(f"unrelate {first}"))
    declared_relation(relation, store)
    store.terms.save_term(declare(term, relation, second))
    return Written(f"related {first} {relation} {second}\n", MESSAGE.format(f"relate {first}"))
