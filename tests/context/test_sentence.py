"""The first sentence of the text of a line: where it ends and how it is cut."""

import pytest

from flowgraph.context.sentence import SENTENCE_WIDTH, first_sentence

pytestmark = pytest.mark.model


def test_two_sentences_give_the_first() -> None:
    assert first_sentence("It rules a file. It was decided on a day.") == "It rules a file."


def test_a_text_of_one_sentence_without_a_stop_is_whole() -> None:
    assert first_sentence("no stop at all") == "no stop at all"


def test_a_ref_does_not_end_the_sentence() -> None:
    assert first_sentence("See S-0001#2 for it. Next one.") == "See S-0001#2 for it."


def test_a_path_does_not_end_the_sentence() -> None:
    assert first_sentence("It changes src/a.py and more. Next.") == "It changes src/a.py and more."


def test_a_version_does_not_end_the_sentence() -> None:
    assert first_sentence("Since v0.30.0 it holds. Next.") == "Since v0.30.0 it holds."


def test_a_stop_before_a_lowercase_word_does_not_end_it() -> None:
    assert first_sentence("About e.g. this one. Next.") == "About e.g. this one."


def test_a_stop_before_a_number_in_brackets_does_not_end_it() -> None:
    assert first_sentence("It holds. (2) is its next. Then more.") == "It holds. (2) is its next."


def test_a_newline_and_a_run_of_spaces_are_one_space() -> None:
    assert first_sentence("one\n  two   three. Four.") == "one two three."


def test_a_sentence_longer_than_the_width_is_cut_with_its_three_dots() -> None:
    assert first_sentence("a" * 250 + ". B.") == "a" * 197 + "..."


def test_a_sentence_of_exactly_the_width_is_whole() -> None:
    assert first_sentence("a" * (SENTENCE_WIDTH - 1) + ". B.") == "a" * (SENTENCE_WIDTH - 1) + "."


def test_the_empty_text_gives_the_empty_text() -> None:
    assert first_sentence("") == ""
