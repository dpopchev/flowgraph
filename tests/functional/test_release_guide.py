"""The text of docs/guides/teams-and-releases.md, read alone; no process starts (S-0354).

The commands of the guide are run by tests/functional/test_guides.py, one test for every guide, and
its links are read by tests/functional/test_page_links.py. What is held here is what those two do
not: the blocks that need a host and the sentence above each, the one organization of the page, the
remotes of the commands that run, the order of the example, the number of commands, the words said
where they first stand, and the lines of the README.
"""

import re
import shlex
from pathlib import Path

import pytest

from tests.functional.page_commands import blocks, commands
from tests.functional.test_readme import pillars, section, sentences_above

pytestmark = pytest.mark.functional

ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs" / "guides" / "teams-and-releases.md"
README = ROOT / "README.md"
FENCE = "```"
ID = re.compile(r"\b[A-Z]-\d{4}\b")
OWN = {"S-0001", "T-0001", "U-0001", "T-0002"}
LINK = "docs/guides/teams-and-releases.md"
NOT_RUN = "so a test does not run it"
# each word of fgraph and the sentence of the page that says it, which stands before the word does
SAID = {
    "record": "fgraph keeps a record",
    "work item": "a work item: one unit of work",
    "Story": "A Story is the kind",
    "Upkeep": "an Upkeep is the kind",
    "Task": "a Task: one step",
    "check": "a check, a command that must pass",
    "landing": "A landing is the merge",
    "main": "into main, the branch the team shares",
    "tag": "A tag is a name git puts on one commit",
    "version": "A version is the number of a tag",
    "remote": "A remote is a copy of the repository",
    "tracker": "A tracker is the board that a host keeps",
    "worktree": "in a worktree: a second folder",
    "Feature": "A Feature is a goal",
}
# a key of the example of Azure DevOps that README.md lists and the guide does not copy
COPIED = ("tracker.type-", "tracker.state-", "tracker.area", "tracker.iteration", "tracker.tag-")


def page() -> str:
    return GUIDE.read_text(encoding="utf-8") if GUIDE.is_file() else ""


def held(fence: str) -> list[str]:
    """Each command of the blocks of that fence word, in order."""
    return [c.line for b in blocks(page()) if b.fence == fence for c in commands(b.lines)]


def printed(line: str) -> tuple[str, ...]:
    """The lines written under the command that is exactly that line."""
    found = [c for b in blocks(page()) if b.fence == "sh" for c in commands(b.lines)]
    return next(c.printed for c in found if c.line == line)


def at(prefix: str) -> int:
    """The place of the first command of the sh blocks that begins with the prefix, or -1."""
    return next((i for i, line in enumerate(held("sh")) if line.startswith(prefix)), -1)


def above() -> str:
    """The text above the first command, on one line."""
    return " ".join(page().split(f"{FENCE}sh", 1)[0].split())


def is_local(url: str) -> bool:
    """Whether a remote is a folder: a path, with no scheme, no host and no user."""
    return "://" not in url and "@" not in url and ":" not in url


def remotes() -> list[str]:
    """The address of each remote the sh blocks add or clone, and the name each other git command
    names."""
    found: list[str] = []
    for line in held("sh"):
        words = shlex.split(line.split("&&")[0].strip()) if line.startswith("git ") else []
        rest = [w for w in words[2:] if not w.startswith("-")]
        if words[:3] == ["git", "remote", "add"]:
            found.append(rest[2])
        elif words[:2] == ["git", "clone"]:
            found.append(rest[0])
    return found


def named() -> list[str]:
    """The remote that each push, pull or ls-remote of the sh blocks names."""
    found: list[str] = []
    for line in held("sh"):
        words = shlex.split(line.split("|")[0].strip()) if line.startswith("git ") else []
        rest = [w for w in words[2:] if not w.startswith("-")]
        if words[:2] in (["git", "ls-remote"], ["git", "push"], ["git", "pull"]):
            found.append(rest[0])
    return found


def test_the_guide_holds_between_25_and_40_commands() -> None:
    assert 25 <= len(held("sh")) <= 40


def test_the_guide_names_no_id_of_a_work_item_but_those_its_record_makes() -> None:
    assert set(ID.findall(page())) <= OWN


@pytest.mark.parametrize("word", SAID)
def test_each_word_of_fgraph_is_said_before_it_stands_elsewhere(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(rf"\b{word}", text, re.IGNORECASE)
    assert SAID[word] in text and first is not None
    assert text.index(SAID[word]) <= first.start()


def test_the_guide_has_only_sh_blocks_that_run_and_bash_blocks_that_do_not() -> None:
    assert {b.fence for b in blocks(page())} == {"sh", "bash"}


def test_four_blocks_are_not_run_the_watch_the_pull_request_azure_devops_and_a_drift() -> None:
    assert [b.lines[0] for b in blocks(page()) if b.fence == "bash"] == [
        "fgraph watch",
        "fgraph config set delivery.main pull-request",
        "fgraph config set tracker.name azure-devops",
        "fgraph tracker pull",
    ]


def test_each_block_fenced_bash_is_marked_by_the_sentence_above_it() -> None:
    marks = sentences_above(page(), "bash")
    assert len(marks) == 4
    assert [m for m in marks if NOT_RUN not in m] == []


def test_the_blocks_that_need_a_host_say_so_above_them() -> None:
    marks = sentences_above(page(), "bash")[1:]
    assert [m for m in marks if "needs a host" not in m and "needs an Azure DevOps" not in m] == []


def test_no_command_that_runs_names_a_tracker_a_pull_request_or_a_url() -> None:
    runs = " ".join(held("sh"))
    assert not re.search(r"tracker|record push|pull-request|://|@|\bgh\b", runs)


def test_the_remote_of_each_command_that_runs_is_a_folder_beside_the_checkout() -> None:
    found = remotes()
    assert found != [] and [r for r in found if not is_local(r) or not r.startswith(".")] == []


def test_each_push_and_each_listing_of_the_remote_names_origin_alone() -> None:
    assert named() == ["origin", "origin"]


def test_the_first_command_makes_a_new_folder_and_enters_it() -> None:
    assert held("sh")[0] == "mkdir teams-demo && cd teams-demo"


def test_every_organization_and_project_of_the_page_is_the_placeholder() -> None:
    text = page()
    organizations = re.findall(r"tracker\.organization (\S+)", text)
    projects = re.findall(r"tracker\.project (\S+)", text)
    assert (organizations, projects) == (["my-org"], ["my-project"])


def test_the_page_holds_no_address_of_a_host() -> None:
    assert "dev.azure.com" not in page() and "://" not in page()


def test_the_token_is_a_path_in_a_file_outside_the_record_and_the_page_says_so() -> None:
    text = " ".join(page().split())
    assert "fgraph config set tracker.token-file ~/.config/fgraph/azure-token" in text
    assert "it stays in a file outside the record, which holds the path of that file alone" in text


def test_the_guide_links_to_the_readme_for_the_keys_and_does_not_copy_them() -> None:
    assert "(../../README.md#with-azure-devops)" in page()
    assert [key for key in COPIED if key in page()] == []


def test_the_problem_and_the_use_come_before_the_first_command() -> None:
    assert "Nobody can say what is in it, why it has its number, or what is on its way" in above()
    assert "Several people land work on one main" in page().split(f"{FENCE}sh", 1)[0]


def test_the_guide_says_what_makes_a_minor_a_patch_and_a_major() -> None:
    text = " ".join(page().split())
    assert "a minor when a Story or a Bug was completed since the last tag" in text
    assert "a patch when only other work was" in text
    assert "A major is never computed: you name it, as `--version v1.0.0`" in text


def test_the_guide_says_who_may_tag_what_the_approver_does_and_that_a_tag_is_never_moved() -> None:
    text = " ".join(page().split())
    assert "Whoever runs `fgraph release` in the checkout of main may tag" in text
    assert "`delivery.approver` set to `developer`" in text and "`--approved`" in text
    assert "A tag, once pushed, is never moved" in text


def test_the_guide_says_which_host_a_pull_request_works_on() -> None:
    text = " ".join(page().split())
    assert "fgraph opens that pull request on Azure DevOps alone" in text


def test_the_guide_tells_a_reader_on_another_host_what_still_works_for_them() -> None:
    text = " ".join(page().split())
    assert "Those two are of Azure DevOps alone" in text
    kept = "The versions, the tags, the pushes and the record a clone reads work with any git host"
    assert kept in text


def test_the_guide_says_what_fgraph_never_does_to_the_tracker() -> None:
    text = " ".join(page().split())
    assert "never undoes a move of the record" in text
    assert "never rewrites the title or the description of a counterpart once created" in text
    assert "never creates or completes a work item from the tracker" in text


def test_the_release_plan_comes_before_the_tag_and_the_tag_before_its_list_on_the_remote() -> None:
    placed = [at("fgraph release"), at("fgraph release --yes"), at("git ls-remote --tags")]
    assert placed == sorted(placed) and -1 not in placed and len(set(placed)) == 3


def test_the_first_release_is_a_minor_for_a_story_and_the_second_a_patch_for_an_upkeep() -> None:
    plans = [
        c.printed[0]
        for b in blocks(page())
        if b.fence == "sh"
        for c in commands(b.lines)
        if c.line == "fgraph release"
    ]
    assert [p.split(":")[0] for p in plans] == [
        "next v0.1.0 (minor",
        "next v0.1.1 (patch",
    ]


def test_the_tag_is_read_on_the_remote_by_its_name() -> None:
    line = "git ls-remote --tags --refs origin | cut -f2"
    assert printed(line) == ("refs/tags/v0.1.0",)


def test_the_flow_is_shown_and_the_watch_is_not_run() -> None:
    assert "fgraph flow" in held("sh") and "fgraph watch" not in held("sh")


def test_the_second_person_clones_the_remote_and_reads_the_story_with_its_tag() -> None:
    assert held("sh")[-3:] == [
        "git clone -q ../remote.git ../second",
        "cd ../second",
        "fgraph show S-0001",
    ]
    assert "  tagged     yes  v0.1.0" in printed("fgraph show S-0001")


def test_the_readme_pillar_of_the_teams_leads_to_the_guide_and_names_the_team() -> None:
    line = dict(pillars(README.read_text(encoding="utf-8")))["Teams and releases"]
    assert f"]({LINK})" in line and "team" in line.split("): ", 1)[1]


def test_the_documentation_of_the_readme_lists_the_guide_once() -> None:
    docs = section(README.read_text(encoding="utf-8"), "Documentation")
    assert len([x for x in docs.splitlines() if f"]({LINK})" in x]) == 1


# each word of the page, and the sentence that says it where the word first stands
FIRST = {
    r"\bbranch\b": "a branch of its own, a line of commits that git keeps",
    r"\bpull request\b": "by pull request alone, a proposed change that someone reviews",
    r"\bcheckout\b": "no checkout, that is, no folder of files to edit",
    r"\bBug\b": "A Bug is the kind that fixes a behavior that is wrong",
    r"\bcycle times?\b": "cycle times, each the time from a work item's start to its completion",
}


@pytest.mark.parametrize("word", FIRST)
def test_each_word_is_said_where_it_first_stands(word: str) -> None:
    text = " ".join(page().split())
    first = re.search(word, text)
    said = FIRST[word]
    assert first is not None and said in text
    assert text.index(said) <= first.start() < text.index(said) + len(said)
