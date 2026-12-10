"""The guard of S-0257: a started Story is amended between its forms with its deviation.

--rule and --case rewrite its Then as they do in Backlog, the deviation line is kept, and without
one the amend is refused as any amend of started work is; the Given, the When and the Tasks stay.
Run end to end on a record in a temporary directory, through the file adapters.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, runs

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a state", "--when", "an action", "--then", "x"]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
STARTED = (ADD_STORY, ADD_TASK, ["start", "S-0001"])
RULES = ["amend", "S-0001", "--rule", "one rule", "--rule", "another rule"]
CASES = ["amend", "S-0001", "--case", "one in=>one out", "--case", "an in=>an out"]
THEN = ["amend", "S-0001", "--then", "a new state"]
WHY = ["--deviation", "the then is stated in another form"]
SHOW = ["show", "S-0001"]
NEEDED = "fgraph: error: S-0001 is started: amend it with --deviation TEXT, what changes in what"


def shown(cwd: Path, *argvs: list[str]) -> str:
    """The show of S-0001 after the started Story and each of the argvs are run."""
    return runs(cwd, *STARTED, *argvs, SHOW).out


def test_rule_rewrites_the_then_of_a_started_story_to_rules(tmp_path: Path) -> None:
    assert "  rule 1       one rule\n  rule 2       another rule\n" in shown(
        tmp_path, [*RULES, *WHY]
    )


def test_case_rewrites_the_then_of_a_started_story_to_cases(tmp_path: Path) -> None:
    assert "  case 1       one in => one out\n  case 2       an in => an out\n" in shown(
        tmp_path, [*CASES, *WHY]
    )


def test_then_turns_the_rules_of_a_started_story_back_into_one_state(tmp_path: Path) -> None:
    assert "  then         a new state\n" in shown(tmp_path, [*RULES, *WHY], [*THEN, *WHY])


def test_the_deviation_line_is_kept(tmp_path: Path) -> None:
    assert "the then is stated in another form\n" in shown(tmp_path, [*RULES, *WHY])


def test_the_given_and_the_when_stay(tmp_path: Path) -> None:
    assert "  given        a state\n  when         an action\n" in shown(tmp_path, [*CASES, *WHY])


def test_the_tasks_stay(tmp_path: Path) -> None:
    assert "Tasks (1)\n" in shown(tmp_path, [*RULES, *WHY])


@pytest.mark.parametrize("amend", [RULES, CASES], ids=["rule", "case"])
def test_rules_or_cases_without_a_deviation_are_refused(amend: list[str], tmp_path: Path) -> None:
    outcome: Outcome = runs(tmp_path, *STARTED, amend)
    assert (outcome.status, outcome.err.splitlines()[-1].startswith(NEEDED)) == (2, True)
