"""A folder of text files named after a term is a domain of it, with its headings and labels."""

import pytest

from flowgraph.about.domains import homes_of
from flowgraph.about.domains_role import listing_of

pytestmark = pytest.mark.view

CHAPTER = "\\section{Order}\\label{sec:order}\n"
PYTHON = "class Order:\n    id: str\n"


def test_the_outermost_folder_named_after_the_term_is_the_one_domain_with_its_files_read() -> None:
    texts = {
        "handbook/10_order/intro.tex": CHAPTER,
        "handbook/10_order/figures/order/price.tex": "\\label{sec:price}\n",
    }
    found = homes_of("order", texts)
    assert [each.path for each in found] == ["handbook/10_order"]
    home = found[0].homes[0]
    assert (home.path, home.text, home.code) == ("handbook/10_order/", True, False)
    assert (home.headings, home.labels) == (("Order",), ("sec:price", "sec:order"))


def test_a_folder_of_images_alone_is_no_domain() -> None:
    assert homes_of("order", {"handbook/10_order/price.png": ""}) == []


def test_a_text_file_outside_a_folder_named_after_the_term_is_no_home() -> None:
    assert homes_of("order", {"handbook/order.tex": CHAPTER}) == []


def test_a_name_that_starts_with_an_underscore_or_a_dot_is_skipped() -> None:
    texts = {"handbook/10_order/_draft.tex": CHAPTER, "handbook/10_order/.old/a.tex": CHAPTER}
    assert homes_of("order", texts) == []


def test_a_folder_with_text_and_python_is_one_home_that_holds_both_reads() -> None:
    texts = {"lib/order/a.tex": CHAPTER, "lib/order/order.py": PYTHON}
    found = homes_of("order", texts)
    assert [each.path for each in found] == ["lib/order"]
    home = found[0].homes[0]
    assert (home.text, home.code, home.headings, len(home.files)) == (True, True, ("Order",), 1)


def test_a_folder_of_python_alone_holds_no_text() -> None:
    home = homes_of("order", {"lib/order/order.py": PYTHON})[0].homes[0]
    assert (home.text, home.code, home.headings, home.labels) == (False, True, (), ())


def test_a_domain_of_text_alone_is_kept_by_the_role_rule() -> None:
    texts = {
        "handbook/10_order/a.tex": CHAPTER,
        "lib/shop/order.py": PYTHON,
        "lib/shop/other.py": "x = 1\n",
    }
    listed = listing_of("order", texts)
    assert (sorted(each.path for each in listed.domains), listed.role) == (
        ["handbook/10_order", "lib/shop/order.py"],
        None,
    )
