"""The text of fgraph show for a field of several lines: each later line sits under the first."""

import pytest

from flowgraph.feature import FeatureDetail
from flowgraph.status import feature_text, show_text
from flowgraph.work_item import WorkItemDetail

pytestmark = pytest.mark.view

UNDER = " " * 15


def test_the_later_lines_of_observed_expected_and_steps_sit_at_the_column_of_the_first_value() -> (
    None
):
    bug = WorkItemDetail(
        "B-0001",
        "a title",
        "started",
        "",
        [],
        observed="o1\no2",
        expected="e1\ne2",
        steps="s1\ns2",
    )
    assert show_text(bug).splitlines()[2:8] == [
        "  observed     o1",
        f"{UNDER}o2",
        "  expected     e1",
        f"{UNDER}e2",
        "  steps        s1",
        f"{UNDER}s2",
    ]


def test_the_later_lines_of_a_description_of_a_work_item_sit_under_the_first_value() -> None:
    item = WorkItemDetail(
        "S-0001", "a title", "started", "d1\nd2", [], given="a", when="b", then="c"
    )
    assert "  description  d1\n" + UNDER + "d2\n" in show_text(item)


def test_the_later_lines_of_a_description_of_a_feature_sit_under_the_first_value() -> None:
    feature = FeatureDetail("F-0001", "a title", "d1\nd2", ["a criterion"])
    assert "  description  d1\n" + UNDER + "d2\n" in feature_text(feature, [], "backlog")


def test_a_field_of_one_line_is_shown_as_before() -> None:
    bug = WorkItemDetail("B-0001", "a title", "started", "", [], steps="s1")
    assert "  steps        s1\nTasks (0)\n" in show_text(bug)
