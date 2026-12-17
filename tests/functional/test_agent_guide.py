"""The text of docs/guides/working-with-ai-agents.md, read alone; no process starts (S-0353).

The commands of the guide are run by tests/functional/test_guides.py, one test for every guide, and
its links are read by tests/functional/test_page_links.py. What is held here is what those two do
not: the blocks that need an agent session and the sentence above each, the words said where they
first stand, the order of the example, the refusals it shows, what a plain git commit does, and the
line of the README.
"""

import re
from pathlib import Path

import pytest

from tests.functional.page_commands import blocks, commands
from tests.functional.test_readme import pillars, section, sentences_above

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs" / "guides" / "working-with-ai-agents.md"
README = ROOT / "README.md"
FENCE = "```"
ID = re.compile(r"\b[A-Z]-\d{4}\b")
OWN = {"S-0001", "S-0002", "T-0001", "T-0002"}
LINK = "docs/guides/working-with-ai-agents.md"
MCP = "claude mcp add fgraph -- fgraph mcp"
# each word of fgraph and the sentence of the page that says it, which stands before the word does
SAID = {
    "record": "fgraph keeps a record",
    "work item": "a work item is one unit of work",
    "Story": "a Story is the kind",
    "Task": "a Task is one step",
    "check": "a check: a command that must pass",
    "brief": "a brief: what the agent is handed",
    "checkout": "the checkout is the folder",
    "worktree": "in a worktree: a second folder",
    "MCP": "through MCP, the Model Context Protocol",
    "landing": "Landing is the merge",
}


def page() -> str:
    return GUIDE.read_text(encoding="utf-8") if GUIDE.is_file() else ""


def lines() -> list[str]:
    """Each command of the sh blocks, in order."""
    return [c.line for b in blocks(page()) if b.fence == "sh" for c in commands(b.lines)]


def printed(line: str) -> tuple[str, ...]:
    """The lines written under the command that is exactly that line."""
    held = [c for b in blocks(page()) if b.fence == "sh" for c in commands(b.lines)]
    return next(c.printed for c in held if c.line == line)


def at(prefix: str) -> int:
    """The place of the first command that begins with the prefix, or -1."""
    return next((i for i, line in enumerate(lines()) if line.startswith(prefix)), -1)


def above() -> str:
    """The text above the first command, on one line."""
    return " ".join(page().split(f"{FENCE}sh", 1)[0].split())


def when_not() -> str:
    """The section When not to use it, on one line."""
    return " ".join(section(page(), "When not to use it").split())


def test_the_guide_holds_between_25_and_40_commands() -> None:
    assert 25 <= len(lines()) <= 40


def test_the_guide_names_no_id_of_a_work_item_but_those_its_record_makes() -> None:
    assert set(ID.findall(page())) <= OWN


@pytest.mark.parametrize("word", SAID)
def test_each_word_of_fgraph_is_said_before_it_stands_elsewhere(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(rf"\b{word}", text, re.IGNORECASE)
    assert SAID[word] in text and first is not None
    assert text.index(SAID[word]) <= first.start()


def test_two_blocks_need_an_agent_session_a_text_and_a_bash_block() -> None:
    assert [b.fence for b in blocks(page()) if b.fence in ("bash", "text")] == ["text", "bash"]


def test_each_block_fenced_bash_or_text_is_marked_by_the_sentence_above_it() -> None:
    marks = sentences_above(page(), "bash") + sentences_above(page(), "text")
    assert len(marks) == 2
    assert [m for m in marks if "needs an agent session, so a test does not run it" not in m] == []


def test_the_bash_block_adds_the_server_to_an_agent_session() -> None:
    bash = [b.lines for b in blocks(page()) if b.fence == "bash"]
    assert bash == [(MCP,)]


def test_the_prompt_to_paste_is_two_or_three_lines_and_names_the_brief_and_the_check() -> None:
    text = next(b.lines for b in blocks(page()) if b.fence == "text")
    assert (
        2 <= len(text) <= 3
        and "fgraph brief" in " ".join(text)
        and "fgraph complete" in " ".join(text)
    )


def test_the_guide_links_to_agents_for_the_list_of_the_tools_and_does_not_copy_it() -> None:
    assert "(../agents.md)" in page()
    assert [line for line in page().splitlines() if "mcp__fgraph__" in line] == []
    assert [line for line in page().splitlines() if line.startswith("- `")] == []


def test_the_guide_says_fgraph_runs_no_agent_and_refuses_to_commit_rather_than_to_write() -> None:
    text = " ".join(page().split())
    assert "fgraph starts no agent and calls no model" in text
    assert (
        "The agent can write any file. fgraph refuses to commit a file the brief does not name"
        in text
    )


def test_a_plain_git_commit_is_not_stopped_and_fgraph_complete_and_land_catch_it_later() -> None:
    text = when_not()
    assert "a plain `git commit` exits 0" in text
    assert "`fgraph complete` refuses" in text and "`fgraph land` refuses" in text


def test_a_plain_git_commit_that_a_later_commit_mends_is_said_to_stay_in_the_history() -> None:
    assert "stays in the history of the branch" in when_not()


def test_the_problem_and_the_use_come_before_the_first_command() -> None:
    assert "starts each session with no memory" in above()
    assert "changes files nobody asked it to change" in above()
    assert "says it is done when it is not" in above()


def test_the_agent_is_named_on_an_item_by_start_and_by_hand() -> None:
    assert at("fgraph start S-0002 --slug prices --agent claude-b") != -1
    assert "fgraph hand S-0001 --agent claude-a" in lines()


def test_the_session_reads_the_context_then_the_brief_then_the_scope() -> None:
    placed = [at("fgraph context"), at("fgraph brief S-0001"), at("fgraph scope menu.sh")]
    assert placed == sorted(placed) and -1 not in placed


def test_the_scope_refuses_a_file_the_brief_does_not_name_with_exit_1() -> None:
    assert printed("fgraph scope notes.txt")[-1] == "(exit 1)"
    assert printed("fgraph scope menu.sh") == ()


def test_the_commit_is_refused_twice_for_the_check_then_for_a_file_out_of_the_scope() -> None:
    commit = 'fgraph commit T-0001 --message "feat: add menu.sh"'
    refused = [
        c.printed
        for b in blocks(page())
        if b.fence == "sh"
        for c in commands(b.lines)
        if c.line == commit
    ]
    assert [p[-1] for p in refused] == [
        "(exit 2)",
        "(exit 2)",
        "committed T-0001 of S-0001 at <sha>",
    ]
    assert "its check" in refused[0][0] and "does not name notes.txt" in refused[1][0]


def test_the_unnamed_file_is_asked_before_the_commit() -> None:
    assert printed("fgraph brief S-0001 --not-named") == ("notes.txt",)


def test_the_example_ends_with_the_landing_the_run_the_answer_and_what_landed() -> None:
    assert [line.split(" --")[0] for line in lines()[-5:]] == [
        "fgraph land S-0001",
        "sh menu.sh",
        "fgraph verify S-0001",
        "fgraph status",
        "fgraph about menu.sh",
    ]


def test_the_page_leads_to_the_other_guides_that_exist() -> None:
    for name in ("plan-and-deliver.md", "in-sync-with-the-code.md"):
        assert f"]({name})" in page()


def test_the_readme_pillar_of_the_agents_leads_to_the_guide() -> None:
    found = dict(pillars(README.read_text(encoding="utf-8")))
    assert f"]({LINK})" in found["Working with AI agents"]


def test_the_documentation_of_the_readme_lists_the_guide_once() -> None:
    docs = section(README.read_text(encoding="utf-8"), "Documentation")
    assert len([x for x in docs.splitlines() if f"]({LINK})" in x]) == 1


# each word of the page, and the sentence that says it where the word first stands
FIRST = {
    r"\bfgraph complete\b": "`fgraph complete`, which closes a Task at its commit",
    r"\bfgraph land\b": "`fgraph land`, which merges the work of an item into `main`",
    r"\bmain\b": "into `main`, the shared branch",
    r"\bFeature\b": "a Feature (a goal of several work items)",
}


@pytest.mark.parametrize("word", FIRST)
def test_each_word_is_said_where_it_first_stands(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(word, text)
    said = FIRST[word]
    assert first is not None and said in text
    assert text.index(said) <= first.start() < text.index(said) + len(said)
