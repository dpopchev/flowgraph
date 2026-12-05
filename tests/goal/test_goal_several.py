"""The /goal line of several Features: each named, each with its own work items, one bound."""

import pytest

from flowgraph.goal.model import Hours, goal_line
from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.parent import parse_feature_id
from flowgraph.record.layers import Parallel

pytestmark = pytest.mark.view

TWO = [
    (parse_feature_id("F-0033"), [parse_work_item_id_of_any_kind("S-0001")]),
    (
        parse_feature_id("F-0037"),
        [parse_work_item_id_of_any_kind("S-0002"), parse_work_item_id_of_any_kind("S-0003")],
    ),
]


def line() -> str:
    return goal_line(TWO, Parallel(3), Hours(8))


def test_the_line_names_both_features_in_the_order_given() -> None:
    assert line().startswith("/goal Develop F-0033 and F-0037 until ")


def test_each_feature_lists_its_own_work_items_under_its_own_show() -> None:
    assert (
        "fgraph show F-0033 lists S-0001 completed and "
        "fgraph show F-0037 lists S-0002 and S-0003 completed, "
    ) in line()


def test_one_bound_of_hours_ends_the_line_of_both() -> None:
    assert line().count("or stop after 8 hours.") == 1
