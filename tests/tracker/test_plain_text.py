"""The plain text a pull takes from an HTML description, pure: lines, lists and links."""

import pytest

from flowgraph.tracker.plain_text import taken_text

pytestmark = pytest.mark.model


def test_a_ul_of_two_items_gives_a_dash_line_each() -> None:
    assert taken_text("<ul><li>one</li><li>two</li></ul>") == "- one\n- two"


def test_an_ol_of_two_items_gives_a_dash_line_each() -> None:
    assert taken_text("<ol><li>one</li><li>two</li></ol>") == "- one\n- two"


def test_a_div_and_a_br_give_a_line_end_each() -> None:
    assert taken_text("<div>one</div><div>two<br>three</div>") == "one\ntwo\nthree"


def test_a_p_after_a_line_gets_one_blank_line_before_it() -> None:
    assert taken_text("<div>one</div><p>two</p>") == "one\n\ntwo"


def test_a_link_with_an_href_gives_its_text_and_its_url() -> None:
    assert taken_text('<a href="https://x.test/a">text</a>') == "text (https://x.test/a)"


def test_an_entity_is_unescaped() -> None:
    assert taken_text("<div>a &amp; b</div>") == "a & b"


def test_a_text_with_no_tag_is_unchanged() -> None:
    assert taken_text("plain text") == "plain text"
