"""The criterion of S-0330: fgraph land prints each standing decision that governs a changed file.

Run end to end on the fake of git, tests/functional/fake_git.py; no git process is started. The
decision S-0001#1 governs a path; the Story S-0002 starts, its Task changes the files of the test,
and it lands. The line stands after the run line, as `governed: REF governs PATH, keep it or
replace it: FIRST SENTENCE`.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.command import fgraph as run_fgraph
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import ADD_STORY, DEVELOPMENT, fgraph

pytestmark = pytest.mark.functional

RUN = "run: an action -> another"
SENTENCE = "Keep hello.sh one line."
DECISION = f"{SENTENCE} Why: the shell reads it."


def governed(paths: str, ref: str = "S-0001#1") -> str:
    """The line a landing prints for the decision of the ref, with the paths it names."""
    return f"governed: {ref} governs {paths}, keep it or replace it: {SENTENCE}"


def note(repo: FakeGit, item: str, cwd: Path, *words: str) -> None:
    """Note the line on the item, committed where the folder is."""
    fgraph(["note", item, *words], cwd, repo)
    repo.commit_all(cwd, f"fgraph: note on {item}")


def landing(
    tmp_path: Path,
    governs: str,
    mark: str,
    *changes: str,
    supersedes: bool = False,
    own: str = "",
    also: str = "",
) -> Outcome:
    """Land S-0002, whose commit changes the files named, after S-0001 noted a decision.

    The decision governs the paths (separated by a space) and carries the mark; with supersedes,
    a decision of S-0002 supersedes it before the landing; with own, S-0002 notes a standing
    decision governing that path on itself; with also, S-0001 notes a second standing decision
    governing that path.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(DEVELOPMENT, encoding="utf-8")
    (checkout / "hello.sh").write_text("echo hello\n", encoding="utf-8")
    (checkout / "src").mkdir()
    for each in "oabcdefg":
        (checkout / "src" / f"{each}.sh").write_text("echo old\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: the files before")
    fgraph(ADD_STORY, checkout, repo)
    marks: Sequence[str] = ["--mark", mark] if mark else []
    paths = [word for each in governs.split() for word in ("--governs", each)]
    note(repo, "S-0001", checkout, "--decision", DECISION, *paths, *marks)
    if also:
        mine = ("--decision", DECISION, "--governs", also, "--mark", "standing")
        note(repo, "S-0001", checkout, *mine)
    fgraph(ADD_STORY, checkout, repo)
    task = ["add", "task", "a task title", "--parent", "S-0002", "--output", " and ".join(changes)]
    fgraph([*task, "--check", "make test"], checkout, repo)
    started = fgraph(["start", "S-0002"], checkout, repo).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    fgraph(["start", "T-0001"], worktree, repo)
    if supersedes:
        note(repo, "S-0002", worktree, "--decision", "Drop it.", "--supersedes", "S-0001#1")
    if own:
        mine = ("--decision", DECISION, "--governs", own, "--mark", "standing")
        note(repo, "S-0002", worktree, *mine)
    for name in changes:
        (worktree / name).parent.mkdir(parents=True, exist_ok=True)
        (worktree / name).write_text(f"changed {name}\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of S-0002")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    return fgraph(["land", "S-0002", "--message", "feat: land S-0002"], checkout, repo)


def shown(landed: Outcome) -> list[str]:
    """The lines of the output after the line of the landing."""
    return landed.out.splitlines()[1:]


def test_a_changed_file_a_standing_decision_governs_prints_the_line_after_the_run_line(
    tmp_path: Path,
) -> None:
    landed = landing(tmp_path, "hello.sh", "standing", "hello.sh")
    assert (landed.status, shown(landed)) == (0, [RUN, governed("hello.sh")])


def test_a_decision_the_landed_item_supersedes_is_not_printed(tmp_path: Path) -> None:
    landed = landing(tmp_path, "hello.sh", "standing", "hello.sh", supersedes=True)
    assert (landed.status, shown(landed)) == (0, [RUN])


def test_a_decision_the_landed_item_notes_on_itself_is_not_printed(tmp_path: Path) -> None:
    landed = landing(tmp_path, "src", "standing", "hello.sh", own="hello.sh")
    assert (landed.status, shown(landed)) == (0, [RUN])


def test_a_landing_that_changed_no_governed_file_prints_no_line_and_is_made(
    tmp_path: Path,
) -> None:
    landed = landing(tmp_path, "hello.sh", "standing", "other.txt")
    assert (landed.status, shown(landed)) == (0, [RUN])


def test_a_decision_with_no_standing_mark_is_not_printed(tmp_path: Path) -> None:
    landed = landing(tmp_path, "hello.sh", "", "hello.sh")
    assert (landed.status, shown(landed)) == (0, [RUN])


def test_an_open_line_is_not_printed(tmp_path: Path) -> None:
    landed = landing(tmp_path, "hello.sh", "open", "hello.sh")
    assert (landed.status, shown(landed)) == (0, [RUN])


def test_a_folder_a_decision_governs_prints_once_for_two_files_changed_under_it(
    tmp_path: Path,
) -> None:
    landed = landing(tmp_path, "src", "standing", "src/new.sh", "src/other.sh")
    assert (landed.status, shown(landed)) == (0, [RUN, governed("src")])


def test_pathsnamed_once_for_a_decision_and_a_second_decision_names_its_file(
    tmp_path: Path,
) -> None:
    changes = ("src/a.sh", "src/b.sh", "src/c.sh", "hello.sh")
    landed = landing(tmp_path, "src/a.sh src/b.sh src/c.sh", "standing", *changes, also="hello.sh")
    assert shown(landed) == [
        RUN,
        governed("hello.sh", "S-0001#2"),
        governed("src/a.sh, src/b.sh, src/c.sh"),
    ]


def test_pathsnamed_are_the_first_five_and_the_count_of_the_rest(tmp_path: Path) -> None:
    names = [f"src/{each}.sh" for each in "abcdefg"]
    landed = landing(tmp_path, " ".join(names), "standing", *names)
    assert shown(landed) == [RUN, governed(", ".join(names[:5]) + " and 2 more")]


def test_pathsnamed_are_five_with_no_count(tmp_path: Path) -> None:
    names = [f"src/{each}.sh" for each in "abcde"]
    landed = landing(tmp_path, " ".join(names), "standing", *names)
    assert shown(landed) == [RUN, governed(", ".join(names))]


def test_pathsnamed_a_folder_beside_a_file_is_the_folder_once(tmp_path: Path) -> None:
    landed = landing(tmp_path, "src hello.sh", "standing", "src/a.sh", "src/b.sh", "hello.sh")
    assert shown(landed) == [RUN, governed("src, hello.sh")]


def test_the_landing_is_made_when_a_decision_is_printed(tmp_path: Path) -> None:
    landed = landing(tmp_path, "hello.sh", "standing", "hello.sh")
    assert landed.out.startswith("landed S-0002 at ")


def test_the_help_of_land_says_the_governed_line_comes_after_the_run_lines() -> None:
    helped = run_fgraph(["land", "--help"], Path("/work"), record=False, is_dir=lambda _: False)
    assert "governed: REF governs PATHS, keep it or replace it: FIRST SENTENCE" in " ".join(
        helped.out.split()
    )
