"""The text of docs/guides/in-sync-with-the-code.md, read alone; no process starts (S-0350).

The commands of the guide are run by tests/functional/test_guides.py, one test for every guide.
"""

import re
from pathlib import Path

import pytest

from tests.functional.page_commands import Command, blocks, commands
from tests.functional.test_readme import PILLARS, pillars, section

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs" / "guides" / "in-sync-with-the-code.md"
FENCE = "```"
ID = re.compile(r"\b[A-Z]-\d{4}\b")
LINK = "(docs/guides/in-sync-with-the-code.md)"


def page() -> str:
    return GUIDE.read_text(encoding="utf-8") if GUIDE.is_file() else ""


def run() -> list[Command]:
    return [c for b in blocks(page()) if b.fence == "sh" for c in commands(b.lines)]


def above() -> str:
    """The text above the first command, on one line."""
    return " ".join(page().split(f"{FENCE}sh", 1)[0].split())


def part(title: str) -> str:
    """The lines of the level two section of that title, on one line."""
    held: list[str] = []
    inside = False
    fenced = False
    for line in page().splitlines():
        if line.startswith(FENCE):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            inside = line[3:].strip() == title
        elif inside:
            held.append(line)
    return " ".join(" ".join(held).split())


def index(line: str, start: int = 0) -> int:
    """The place of the first command at or after start that is that line."""
    found = [i for i, c in enumerate(run()) if c.line == line and i >= start]
    return found[0] if found else -1


def test_the_guide_holds_its_commands_under_the_count_of_the_last_guide() -> None:
    assert 15 <= len(run()) <= 43


def test_the_problem_says_an_agent_that_reads_a_stale_word_writes_the_wrong_code() -> None:
    assert "AI agent" in above() and "wrong code" in above()


def test_the_use_case_tells_of_a_word_with_no_code_behind_it() -> None:
    assert "finds the word and no code for it" in above()


def test_the_page_says_where_a_command_exits_with_another_status_than_0() -> None:
    assert "`# (exit 1)`" in above()


def test_the_guide_says_it_does_not_read_whether_the_meaning_fits_the_code() -> None:
    assert "does not read whether the meaning of a term still fits the code" in above()
    assert "It does not read whether the meaning still fits the code." in part(
        "What fgraph compares"
    )


def test_the_guide_says_what_fgraph_compares_names_of_modules_and_packages_with_terms() -> None:
    assert "names of modules and packages with the names of terms" in part("When not to use it")
    assert "fgraph compares names" in part("What fgraph compares")


def test_the_guide_says_under_when_not_to_use_it_that_types_are_read_from_python_alone() -> None:
    assert "types and fields of Python files alone" in part("When not to use it")


def test_the_guide_defines_the_words_of_the_example_before_its_first_command() -> None:
    held = above()
    assert all(w in held for w in ("record", "term", "module", "package", "gap"))


def test_main_and_branch_are_said_before_the_first_use_of_them() -> None:
    text = page()
    assert text.index("A branch is a line of commits") < text.index("git switch")


def test_a_term_with_no_module_is_listed_then_not_once_the_module_is_added() -> None:
    lines = [c.line for c in run()]
    first = index("fgraph shortfall")
    module = next(
        i for i, line in enumerate(lines) if line.endswith("> src/shop/billing/invoice.py")
    )
    second = index("fgraph shortfall", module)
    assert -1 < first < module < second
    assert run()[first].printed[:2] == (
        "term-no-module (1)",
        "  invoice  a bill sent to a customer",
    )
    assert run()[second].printed[0] == "term-no-module (0)"


def test_the_module_is_a_dataclass_of_three_fields_written_by_printf() -> None:
    written = [c.line for c in run() if c.line.endswith("> src/shop/billing/invoice.py")]
    assert len(written) == 1 and written[0].startswith("printf ")
    assert "@dataclass" in written[0] and written[0].count(": ") == 3


def test_about_of_the_term_prints_its_types_and_their_fields() -> None:
    about = run()[index("fgraph about invoice")]
    assert about.printed[-4:] == (
        "    Invoice  src/shop/billing/invoice.py",
        "      number: int",
        "      total: int",
        "      paid: bool",
    )
    assert "  model (1)" in about.printed


def test_the_branch_adds_code_that_no_term_names_and_since_main_names_that_gap_alone() -> None:
    lines = [c.line for c in run()]
    added = lines.index('fgraph add term shipping --means "getting a parcel to a customer"')
    since = run()[index("fgraph shortfall --since main")]
    assert lines.index("git switch -q -c shipping") < lines.index("mkdir -p src/shop/shipping")
    assert since.printed == ("term-no-module (0)", "package-no-term (1)", "  shipping", "(exit 1)")
    assert lines.index("mkdir -p src/shop/shipping") < lines.index("fgraph shortfall --since main")
    assert lines.index("fgraph shortfall --since main") < added


def test_a_term_closes_the_gap_and_since_main_then_names_none() -> None:
    closed = index(
        "fgraph shortfall --since main",
        index('fgraph add term shipping --means "getting a parcel to a customer"'),
    )
    assert run()[closed].printed == ("no new gap since main",)


def test_the_guide_ends_with_the_gate_of_a_landing_set_to_that_command() -> None:
    lines = [c.line for c in run()]
    assert lines[-2:] == [
        "fgraph config set development.enabled true",
        'fgraph config set development.gate "fgraph shortfall --since main"',
    ]
    assert "`fgraph shortfall --since main` lists the gaps that landing would add" in page()


def test_the_example_is_small_and_in_python() -> None:
    assert all(".py" in c.line for c in run() if c.line.startswith("printf "))


def test_the_guide_names_no_id_of_a_work_item() -> None:
    assert ID.findall(page()) == []


def test_the_guide_links_to_the_commands_it_uses_in_the_reference() -> None:
    held = page()
    for command in ("shortfall", "about", "config"):
        assert f"(../reference.md#fgraph-{command})" in held


def test_the_guide_says_a_module_that_no_term_names_is_not_listed() -> None:
    assert "does not list a single module that no term names" in part("What fgraph compares")


def test_the_pillar_in_sync_with_the_code_says_packages_and_not_modules() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    held = dict(pillars(text))[PILLARS[3]]
    assert "packages that no word names" in held and "modules that no word" not in held


def test_the_readme_pillar_in_sync_with_the_code_links_to_the_guide() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert LINK in dict(pillars(text))[PILLARS[3]]


def test_the_documentation_of_the_readme_lists_the_guide() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert [x for x in section(text, "Documentation").splitlines() if LINK in x] != []


# each word of the page and the sentence that says it where the word first stands, fences included
FIRST = {
    r"\bmodel\b": "prints the model of the term",
    r"\bfields\b": "fields (the named values an invoice holds)",
    r"\bdataclass\b": "a dataclass (a Python class that holds named fields)",
    r"\bwork item\b": "for a work item (one unit of work that the record keeps)",
    r"\bdevelopment\b": "With the development turned on (the setting development.enabled",
}


@pytest.mark.parametrize("word", FIRST)
def test_each_word_is_said_where_it_first_stands(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(word, text)
    said = FIRST[word]
    assert first is not None and said in text
    assert text.index(said) <= first.start() < text.index(said) + len(said)
