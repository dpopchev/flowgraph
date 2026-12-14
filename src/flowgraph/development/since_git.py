"""The commits since a time and the files each changed, read from git in one command."""

from datetime import UTC, datetime
from pathlib import Path

from flowgraph.development.git_command import GitError, run_git

# Starts the lines of one commit in the log of `changes_since`.
_MARK = "\x01"


def changes_since(work_tree: Path, since: datetime) -> list[tuple[datetime, list[str]]]:
    """Adapter: the committer time in UTC and the files of each commit of HEAD at or after since.

    One git log on the first-parent history, newest first; a merge answers with what it brought
    to its first parent. A repository with no commit answers an empty list; any other refusal of
    git is GitError.
    """
    try:
        shown = run_git(
            work_tree,
            "log",
            "-m",
            "--first-parent",
            "--name-only",
            f"--since={since.astimezone(UTC).isoformat()}",
            f"--format={_MARK}%ct",
            "-z",
        )
    except GitError as refused:
        if "does not have any commits yet" in str(refused):
            return []
        raise
    found: list[tuple[datetime, list[str]]] = []
    for chunk in shown.split(_MARK)[1:]:
        seconds, _, rest = chunk.partition("\0")
        at = datetime.fromtimestamp(int(seconds), UTC)
        if at >= since:
            found.append((at, [name for name in rest.removeprefix("\n").split("\0") if name]))
    return found
