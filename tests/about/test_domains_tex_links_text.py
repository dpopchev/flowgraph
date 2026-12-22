"""The lines of the references and inputs between folders of text files, as text and as JSON."""

import pytest

from flowgraph.about.domains_moves import Action
from flowgraph.about.domains_relations import Link, Relating, Relation
from flowgraph.about.domains_relations_text import relation_text
from flowgraph.about.domains_tex_links import TextLink, TextRelating, TextRelation
from flowgraph.about.domains_tex_links_text import links_json

pytestmark = pytest.mark.view

FILE = "chapters/10_search/bounds.tex"


def test_a_term_is_a_line_with_the_count_of_its_labels_and_inputs_then_one_line_each() -> None:
    found = TextRelation((TextLink("search", ("ch:a", "ch:b"), (FILE,)),), ())
    assert relation_text(None, found) == (
        "      relates\n"
        "        search  2 labels referred, 1 input\n"
        "          ch:a\n"
        "          ch:b\n"
        f"          input  {FILE}\n"
    )


def test_one_label_alone_and_inputs_alone_are_said_in_the_singular_and_the_plural() -> None:
    found = TextRelation(
        (TextLink("search", ("ch:a",), ()), TextLink("audit", (), (FILE, "b.tex"))), ()
    )
    lines = relation_text(None, found).splitlines()
    assert lines[1] == "        search  1 label referred"
    assert lines[3] == "        audit  2 inputs"


def test_a_folder_that_relates_to_the_domain_is_a_line_with_its_labels_and_inputs() -> None:
    found = TextRelation((), (TextRelating("chapters/20_validity", ("ch:a",), (FILE,)),))
    assert relation_text(None, found) == (
        f"      related by  chapters/20_validity\n        ch:a\n        input  {FILE}\n"
    )


def test_past_ten_labels_ten_inputs_ten_terms_and_ten_folders_the_rest_is_one_line_each() -> None:
    many = tuple(f"l{place:02}" for place in range(13))
    links = tuple(TextLink(f"term{place:02}", (), (FILE,)) for place in range(12))
    text = relation_text(None, TextRelation((TextLink("search", many, many),), ()))
    assert "          3 more labels\n" in text and "          3 more inputs\n" in text
    text = relation_text(None, TextRelation(links, ()))
    assert text.splitlines()[-1] == "        2 more terms referred"
    by = tuple(TextRelating(f"chapters/{place:02}_a", (), (FILE,)) for place in range(11))
    assert relation_text(None, TextRelation((), by)).splitlines()[-1] == (
        "      1 more folder refer to it"
    )


def test_a_folder_of_text_with_nothing_related_prints_no_line() -> None:
    assert relation_text(None, TextRelation((), ())) == ""
    assert relation_text(None, None) == ""


def test_a_folder_with_both_reads_has_one_relates_line_the_python_terms_then_the_text_terms() -> (
    None
):
    python = Relation(
        (Link("order", 1, (Action("lib/a.py", "billed", ("Order",), ()),)),),
        (Relating("lib/b", (Action("lib/b.py", "paid", ("Order",), ()),)),),
        0,
    )
    found = TextRelation(
        (TextLink("search", ("ch:a",), ()),), (TextRelating("chapters/20_validity", (), (FILE,)),)
    )
    assert relation_text(python, found) == (
        "      relates\n"
        "        order  1 name imported\n"
        "          billed  Order\n"
        "        search  1 label referred\n"
        "          ch:a\n"
        "      related by  lib/b\n"
        "        paid  Order\n"
        "      related by  chapters/20_validity\n"
        f"        input  {FILE}\n"
    )


def test_a_folder_with_python_and_nothing_else_related_still_says_it_relates_to_no_other_term() -> (
    None
):
    assert relation_text(Relation((), (), 0), TextRelation((), ())) == (
        "      relates to no other term\n"
    )


def test_json_holds_the_labels_and_inputs_with_their_folded_counts_and_empty_lists_for_none() -> (
    None
):
    many = tuple(f"l{place:02}" for place in range(12))
    found = TextRelation((TextLink("search", many, (FILE,)),), ())
    said = links_json(found)
    assert said["relates"] == [
        {
            "term": "search",
            "labels": list(many[:10]),
            "labels_folded": 2,
            "inputs": [FILE],
            "inputs_folded": 0,
        }
    ]
    assert links_json(None) == {
        "relates": [],
        "relates_folded": 0,
        "related_by": [],
        "related_by_folded": 0,
    }
