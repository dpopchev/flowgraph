"""The slug of a work item: its lower-case text and the slug of a title."""

import pytest

from flowgraph.work_item.slug import SlugError, make_slug, slug_of_title

pytestmark = pytest.mark.model


def test_a_slug_of_letters_digits_and_hyphens_is_kept_as_written() -> None:
    assert make_slug("branch-on-start-2").text == "branch-on-start-2"


@pytest.mark.parametrize(
    "text",
    ["", "Branch", "branch_on", "branch on", "-branch", "branch-", "branch--on", "brånch"],
    ids=["empty", "upper", "underscore", "space", "leading", "trailing", "double", "non-ascii"],
)
def test_a_slug_holding_another_character_is_refused(text: str) -> None:
    with pytest.raises(SlugError, match=r"is no slug: it is lower-case letters and digits"):
        make_slug(text)


def test_the_slug_of_a_title_is_its_first_four_words_lower_cased() -> None:
    assert slug_of_title("Cut the git commands a developer runs") == make_slug(
        "cut-the-git-commands"
    )


def test_the_slug_of_a_title_drops_every_character_but_a_letter_or_a_digit() -> None:
    assert slug_of_title("Raise S-0001's parts: 3") == make_slug("raise-s0001s-parts-3")


def test_the_slug_of_a_title_skips_a_word_with_no_letter_or_digit() -> None:
    assert slug_of_title("Cut -> the 1 ones") == make_slug("cut-the-1-ones")


def test_the_slug_of_a_title_with_no_letter_or_digit_is_refused() -> None:
    with pytest.raises(SlugError):
        slug_of_title("-> !")
