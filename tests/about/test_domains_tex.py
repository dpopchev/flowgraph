"""The read of the headings and the labels of the text files of a folder (S-0396)."""

import pytest

from flowgraph.about.domains_tex import headings_of, labels_of, text_read

pytestmark = pytest.mark.view


def test_a_chapter_a_section_and_a_subsection_are_headings_in_the_order_they_stand() -> None:
    text = "\\chapter{Search}\n\\section{Walk}\n\\subsection{Index}\n\\section{Again}\n"
    assert headings_of(text) == ["Search", "Walk", "Index", "Again"]


def test_a_starred_form_and_a_form_with_a_short_title_are_headings() -> None:
    assert headings_of("\\section*{Notes}\n\\chapter[Short]{A long title}\n") == [
        "Notes",
        "A long title",
    ]


def test_a_paragraph_and_a_subsubsection_are_no_heading() -> None:
    assert headings_of("\\paragraph{Run-in} text\n\\subsubsection{Fine}\n") == []


def test_a_title_keeps_its_inner_braces_and_folds_its_lines() -> None:
    assert headings_of("\\section{The \\emph{walk}\n  over candidates}\n") == [
        "The \\emph{walk} over candidates"
    ]


def test_a_label_is_listed_and_a_comment_hides_a_heading_and_a_label() -> None:
    text = "\\section{Walk}\\label{sec:walk} % \\label{sec:hidden}\n% \\section{Hidden}\n"
    assert (headings_of(text), labels_of(text)) == (["Walk"], ["sec:walk"])


def test_an_escaped_percent_does_not_open_a_comment() -> None:
    assert labels_of("50\\% of it \\label{sec:kept}\n") == ["sec:kept"]


def test_the_files_are_read_in_path_order_the_headings_first_then_the_labels() -> None:
    texts = {
        "b/two.tex": "\\section{Two}\\label{two}\n",
        "a/one.tex": "\\section{One}\\label{one}\n",
    }
    assert text_read(["b/two.tex", "a/one.tex"], texts) == (("One", "Two"), ("one", "two"))
