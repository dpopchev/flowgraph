"""The read of the headings and the labels of the text files of a folder (S-0396)."""

import pytest

from flowgraph.about.domains_tex import headings_of, labels_of, text_read

pytestmark = pytest.mark.view


def test_a_chapter_a_section_and_a_subsection_are_headings_in_the_order_they_stand() -> None:
    text = "\\chapter{Order}\n\\section{Item}\n\\subsection{Price}\n\\section{Invoice}\n"
    assert headings_of(text) == ["Order", "Item", "Price", "Invoice"]


def test_a_starred_form_and_a_form_with_a_short_title_are_headings() -> None:
    assert headings_of("\\section*{Order}\n\\chapter[Short]{A long title}\n") == [
        "Order",
        "A long title",
    ]


def test_a_paragraph_and_a_subsubsection_are_no_heading() -> None:
    assert headings_of("\\paragraph{Run-in} text\n\\subsubsection{Fine}\n") == []


def test_a_title_keeps_its_inner_braces_and_folds_its_lines() -> None:
    assert headings_of("\\section{The \\emph{order}\n  of a customer}\n") == [
        "The \\emph{order} of a customer"
    ]


def test_a_label_is_listed_and_a_comment_hides_a_heading_and_a_label() -> None:
    text = "\\section{Order}\\label{sec:order} % \\label{sec:comment}\n% \\section{Comment}\n"
    assert (headings_of(text), labels_of(text)) == (["Order"], ["sec:order"])


def test_an_escaped_percent_does_not_open_a_comment() -> None:
    assert labels_of("50\\% of it \\label{sec:order}\n") == ["sec:order"]


def test_the_files_are_read_in_path_order_the_headings_first_then_the_labels() -> None:
    texts = {
        "20_invoice/a.tex": "\\section{Invoice}\\label{sec:invoice}\n",
        "10_order/a.tex": "\\section{Order}\\label{sec:order}\n",
    }
    assert text_read(["20_invoice/a.tex", "10_order/a.tex"], texts) == (
        ("Order", "Invoice"),
        ("sec:order", "sec:invoice"),
    )
