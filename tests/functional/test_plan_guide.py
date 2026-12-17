"""The text of docs/guides/plan-and-deliver.md, read alone; no process starts (S-0352).

The commands of the guide are run by tests/functional/test_guides.py, one test for every guide, and
its links are read by tests/functional/test_page_links.py. What is held here is what those two do
not: the table of the kinds, the order of the example and the refusals it shows.
"""

import re
from pathlib import Path

import pytest

from tests.functional.page_commands import blocks, commands
from tests.functional.test_readme import pillars, section

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs" / "guides" / "plan-and-deliver.md"
README = ROOT / "README.md"
FENCE = "```"
ID = re.compile(r"\b[A-Z]-\d{4}\b")
KINDS = ["Story", "Upkeep", "Bug", "Spike", "Risk"]
OWN = {"F-0001", "S-0001", "U-0001", "T-0001", "T-0002"}
REFUSED = "(exit 2)"
COMMIT = 'fgraph commit T-0002 --message "refactor: read the prices from prices.txt"'
HEADINGS = ["add", "start", "block", "unblock", "commit", "complete", "land", "verify", "status"]


def page() -> str:
    return GUIDE.read_text(encoding="utf-8") if GUIDE.is_file() else ""


def ran() -> list[tuple[str, tuple[str, ...]]]:
    """Each command of the sh blocks with the lines written under it, in order."""
    return [
        (c.line, c.printed) for b in blocks(page()) if b.fence == "sh" for c in commands(b.lines)
    ]


def lines() -> list[str]:
    return [line for line, _ in ran()]


def at(line: str, start: int = 0) -> int:
    """The place of the first command from `start` that is that line, or -1."""
    return next((i for i in range(start, len(ran())) if lines()[i] == line), -1)


def above() -> str:
    """The text above the first command, on one line."""
    return " ".join(page().split(f"{FENCE}sh", 1)[0].split())


def rows() -> list[list[str]]:
    """The cells of each row of the table above the first command, its head and rule left out."""
    held = [r for r in page().split(f"{FENCE}sh", 1)[0].splitlines() if r.startswith("|")]
    return [[c.strip() for c in r.strip("|").split("|")] for r in held[2:]]


def test_the_table_of_kinds_has_a_row_for_each_of_the_five_above_the_first_command() -> None:
    assert [row[0] for row in rows()] == KINDS


def test_each_row_says_the_work_it_fits_and_an_example_of_the_coffee_bar() -> None:
    assert [row for row in rows() if len(row) != 3 or "" in row] == []


def test_the_guide_says_its_kinds_before_its_first_command() -> None:
    assert "five kinds of work item" in above()


def test_the_guide_stays_near_forty_commands() -> None:
    assert 36 <= len(ran()) <= 45


def test_the_guide_names_no_id_of_a_work_item_but_those_its_record_makes() -> None:
    assert set(ID.findall(page())) <= OWN


def test_the_feature_holds_two_work_items_of_two_kinds() -> None:
    kinds = [line.split()[2] for line in lines() if line.startswith("fgraph add ")]
    assert [k for k in kinds if k in ("story", "upkeep")] == ["story", "upkeep"]


def test_the_story_is_landed_and_verified_before_the_upkeep_is_blocked() -> None:
    placed = [
        at('fgraph land S-0001 --message "feat: menu.sh prints espresso 3"'),
        at('fgraph verify S-0001 --yes "sh menu.sh printed espresso 3"'),
        at(
            'fgraph block U-0001 --reason "the owner has not said which price is right" '
            '--waiting-on "the owner"'
        ),
    ]
    assert placed == sorted(placed) and -1 not in placed


def test_the_upkeep_is_blocked_then_taken_back_then_landed_and_verified() -> None:
    placed = [
        at(
            'fgraph block U-0001 --reason "the owner has not said which price is right" '
            '--waiting-on "the owner"'
        ),
        at("fgraph unblock U-0001"),
        at('fgraph land U-0001 --message "refactor: menu.sh reads prices.txt"'),
        at('fgraph verify U-0001 --yes "sh menu.sh printed espresso 3"'),
    ]
    assert placed == sorted(placed) and -1 not in placed


def test_the_feature_ends_completed_with_both_criteria_met() -> None:
    line, printed = ran()[-1]
    assert line == "fgraph show F-0001"
    assert "  bucket       completed" in printed
    assert "Criteria (2), met 2 of 2" in printed


def test_the_landing_of_the_last_work_item_completes_the_feature() -> None:
    land = at('fgraph land U-0001 --message "refactor: menu.sh reads prices.txt"')
    assert any(p.startswith("completed F-0001 at") for p in ran()[land][1])


def test_a_blocked_work_item_is_shown_waiting_in_the_status() -> None:
    printed = ran()[at("fgraph status")][1]
    assert "  waiting on the owner: the owner has not said which price is right" in printed


def test_a_task_of_a_blocked_work_item_is_refused() -> None:
    printed = ran()[at("fgraph start T-0002")][1]
    assert printed[-1] == REFUSED
    assert "unblock it first" in printed[-2]


def test_the_commit_whose_check_fails_is_refused_and_the_same_command_then_passes() -> None:
    first = at(COMMIT)
    second = at(COMMIT, first + 1)
    assert -1 not in (first, second)
    assert ran()[first][1][-1] == REFUSED
    assert "its check" in ran()[first][1][-2]
    assert "exited with status 1" in ran()[first][1][-2]
    assert ran()[second][1] == ("committed T-0002 of U-0001 at <sha>",)


def test_the_refused_commit_is_before_the_completion_of_its_task() -> None:
    assert (
        at(COMMIT)
        < at(COMMIT, at(COMMIT) + 1)
        < at('fgraph complete T-0002 --commit "$(git rev-parse --short HEAD)"')
    )


def test_the_guide_says_once_that_the_line_of_a_status_is_not_printed() -> None:
    assert above().count("your shell does not print that line") == 1


def test_only_the_refused_commands_carry_a_status_line() -> None:
    assert [line for line, printed in ran() if REFUSED in printed] == [
        "fgraph start T-0002",
        COMMIT,
    ]


@pytest.mark.parametrize("command", HEADINGS)
def test_the_guide_links_the_reference_heading_of_each_command_it_types(command: str) -> None:
    assert f"(../reference.md#fgraph-{command})" in page()


def test_the_readme_pillar_plan_and_deliver_links_to_the_guide() -> None:
    text = README.read_text(encoding="utf-8")
    assert "(docs/guides/plan-and-deliver.md)" in dict(pillars(text))["Plan and deliver"]


def test_the_readme_documentation_lists_the_guide_on_one_line() -> None:
    held = [
        x
        for x in section(README.read_text(encoding="utf-8"), "Documentation").splitlines()
        if x.startswith("- [docs/guides/plan-and-deliver.md](docs/guides/plan-and-deliver.md): ")
    ]
    assert len(held) == 1


# each word of the page and the sentence that says it where the word first stands, fences included
FIRST = {
    r"\bcriteria\b": "the criteria, each what a person sees once the work is done",
    r"\bverify\b": "`fgraph verify`, which keeps the answer to the criterion",
}


@pytest.mark.parametrize("word", FIRST)
def test_each_word_is_said_where_it_first_stands(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(word, text)
    said = FIRST[word]
    assert first is not None and said in text
    assert text.index(said) <= first.start() < text.index(said) + len(said)
