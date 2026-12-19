"""The kind of a counterpart no item names and the fgraph add line that raises it, pure."""

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift import Drift, Gone, New
from flowgraph.tracker.new_lines import add_line, gone_text, kind_of, listed_text, new_text

TRACKER = Tracker(
    TrackerName.AZURE_DEVOPS,
    {"feature": "Epic", "story": "Issue", "upkeep": "Issue", "bug": "Issue", "spike": "Issue"},
    {"backlog": "To Do"},
    {"story": "story", "upkeep": "upkeep", "bug": "bug", "spike": "spike"},
    "blocked",
    "Proj",
    None,
)
ALONE = Tracker(
    TrackerName.AZURE_DEVOPS, {"feature": "Epic", "bug": "Bug"}, {}, {}, "blocked", "Proj", None
)


def made(kind: str, name: str = "AB#9", title: str = "Made by hand") -> str:
    """The add line of a new item of that kind with a plain description."""
    return add_line(kind, New(name, title, "Issue", "fgraph", "what it is"))


def test_a_type_of_one_kind_is_that_kind() -> None:
    assert kind_of("Bug", "fgraph", ALONE) == "bug"


def test_a_feature_type_is_the_kind_feature() -> None:
    assert kind_of("Epic", "fgraph", ALONE) == "feature"


@pytest.mark.parametrize("kind", ["story", "upkeep", "bug", "spike"])
def test_a_type_shared_by_four_kinds_is_told_apart_by_its_tag(kind: str) -> None:
    assert kind_of("Issue", f"fgraph; {kind}", TRACKER) == kind


def test_a_shared_type_with_no_kind_tag_is_a_story() -> None:
    assert kind_of("Issue", "fgraph", TRACKER) == "story"


def test_a_shared_type_with_two_kind_tags_is_a_story() -> None:
    assert kind_of("Issue", "fgraph; bug; spike", TRACKER) == "story"


def test_an_unmapped_type_is_no_kind() -> None:
    assert kind_of("Task", "fgraph", TRACKER) is None


def test_the_add_line_of_a_story() -> None:
    assert made("story") == (
        "fgraph add story --given TODO --when TODO --then TODO "
        "--description 'what it is' --external-name 'AB#9' -- 'Made by hand'"
    )


def test_the_add_line_of_an_upkeep() -> None:
    assert made("upkeep").startswith("fgraph add upkeep --given TODO --when TODO --then TODO ")


def test_the_add_line_of_a_bug() -> None:
    assert made("bug").startswith(
        "fgraph add bug --observed TODO --expected TODO --steps TODO --seen-on TODO "
    )


def test_the_add_line_of_a_spike() -> None:
    assert made("spike").startswith("fgraph add spike --hypothesis TODO --description ")


def test_the_add_line_of_a_feature() -> None:
    assert made("feature").startswith("fgraph add feature --criterion TODO --description ")


def spike_with(description: str) -> str:
    """The add line of a new Spike whose counterpart holds that description."""
    return add_line("spike", New("AB#9", "Made by hand", "Issue", "fgraph; spike", description))


def test_a_spike_text_lacking_both_lines_gets_both_words_after_it() -> None:
    assert spike_with("what it is") == (
        "fgraph add spike --hypothesis TODO --description 'what it is\nfalsified by:\nbudget:' "
        "--external-name 'AB#9' -- 'Made by hand'"
    )


def test_a_spike_text_lacking_budget_gets_the_budget_word_alone() -> None:
    assert spike_with("what it is\nfalsified by: one fact") == (
        "fgraph add spike --hypothesis TODO --description "
        "'what it is\nfalsified by: one fact\nbudget:' --external-name 'AB#9' -- 'Made by hand'"
    )


def test_a_spike_text_holding_both_lines_is_printed_as_it_is() -> None:
    assert spike_with("what it is\nfalsified by: x\nbudget: one run") == (
        "fgraph add spike --hypothesis TODO --description "
        "'what it is\nfalsified by: x\nbudget: one run' --external-name 'AB#9' -- 'Made by hand'"
    )


def test_a_story_text_lacking_both_lines_gets_no_line_added() -> None:
    assert add_line("story", New("AB#9", "Made by hand", "Issue", "fgraph", "what it is")) == (
        "fgraph add story --given TODO --when TODO --then TODO "
        "--description 'what it is' --external-name 'AB#9' -- 'Made by hand'"
    )


def test_a_title_with_a_quote_and_a_dash_is_quoted_after_the_double_dash() -> None:
    assert made("story", title="-it's here").endswith(" -- '-it'\"'\"'s here'")


def test_an_html_description_is_its_plain_text_with_its_lines() -> None:
    new = New("AB#9", "T", "Issue", "fgraph", "<div>one &amp; two</div><div>three</div>")
    assert "--description 'one & two\nthree'" in add_line("story", new)


def test_a_new_text_line_is_the_name_new_the_title_and_the_add_line() -> None:
    new = New("AB#9", "Made by hand", "Issue", "fgraph; story", "what it is")
    assert new_text((new,), TRACKER) == f"AB#9\tnew\tMade by hand\t{made('story')}\n"


def test_a_new_item_of_an_unmapped_type_is_a_line_with_no_add_line() -> None:
    assert new_text((New("AB#9", "By hand", "Task", "fgraph", ""),), TRACKER) == (
        "AB#9\tnew\tBy hand\n"
    )


def test_a_drift_is_no_new_line() -> None:
    drift = Drift("S-0001", "AB#7", "title", "a", "b", "Ada", "2026-12-11T10:00:00Z")
    assert new_text((drift,), TRACKER) == ""


def test_a_gone_counterpart_is_no_new_line() -> None:
    assert new_text((Gone("S-0001", "AB#7"),), TRACKER) == ""


def test_a_gone_counterpart_is_one_line_with_its_id_its_name_and_the_word_gone() -> None:
    assert gone_text([Gone("S-0001", "AB#7"), Gone("S-0002", "AB#8")]) == (
        "S-0001\tAB#7\tgone\nS-0002\tAB#8\tgone\n"
    )


def test_a_drift_and_a_new_item_are_no_gone_line() -> None:
    drift = Drift("S-0001", "AB#7", "title", "A", "B", "Ada", "2026-12-11T10:00:00Z")
    assert gone_text([drift, New("AB#9", "Made", "Issue", "fgraph", "")]) == ""


def test_the_gone_are_listed_before_the_new_items() -> None:
    found = [New("AB#9", "Made by hand", "Issue", "fgraph", ""), Gone("S-0001", "AB#7")]
    assert [line.split("\t")[:2] for line in listed_text(found, TRACKER).splitlines()] == [
        ["S-0001", "AB#7"],
        ["AB#9", "new"],
    ]
