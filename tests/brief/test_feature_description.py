"""The text of the brief for a Feature whose description holds several lines: each later line sits under its first value."""

import pytest

from flowgraph.brief.model import Brief, FeatureBrief
from flowgraph.brief.text import brief_text
from flowgraph.work_item.views import WorkItemDetail

pytestmark = pytest.mark.view

UNDER = " " * 15
DETAIL = WorkItemDetail("S-0002", "a title", "started", "", [], given="a", when="b", then="c")


def test_the_later_lines_of_a_feature_description_sit_at_the_column_of_its_first_value() -> None:
    feature = FeatureBrief("F-0001", "in-progress", "a feature", "d1\nd2", ())
    assert f"  description  d1\n{UNDER}d2\n" in brief_text(Brief(DETAIL, None, None, feature, (), ()))


def test_a_feature_description_of_one_line_is_shown_as_before() -> None:
    feature = FeatureBrief("F-0001", "in-progress", "a feature", "d1", ())
    assert "  description  d1\n" in brief_text(Brief(DETAIL, None, None, feature, (), ()))
