"""The files many commits changed, read from git in two commands, however many the commits."""

from collections.abc import Iterable
from pathlib import Path

from flowgraph.development.git_command import run_git

# Starts the lines of one commit in the log of `changed_files_of`.
_MARK = "\x01"


def changed_files_of(work_tree: Path, commits: Iterable[str]) -> dict[str, list[str] | None]:
    """Adapter: the files each commit changed, as `changed_files` answers for one, by the commit.

    The commits are read together: one command names those git knows as a commit, one log lists
    their files. A merge answers with what it brought to its first parent; a renamed file is
    listed by both its paths (B-0222). A sha git does not know as a commit answers with None; an
    empty text is no commit and is not answered.
    """
    asked = list(dict.fromkeys(commit for commit in commits if commit))
    if not asked:
        return {}
    checked = run_git(
        work_tree, "cat-file", "--batch-check", stdin="".join(f"{c}^{{commit}}\n" for c in asked)
    ).splitlines()
    whole = {
        commit: line.split()[0]
        for commit, line in zip(asked, checked, strict=True)
        if line.split()[1] == "commit"
    }
    answered: dict[str, list[str] | None] = {commit: None for commit in asked}
    if not whole:
        return answered
    shown = run_git(
        work_tree,
        "log",
        "--stdin",
        "--no-walk=unsorted",
        "-m",
        "--first-parent",
        "--name-only",
        "--no-renames",
        f"--format={_MARK}%H",
        "-z",
        stdin="".join(f"{sha}\n" for sha in dict.fromkeys(whole.values())),
    )
    files: dict[str, list[str]] = {}
    for chunk in shown.split(_MARK)[1:]:
        sha, _, rest = chunk.partition("\0")
        files[sha] = [name for name in rest.removeprefix("\n").split("\0") if name]
    for commit, sha in whole.items():
        answered[commit] = files.get(sha, [])
    return answered
