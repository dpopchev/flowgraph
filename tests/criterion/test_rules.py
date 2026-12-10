"""The form Rules: a Given, a When and two rules or more in place of the one Then."""

from datetime import UTC, datetime

import pytest

from flowgraph.criterion import (
    Criterion,
    CriterionError,
    EmptyPartError,
    Rules,
    RulesError,
    Scenario,
    criterion_parts,
    criterion_rules,
    make_defect,
    make_rules,
    make_scenario,
    not_implemented,
    run_line,
)
from flowgraph.story import make_story_id
from flowgraph.upkeep import make_upkeep_id
from flowgraph.work_item import Amendment, make_work_item
from flowgraph.work_item.amend_criterion import amended_criterion

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
RULES = make_rules("a state", "an action", ["one rule", "another rule"])


def test_rules_hold_the_given_the_when_and_each_rule_in_order() -> None:
    assert make_rules("a state", "an action", ["one rule", "another rule"]) == Rules(
        "a state", "an action", ("one rule", "another rule")
    )


@pytest.mark.parametrize(
    ("given", "when", "part"),
    [(" ", "an action", "given"), ("a state", "", "when")],
    ids=["given", "when"],
)
def test_rules_with_a_blank_given_or_when_are_refused_naming_it(
    given: str, when: str, part: str
) -> None:
    with pytest.raises(EmptyPartError, match=rf"^{part} is empty$"):
        make_rules(given, when, ["one rule", "another rule"])


def test_a_blank_rule_is_refused_naming_its_number() -> None:
    with pytest.raises(EmptyPartError, match=r"^rule 2 is empty$"):
        make_rules("a state", "an action", ["one rule", " \n"])


def test_one_rule_alone_is_refused() -> None:
    with pytest.raises(RulesError, match=r"^a Then stated in rules takes 2 rules or more, not 1$"):
        make_rules("a state", "an action", ["one rule"])


def test_the_warning_of_what_is_not_implemented_names_it() -> None:
    assert not_implemented("a thing") == "[WARN] not implemented yet: a thing"


def test_the_parts_of_rules_are_its_given_and_its_when() -> None:
    assert criterion_parts(RULES) == {"given": "a state", "when": "an action"}


def test_the_rules_of_rules_are_listed_in_order() -> None:
    assert criterion_rules(RULES) == ["one rule", "another rule"]


@pytest.mark.parametrize(
    "criterion",
    [make_scenario("a state", "an action", "another"), make_defect("it fails", "it works")],
    ids=["scenario", "defect"],
)
def test_every_other_form_has_no_rules(criterion: Criterion) -> None:
    assert criterion_rules(criterion) == []


def test_the_run_line_of_rules_is_the_warning_line() -> None:
    assert run_line(RULES) == (
        "[WARN] not implemented yet: the run line of a Then stated in rules\n"
    )


def test_an_amended_given_keeps_the_rules() -> None:
    amended = amended_criterion("S-0001", RULES, Amendment(given="a new state"))
    assert amended == Rules("a new state", "an action", ("one rule", "another rule"))


def test_an_amended_then_turns_rules_back_into_one_state() -> None:
    amended = amended_criterion("S-0001", RULES, Amendment(then="another state"))
    assert amended == Scenario("a state", "an action", "another state")


def test_a_story_takes_rules() -> None:
    item = make_work_item(make_story_id(1), "a title", RULES, "", CREATED)
    assert item.criterion == RULES


def test_an_upkeep_refuses_rules() -> None:
    with pytest.raises(CriterionError, match=r"^an Upkeep states a Given / When / Then, not "):
        make_work_item(make_upkeep_id(1), "a title", RULES, "", CREATED)
