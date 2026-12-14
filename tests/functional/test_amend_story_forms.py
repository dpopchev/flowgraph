"""The criterion of S-0257: fgraph amend rewrites the Then of a Story in Backlog between its forms.

--invariant rewrites it to invariants, --case to cases and --then turns it back to one state; the
Given and the When stay, and fgraph show prints the form last given. Exactly one of the three is
given, and a Bug, a Spike or a Feature is refused them naming the part. Run end to end on a record
in a temporary directory, through the file adapters.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, runs

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a state", "--when", "an action", "--then", "x"]
ADD_BUG = [
    *("add", "bug", "a bug title", "--observed", "it fails", "--expected", "it works"),
    *("--steps", "fgraph init", "--seen-on", "fgraph 0.37.0"),
]
ADD_SPIKE = [
    "add",
    "spike",
    "a title",
    "--hypothesis",
    "is it so?",
    "--description",
    "falsified by: x\nbudget: one run",
]
ADD_FEATURE = ["add", "feature", "a feature", "--criterion", "one"]
INVARIANTS = [
    *("amend", "S-0001", "--invariant", "one invariant", "--invariant", "another invariant"),
]
CASES = ["amend", "S-0001", "--case", "one in=>one out", "--case", "an in=>an out"]
THEN = ["amend", "S-0001", "--then", "a new state"]
SHOW = ["show", "S-0001"]
SHOWN_INVARIANTS = (
    "  given        a state\n"
    "  when         an action\n"
    "  invariant 1  one invariant\n"
    "  invariant 2  another invariant\n"
)
SHOWN_CASES = (
    "  given        a state\n"
    "  when         an action\n"
    "  case 1       one in => one out\n"
    "  case 2       an in => an out\n"
)
SHOWN_THEN = "  given        a state\n  when         an action\n  then         a new state\n"


def shown(cwd: Path, *argvs: list[str]) -> str:
    """The show of S-0001 after the Story is added and each of the argvs is run."""
    return runs(cwd, ADD_STORY, *argvs, SHOW).out


def refusal(outcome: Outcome) -> tuple[int, str]:
    """The exit status and the last line of the error output of a run."""
    return outcome.status, outcome.err.splitlines()[-1]


def test_invariant_rewrites_the_then_with_the_given_and_the_when_kept(tmp_path: Path) -> None:
    assert SHOWN_INVARIANTS in shown(tmp_path, INVARIANTS)


def test_case_rewrites_the_then_to_cases_with_the_given_and_the_when_kept(tmp_path: Path) -> None:
    assert SHOWN_CASES in shown(tmp_path, CASES)


def test_then_turns_invariants_back_into_one_state(tmp_path: Path) -> None:
    assert SHOWN_THEN in shown(tmp_path, INVARIANTS, THEN)


def test_then_turns_cases_back_into_one_state(tmp_path: Path) -> None:
    assert SHOWN_THEN in shown(tmp_path, CASES, THEN)


def test_invariants_are_rewritten_to_cases(tmp_path: Path) -> None:
    assert SHOWN_CASES in shown(tmp_path, INVARIANTS, CASES)


def test_the_amend_names_the_work_item(tmp_path: Path) -> None:
    assert runs(tmp_path, ADD_STORY, INVARIANTS).out == "amended S-0001\n"


def test_then_beside_invariant_is_refused_with_exit_2(tmp_path: Path) -> None:
    assert runs(tmp_path, ADD_STORY, [*INVARIANTS, "--then", "x"]).status == 2


def test_invariant_beside_case_is_refused_with_exit_2(tmp_path: Path) -> None:
    assert runs(tmp_path, ADD_STORY, [*INVARIANTS, "--case", "a=>b"]).status == 2


def test_one_invariant_is_refused(tmp_path: Path) -> None:
    amend = ["amend", "S-0001", "--invariant", "alone"]
    assert runs(tmp_path, ADD_STORY, amend).status == 2


def test_one_case_is_refused(tmp_path: Path) -> None:
    amend = ["amend", "S-0001", "--case", "a=>b"]
    assert runs(tmp_path, ADD_STORY, amend).status == 2


@pytest.mark.parametrize(
    ("add", "item", "option", "kind"),
    [
        (ADD_BUG, "B-0001", "--invariant", "invariants"),
        (ADD_BUG, "B-0001", "--case", "cases"),
        (ADD_SPIKE, "Q-0001", "--invariant", "invariants"),
        (ADD_FEATURE, "F-0001", "--case", "cases"),
    ],
    ids=["bug-invariant", "bug-case", "spike-invariant", "feature-case"],
)
def test_invariants_or_cases_of_another_kind_are_refused_naming_the_part(
    add: list[str], item: str, option: str, kind: str, tmp_path: Path
) -> None:
    two = [
        option,
        "a=>b" if option == "--case" else "a",
        option,
        "c=>d" if kind == "cases" else "c",
    ]
    outcome = runs(tmp_path, add, ["amend", item, *two])
    assert (outcome.status, f"has no {kind}" in outcome.err) == (2, True)


def test_the_refusal_of_the_other_forms_names_given_when_or_then_as_before(tmp_path: Path) -> None:
    amend = ["amend", "B-0001", "--then", "x"]
    assert refusal(runs(tmp_path, ADD_BUG, amend)) == (
        2,
        "fgraph: error: B-0001 has no given, when or then: it states what is observed and"
        " expected, its steps and what it was seen on",
    )
