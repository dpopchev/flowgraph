"""The guide to knowledge and decisions says what a newcomer needs (S-0351).

The page is read as text alone: no process is started. What its commands print is run and checked by
test_guides.py. This file holds the rest of the criterion: the kinds and marks, the decision that
governs a file and is answered by the file and by its brief, the replacement that the live list
leaves out, the file changed to say what the later decision says, the ids of its own record, and
the link of the README to the guide.
"""

import re
from pathlib import Path

import pytest

from tests.functional.page_commands import Command, blocks, commands

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs" / "guides" / "knowledge-and-decisions.md"
README = ROOT / "README.md"
FENCE = "```"
KINDS_SECTION = "The three kinds and the two marks"
KINDS = ["finding", "decision", "deviation"]
MARKS = ["standing", "open"]
ID = re.compile(r"\b[A-Z]-\d{4}\b")
OWN_IDS = {"S-0001", "S-0002", "T-0001"}
PILLAR = "- [Knowledge and decisions](docs/guides/knowledge-and-decisions.md): "
DOCUMENTED = "- [docs/guides/knowledge-and-decisions.md](docs/guides/knowledge-and-decisions.md): "
FILE = "src/bakery/cake.py"


def page() -> str:
    return GUIDE.read_text(encoding="utf-8")


def section(text: str, title: str) -> list[str]:
    """The lines under the level two heading of that title, outside a fenced block."""
    held: list[str] = []
    inside = False
    fenced = False
    for line in text.splitlines():
        if line.startswith(FENCE):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            inside = line[3:].strip() == title
        elif inside:
            held.append(line)
    return held


def bullets(lines: list[str]) -> list[str]:
    """Each bullet of the lines, its continuation lines joined to its first line."""
    found: list[str] = []
    for line in lines:
        if line.startswith("- "):
            found.append(line)
        elif line.startswith("  ") and found:
            found[-1] += " " + line.strip()
    return found


def sh_commands(text: str) -> list[Command]:
    """Each command of the sh blocks of the text, in order, with the lines written under it."""
    return [c for b in blocks(text) if b.fence == "sh" for c in commands(b.lines)]


def printed(text: str, line: str) -> tuple[str, ...]:
    """The lines written under the first command of the page whose line is that line, or none."""
    found = [c.printed for c in sh_commands(text) if c.line == line]
    return found[0] if found else ()


def replaced(text: str) -> str:
    """The ref the first command with --supersedes names, or nothing when none does."""
    for c in sh_commands(text):
        words = c.line.split()
        if "--supersedes" in words:
            return words[words.index("--supersedes") + 1]
    return ""


def lines_of(text: str) -> list[str]:
    """The lines of the commands of the page, in order."""
    return [c.line for c in sh_commands(text)]


def test_the_guide_is_named_after_its_pillar() -> None:
    assert page().startswith("# Knowledge and decisions\n")


def test_the_guide_holds_20_to_40_commands() -> None:
    assert 20 <= len(sh_commands(page())) <= 40


@pytest.mark.parametrize("kind", KINDS)
def test_the_kinds_section_says_each_kind_in_a_sentence_with_an_example(kind: str) -> None:
    lines = bullets(section(page(), KINDS_SECTION))
    assert any(b.startswith(f"- a {kind} ") and '"' in b for b in lines)


@pytest.mark.parametrize("mark", MARKS)
def test_the_kinds_section_says_each_mark_in_a_bullet(mark: str) -> None:
    assert any(b.startswith(f"- {mark}: ") for b in bullets(section(page(), KINDS_SECTION)))


def test_a_decision_is_noted_with_the_file_it_governs_and_the_standing_mark() -> None:
    assert any(
        "--decision" in c.line and f"--governs {FILE}" in c.line and "--mark standing" in c.line
        for c in sh_commands(page())
    )


def test_a_deviation_is_noted_on_the_second_work_item() -> None:
    assert any(c.line.startswith("fgraph note S-0002 --deviation ") for c in sh_commands(page()))


def test_the_file_asked_answers_the_standing_decision() -> None:
    assert any("(standing)" in line for line in printed(page(), f"fgraph about {FILE}"))


def test_the_second_work_item_names_the_file_it_changes() -> None:
    assert any(
        c.line.startswith("fgraph add task") and f"changed: {FILE}" in c.line
        for c in sh_commands(page())
    )


def test_the_brief_of_the_second_work_item_shows_the_decision_before_any_edit() -> None:
    assert any("(standing)" in line for line in printed(page(), "fgraph brief S-0002"))


def test_the_brief_comes_before_the_file_is_changed() -> None:
    held = lines_of(page())
    assert held.index("fgraph brief S-0002") < held.index("printf 'LEAD_DAYS = 1\\n' > " + FILE)


def test_a_later_decision_names_the_first_with_supersedes() -> None:
    assert replaced(page()) != ""


def test_the_file_is_changed_and_committed_after_the_later_decision() -> None:
    held = lines_of(page())
    decided = next(i for i, line in enumerate(held) if "--supersedes" in line)
    assert held[decided + 1 :].count("printf 'LEAD_DAYS = 1\\n' > " + FILE) == 1


def test_the_file_says_two_days_first_and_one_day_last() -> None:
    written = [line for line in lines_of(page()) if line.startswith("printf 'LEAD_DAYS = ")]
    assert [w.split()[3] for w in written] == ["2\\n'", "1\\n'"]


def test_the_live_list_is_printed() -> None:
    assert printed(page(), "fgraph knowledge --live") != ()


def test_the_live_list_leaves_out_the_superseded_line() -> None:
    assert not any(replaced(page()) in line for line in printed(page(), "fgraph knowledge --live"))


def test_the_superseded_line_shown_names_the_later_one() -> None:
    shown = printed(page(), f"fgraph show {replaced(page())}")
    assert any(line.endswith("(superseded by S-0002#2)") for line in shown)


def test_the_page_names_no_id_but_those_of_its_own_record() -> None:
    assert set(ID.findall(page())) <= OWN_IDS


def test_the_features_of_the_readme_link_the_pillar_to_its_guide() -> None:
    lines = section(README.read_text(encoding="utf-8"), "Features")
    assert any(line.startswith(PILLAR) for line in lines)


def test_the_documentation_of_the_readme_lists_the_guide() -> None:
    lines = section(README.read_text(encoding="utf-8"), "Documentation")
    assert [line for line in lines if line.startswith(DOCUMENTED)] != []


# each word of the page, and the sentence that says it where the word first stands
FIRST = {
    r"\bAI agent\b": "an AI agent (a program that works on code for a person)",
    r"\bsupersedes\b": "supersedes it, that is, replaces it",
    r"\blive\b": "a line is live while no later line supersedes it",
}


@pytest.mark.parametrize("word", FIRST)
def test_each_word_is_said_where_it_first_stands(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(word, text)
    said = FIRST[word]
    assert first is not None and said in text
    assert text.index(said) <= first.start() < text.index(said) + len(said)
