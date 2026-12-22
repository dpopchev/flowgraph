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

TERMS = ["order", "invoice"]
ORDER = "handbook/10_order/a.tex"
INVOICE = "handbook/20_invoice/a.tex"


def related(texts: dict[str, str], term: str = "order") -> dict[str, TextRelation]:
    """The text relations of the domains of the term, over the vocabulary order and invoice."""
    return dict(text_relations_of(listing_of(term, texts).domains, TERMS, texts))


def test_a_reference_to_a_label_of_another_domain_relates_the_two_folders_both_ways() -> None:
    texts = {ORDER: "\\label{sec:order}\n", INVOICE: "\\label{sec:invoice} \\ref{sec:order}\n"}
    assert related(texts, "invoice") == {
        "handbook/20_invoice": TextRelation((TextLink("order", ("sec:order",), ()),), ())
    }
    assert related(texts) == {
        "handbook/10_order": TextRelation(
            (), (TextRelating("handbook/20_invoice", ("sec:order",), ()),)
        )
    }


@pytest.mark.parametrize("command", ["ref", "eqref", "autoref", "cref", "Cref"])
def test_each_of_the_five_commands_is_a_reference(command: str) -> None:
    texts = {ORDER: "\\label{a}\n", INVOICE: f"\\{command}{{a}}\n"}
    assert related(texts, "invoice")["handbook/20_invoice"].links[0].labels == ("a",)


def test_a_comma_list_of_one_reference_is_split_and_each_label_listed_once() -> None:
    texts = {ORDER: "\\label{a}\\label{b}\n", INVOICE: "\\cref{a, b} \\ref{a}\n"}
    assert related(texts, "invoice")["handbook/20_invoice"].links[0].labels == ("a", "b")


def test_a_reference_in_a_comment_and_a_label_nobody_defines_are_left_out() -> None:
    texts = {ORDER: "\\label{a}\n", INVOICE: "% \\ref{a}\n\\ref{nowhere}\n"}
    assert related(texts, "invoice")["handbook/20_invoice"] == TextRelation((), ())


def test_a_reference_into_its_own_domain_is_no_relation_a_folder_inside_it_included() -> None:
    texts = {
        ORDER: "\\ref{inner}\n",
        "handbook/10_order/figures/one.tex": "\\label{inner}\n\\ref{ch}\n",
        "handbook/10_order/two.tex": "\\label{ch}\n",
    }
    assert related(texts)["handbook/10_order"] == TextRelation((), ())


def test_a_label_in_a_folder_that_is_no_domain_of_a_term_of_the_vocabulary_is_left_out() -> None:
    texts = {"handbook/50_other/a.tex": "\\label{a}\n", ORDER: "\\ref{a}\n"}
    assert related(texts)["handbook/10_order"] == TextRelation((), ())
    texts = {"handbook/20_invoice/b.tex": "\\label{a}\n", ORDER: "\\ref{a}\n"}
    only = text_relations_of(listing_of("order", texts).domains, ["order"], texts)
    assert only["handbook/10_order"] == TextRelation((), ())


def test_an_input_names_a_file_by_its_path_with_or_without_its_extension() -> None:
    texts = {
        ORDER: "x",
        INVOICE: "\\input{handbook/10_order/a}\n\\include{handbook/10_order/a.tex}\n",
    }
    assert related(texts, "invoice")["handbook/20_invoice"].links == (
        TextLink("order", (), (ORDER,)),
    )


def test_an_input_is_resolved_relative_to_the_file_that_holds_it_then_by_a_unique_stem() -> None:
    texts = {
        "handbook/10_order/b.tex": "x",
        "handbook/10_order/deep/other.tex": "x",
        INVOICE: "\\input{../10_order/b}\n\\input{other}\n",
    }
    assert related(texts, "invoice")["handbook/20_invoice"].links[0].inputs == (
        "handbook/10_order/b.tex",
        "handbook/10_order/deep/other.tex",
    )


def test_a_stem_two_files_hold_a_macro_and_a_missing_file_are_skipped() -> None:
    texts = {
        "handbook/10_order/a/same.tex": "x",
        "handbook/20_invoice/b/same.tex": "x",
        INVOICE: "\\input{same}\n\\input{\\jobname}\n\\input{nothing}\n",
    }
    assert related(texts, "invoice")["handbook/20_invoice"] == TextRelation((), ())


def test_the_terms_are_by_the_most_labels_and_inputs_first_then_by_name() -> None:
    texts = {
        "handbook/10_order/a.tex": "\\label{s}\n",
        "handbook/30_refund/a.tex": "\\label{u}\\label{v}\n",
        INVOICE: "\\ref{s}\\ref{u}\\ref{v}\n",
    }
    found = text_relations_of(listing_of("invoice", texts).domains, [*TERMS, "refund"], texts)
    assert [one.term for one in found["handbook/20_invoice"].links] == ["refund", "order"]


def test_a_domain_with_no_text_file_has_no_entry() -> None:
    texts = {"lib/shop/order.py": "class Order: ...\n", INVOICE: "\\ref{a}\n"}
    assert related(texts) == {}
