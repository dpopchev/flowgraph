"""The references and the inputs between folders of text files, a pure read (S-0391)."""

import pytest

from flowgraph.about.domains_role import listing_of
from flowgraph.about.domains_tex_links import (
    TextLink,
    TextRelating,
    TextRelation,
    text_relations_of,
)

pytestmark = pytest.mark.view

TERMS = ["search", "validity"]
SEARCH = "chapters/10_search/walk.tex"
VALIDITY = "chapters/20_validity/rules.tex"


def related(texts: dict[str, str], term: str = "search") -> dict[str, TextRelation]:
    """The text relations of the domains of the term, over the vocabulary search and validity."""
    return dict(text_relations_of(listing_of(term, texts).domains, TERMS, texts))


def test_a_reference_to_a_label_of_another_domain_relates_the_two_folders_both_ways() -> None:
    texts = {SEARCH: "\\label{ch:search}\n", VALIDITY: "\\label{ch:validity} \\ref{ch:search}\n"}
    assert related(texts, "validity") == {
        "chapters/20_validity": TextRelation((TextLink("search", ("ch:search",), ()),), ())
    }
    assert related(texts) == {
        "chapters/10_search": TextRelation(
            (), (TextRelating("chapters/20_validity", ("ch:search",), ()),)
        )
    }


@pytest.mark.parametrize("command", ["ref", "eqref", "autoref", "cref", "Cref"])
def test_each_of_the_five_commands_is_a_reference(command: str) -> None:
    texts = {SEARCH: "\\label{a}\n", VALIDITY: f"\\{command}{{a}}\n"}
    assert related(texts, "validity")["chapters/20_validity"].links[0].labels == ("a",)


def test_a_comma_list_of_one_reference_is_split_and_each_label_listed_once() -> None:
    texts = {SEARCH: "\\label{a}\\label{b}\n", VALIDITY: "\\cref{a, b} \\ref{a}\n"}
    assert related(texts, "validity")["chapters/20_validity"].links[0].labels == ("a", "b")


def test_a_reference_in_a_comment_and_a_label_nobody_defines_are_left_out() -> None:
    texts = {SEARCH: "\\label{a}\n", VALIDITY: "% \\ref{a}\n\\ref{nowhere}\n"}
    assert related(texts, "validity")["chapters/20_validity"] == TextRelation((), ())


def test_a_reference_into_its_own_domain_is_no_relation_a_folder_inside_it_included() -> None:
    texts = {
        SEARCH: "\\ref{inner}\n",
        "chapters/10_search/figures/one.tex": "\\label{inner}\n\\ref{ch}\n",
        "chapters/10_search/two.tex": "\\label{ch}\n",
    }
    assert related(texts)["chapters/10_search"] == TextRelation((), ())


def test_a_label_in_a_folder_that_is_no_domain_of_a_term_of_the_vocabulary_is_left_out() -> None:
    texts = {"chapters/50_other/a.tex": "\\label{a}\n", SEARCH: "\\ref{a}\n"}
    assert related(texts)["chapters/10_search"] == TextRelation((), ())
    texts = {"chapters/20_validity/a.tex": "\\label{a}\n", SEARCH: "\\ref{a}\n"}
    only = text_relations_of(listing_of("search", texts).domains, ["search"], texts)
    assert only["chapters/10_search"] == TextRelation((), ())


def test_an_input_names_a_file_by_its_path_with_or_without_its_extension() -> None:
    texts = {
        SEARCH: "x",
        VALIDITY: "\\input{chapters/10_search/walk}\n\\include{chapters/10_search/walk.tex}\n",
    }
    assert related(texts, "validity")["chapters/20_validity"].links == (
        TextLink("search", (), (SEARCH,)),
    )


def test_an_input_is_resolved_relative_to_the_file_that_holds_it_then_by_a_unique_stem() -> None:
    texts = {
        "chapters/10_search/bounds.tex": "x",
        "chapters/10_search/deep/other.tex": "x",
        VALIDITY: "\\input{../10_search/bounds}\n\\input{other}\n",
    }
    assert related(texts, "validity")["chapters/20_validity"].links[0].inputs == (
        "chapters/10_search/bounds.tex",
        "chapters/10_search/deep/other.tex",
    )


def test_a_stem_two_files_hold_a_macro_and_a_missing_file_are_skipped() -> None:
    texts = {
        "chapters/10_search/a/same.tex": "x",
        "chapters/20_validity/b/same.tex": "x",
        VALIDITY: "\\input{same}\n\\input{\\jobname}\n\\input{nothing}\n",
    }
    assert related(texts, "validity")["chapters/20_validity"] == TextRelation((), ())


def test_the_terms_are_by_the_most_labels_and_inputs_first_then_by_name() -> None:
    texts = {
        "chapters/10_search/a.tex": "\\label{s}\n",
        "chapters/30_audit/a.tex": "\\label{u}\\label{v}\n",
        VALIDITY: "\\ref{s}\\ref{u}\\ref{v}\n",
    }
    found = text_relations_of(listing_of("validity", texts).domains, [*TERMS, "audit"], texts)
    assert [one.term for one in found["chapters/20_validity"].links] == ["audit", "search"]


def test_a_domain_with_no_text_file_has_no_entry() -> None:
    texts = {"lib/search/search.py": "class Search: ...\n", VALIDITY: "\\ref{a}\n"}
    assert related(texts) == {}
