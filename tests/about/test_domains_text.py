"""The listing of fgraph about TERM --domains, as text and as JSON."""

import json

import pytest

from flowgraph.about.domains import Domain, Home
from flowgraph.about.domains_moves import Action, Actions
from flowgraph.about.domains_role import Role
from flowgraph.about.domains_shape import Match, Shapes
from flowgraph.about.domains_text import FIRST, domains_json, domains_text
from flowgraph.about.model import ModelField, ModelMember, ModelType
from flowgraph.about.modelled import ModelFile

pytestmark = pytest.mark.view

MEANING = "what a customer buys"


def domain(name: str, fields: tuple[str, ...] = ("total",)) -> Domain:
    """A domain src/NAME with the file home order.py and a class Order with those fields."""
    path = f"src/{name}/order.py"
    made = ModelType("Order", (), tuple(ModelField(each, "int") for each in fields))
    return Domain(f"src/{name}", (Home(path, (ModelFile(path, (made,)),)),))


def test_the_text_opens_with_the_term_and_its_meaning_then_a_block_a_domain() -> None:
    text = domains_text("order", MEANING, [domain("billing", ("total", "paid")), domain("ship")])
    assert text == (
        "order\n"
        "  means  what a customer buys\n"
        "  domains (2)\n"
        "    src/billing\n"
        "      home  src/billing/order.py\n"
        "        Order\n"
        "          total: int\n"
        "          paid: int\n"
        "    src/ship\n"
        "      home  src/ship/order.py\n"
        "        Order\n"
        "          total: int\n"
    )


def test_a_class_read_in_a_file_of_a_folder_home_names_that_file() -> None:
    made = ModelType("Order", ("Base",), ())
    home = Home("src/shop/order/", (ModelFile("src/shop/order/lines.py", (made,)),))
    text = domains_text("order", MEANING, [Domain("src/shop/order", (home,))])
    assert "        Order(Base)  src/shop/order/lines.py\n" in text


def test_the_members_of_an_enum_class_are_listed_in_place_of_fields() -> None:
    made = ModelType(
        "Order", ("Enum",), (), (ModelMember("NEW", "'new'"), ModelMember("OLD", None))
    )
    home = Home("src/shop/order.py", (ModelFile("src/shop/order.py", (made,)),))
    text = domains_text("order", MEANING, [Domain("src/shop", (home,))])
    assert text.endswith("          NEW = 'new'\n          OLD\n")


def test_a_home_with_no_class_named_after_the_term_says_so() -> None:
    home = Home("src/shop/order.py", ())
    text = domains_text("order", MEANING, [Domain("src/shop", (home,))])
    assert text.endswith("      home  src/shop/order.py\n        no class named order\n")


def test_past_ten_domains_the_first_ten_are_listed_and_the_rest_folded_to_a_count() -> None:
    names = [f"d{place:02}" for place in range(FIRST + 3)]
    text = domains_text("order", MEANING, [domain(name) for name in names])
    listed = [name for name in names if f"    src/{name}\n" in text]
    assert (listed, text.endswith("    3 more domains\n"), "domains (13)" in text) == (
        names[:FIRST],
        True,
        True,
    )


def test_ten_domains_are_not_folded() -> None:
    text = domains_text("order", MEANING, [domain(f"d{place:02}") for place in range(FIRST)])
    assert "more domains" not in text


def test_a_term_with_no_home_is_one_line_that_says_so() -> None:
    assert domains_text("invoice", MEANING, []) == (
        "no domain of src/ holds a home of the term invoice\n"
    )


def test_the_json_holds_the_count_the_first_ten_domains_and_the_folded_count() -> None:
    document = json.loads(
        domains_json("order", MEANING, [domain(f"d{place:02}") for place in range(FIRST + 2)])
    )
    assert (document["count"], document["folded"], len(document["domains"])) == (12, 2, FIRST)


def test_the_json_of_a_domain_holds_its_path_its_home_and_the_fields_in_order() -> None:
    document = json.loads(domains_json("order", MEANING, [domain("billing", ("total", "paid"))]))
    made = document["domains"][0]["homes"][0]["types"][0]
    assert (
        document["domains"][0]["path"],
        made["name"],
        [one["name"] for one in made["fields"]],
    ) == (
        "src/billing",
        "Order",
        ["total", "paid"],
    )


def bare(name: str, defined: tuple[str, ...]) -> Domain:
    """A domain src/NAME with a file home that holds no class named after the term."""
    return Domain(f"src/{name}", (Home(f"src/{name}/order.py", (), defined),))


def test_a_home_with_no_class_named_after_the_term_says_so_and_lists_the_classes_it_defines() -> (
    None
):
    assert domains_text("order", MEANING, [bare("shipping", ("Label", "Parcel"))]) == (
        "order\n"
        "  means  what a customer buys\n"
        "  domains (1)\n"
        "    src/shipping\n"
        "      home  src/shipping/order.py\n"
        "        no class named order\n"
        "        defines  Label, Parcel\n"
    )


def test_past_ten_defined_classes_the_rest_is_one_line_with_its_count() -> None:
    names = tuple(f"C{place:02}" for place in range(FIRST + 3))
    text = domains_text("order", MEANING, [bare("shipping", names)])
    assert text.endswith(f"        defines  {', '.join(names[:FIRST])}\n        3 more classes\n")


def test_a_home_that_defines_no_class_prints_only_the_line_that_none_is_named_after_the_term() -> (
    None
):
    assert domains_text("order", MEANING, [bare("shipping", ())]).endswith(
        "        no class named order\n"
    )


def test_a_name_read_as_a_role_with_no_domain_listed_is_one_line_that_says_so() -> None:
    assert domains_text("type", MEANING, [], Role(4, 5, 4)) == (
        "type\n"
        "  means  what a customer buys\n"
        "  type is a file in 4 of the 5 packages with no class named after it in any: "
        "read as a role of a package and left out\n"
    )


def test_a_role_with_a_domain_listed_counts_the_others_in_one_line() -> None:
    text = domains_text("order", MEANING, [domain("billing")], Role(4, 5, 3))
    assert text.endswith(
        "    3 more domains hold order as a file with no class named after it:"
        " read as a role of a package and left out\n"
    )


def test_the_json_holds_the_defined_classes_and_the_role() -> None:
    document = json.loads(
        domains_json("order", MEANING, [bare("shipping", ("Label",))], Role(4, 5, 3))
    )
    home = document["domains"][0]["homes"][0]
    assert (home["defined"], home["defined_folded"], document["role"]) == (
        ["Label"],
        0,
        {"held": 4, "packages": 5, "left_out": 3},
    )


def test_a_name_with_two_shapes_has_one_shapes_line_after_the_blocks() -> None:
    shapes = Shapes("Order", (("src/billing",), ("src/ship",)), ())
    text = domains_text("order", MEANING, [domain("billing"), domain("ship")], None, shapes)
    assert text.endswith("  Order has 2 shapes: in src/billing and in src/ship\n")


def test_a_shape_held_under_another_name_is_one_shapes_line_a_match() -> None:
    shapes = Shapes(
        "Order",
        (),
        (
            Match("src/ship", "Order", "src/returns", "Parcel"),
            Match("src/ship", "Order", "src/stock", "Crate"),
        ),
    )
    text = domains_text("order", MEANING, [domain("ship")], None, shapes)
    assert text.endswith(
        "  the shape of Order in src/ship is that of Parcel in src/returns\n"
        "  the shape of Order in src/ship is that of Crate in src/stock\n"
    )


def test_no_shapes_line_is_printed_when_the_domains_agree_and_no_name_shares_it() -> None:
    text = domains_text("order", MEANING, [domain("ship")], None, Shapes("Order", (), ()))
    assert text == domains_text("order", MEANING, [domain("ship")])


def test_past_ten_shapes_lines_the_rest_is_one_line_with_its_count() -> None:
    held = tuple(Match("src/a", "Order", f"src/b{each:02}", f"Other{each}") for each in range(12))
    text = domains_text("order", MEANING, [domain("a")], None, Shapes("Order", (), held))
    assert (
        text.count("the shape of"),
        text.endswith("  2 more shapes held under another name\n"),
    ) == (
        FIRST,
        True,
    )


def test_the_json_holds_the_shapes_the_domains_of_each_and_the_matches() -> None:
    shapes = Shapes(
        "Order", (("src/a",), ("src/b",)), (Match("src/b", "Order", "src/c", "Parcel"),)
    )
    document = json.loads(domains_json("order", MEANING, [domain("a")], None, shapes))
    assert document["shapes"] == {
        "differ": [["src/a"], ["src/b"]],
        "shared": [
            {"domain": "src/b", "name": "Order", "other_domain": "src/c", "other_name": "Parcel"}
        ],
        "shared_folded": 0,
    }


def moves_of(*names: str) -> Actions:
    """The actions of a domain: one move of the Order of the domain to a PackedOrder per name."""
    path = "src/shipping/order.py"
    return Actions(tuple(Action(path, each, ("Order",), ("PackedOrder",)) for each in names), ())


def test_the_block_of_a_domain_lists_its_changes_state_lines_after_its_home() -> None:
    text = domains_text(
        "order", MEANING, [domain("shipping")], None, None, {"src/shipping": moves_of("packed")}
    )
    assert text.endswith(
        "        Order\n"
        "          total: int\n"
        "      changes state\n"
        "        packed  Order -> PackedOrder\n"
    )


def test_a_domain_with_no_changes_state_in_the_actions_given_prints_no_line_of_them() -> None:
    text = domains_text("order", MEANING, [domain("shipping")], None, None, {"src/shipping": None})
    assert "state" not in text


def test_past_ten_domains_the_changes_state_of_the_folded_ones_are_not_printed() -> None:
    domains = [domain(f"d{place:02}") for place in range(11)]
    given = {each.path: moves_of("packed") for each in domains}
    text = domains_text("order", MEANING, domains, None, None, given)
    assert text.count("      changes state\n") == FIRST


def test_the_json_of_a_domain_holds_its_changes_state_actions_and_null_without_a_class() -> None:
    domains = [domain("shipping"), domain("billing")]
    given = {"src/shipping": moves_of("packed"), "src/billing": None}
    document = json.loads(domains_json("order", MEANING, domains, None, None, given))
    assert [
        each["actions"] and each["actions"]["moves"]["actions"] for each in document["domains"]
    ] == [
        [
            {
                "path": "src/shipping/order.py",
                "name": "packed",
                "takes": ["Order"],
                "gives": ["PackedOrder"],
            }
        ],
        None,
    ]
