"""The Python sources many commits changed, read from git in three commands (S-0329, B-0139).

The batch check names the commits git knows, the raw log lists the blobs each of them changed
under src/, and one batch read gives the text of the blobs; the count of commands never grows
with the count of commits.
"""

import subprocess
from collections.abc import Iterable
from pathlib import Path

from flowgraph.development.git_command import GitError, run_git

SOURCE = "src"
# Starts the lines of one commit in the log; a path of git never holds it.
_MARK = "\x01"
_ABSENT = "0" * 40

Sides = tuple[str | None, str | None]


def _known(work_tree: Path, asked: list[str]) -> list[str]:
    """The sha of each asked commit git knows as a commit, once each, in the order asked."""
    checked = run_git(
        work_tree, "cat-file", "--batch-check", stdin="".join(f"{c}^{{commit}}\n" for c in asked)
    ).splitlines()
    return list(
        dict.fromkeys(
            line.split()[0]
            for line in checked
            if len(line.split()) > 1 and line.split()[1] == "commit"
        )
    )


def _changes(work_tree: Path, shas: list[str]) -> dict[str, list[tuple[str, str, str]]]:
    """The Python files under src/ each commit changed, as (path, blob before, blob after), by
    the commits oldest first: by committer time, the order given where the times are equal.

    A merge is read against its first parent; a blob of only zeros is no file on that side.
    """
    shown = run_git(
        work_tree,
        "log",
        "--stdin",
        "--no-walk=unsorted",
        "-m",
        "--first-parent",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "-z",
        f"--format={_MARK}%H %ct",
        "--",
        SOURCE,
        stdin="".join(f"{sha}\n" for sha in shas),
    )
    found: list[tuple[int, str, list[tuple[str, str, str]]]] = []
    for chunk in shown.split(_MARK)[1:]:
        head, _, rest = chunk.partition("\0")
        sha, _, when = head.partition(" ")
        tokens = [token.removeprefix("\n") for token in rest.split("\0") if token.strip("\n")]
        files = [
            (path, meta.split()[2], meta.split()[3])
            for meta, path in zip(tokens[::2], tokens[1::2], strict=False)
            if path.endswith(".py")
        ]
        found.append((int(when), sha, files))
    found.sort(key=lambda each: each[0])
    return {sha: files for _, sha, files in found}


def read_blobs(work_tree: Path, names: list[str]) -> dict[str, str]:
    """Adapter: the text of each blob, in one `git cat-file --batch`, undecodable bytes replaced."""
    if not names:
        return {}
    done = subprocess.run(
        ["git", "cat-file", "--batch"],
        cwd=work_tree,
        capture_output=True,
        input="".join(f"{name}\n" for name in names).encode(),
    )
    if done.returncode != 0:
        error = done.stderr.decode(errors="replace").strip()
        raise GitError(f"git cat-file --batch failed: {error}")
    held, data, at = {}, done.stdout, 0
    for name in names:
        end = data.index(b"\n", at)
        header = data[at:end].decode().split()
        if len(header) == 3:  # `<sha> <type> <size>`, then the text and a newline
            size = int(header[2])
            held[name] = data[end + 1 : end + 1 + size].decode(errors="replace")
            at = end + 1 + size + 1
        else:  # `<sha> missing`
            at = end + 1
    return held


def sources_of(work_tree: Path, commits: Iterable[str]) -> dict[str, Sides]:
    """Adapter: the Python files under src/ the commits changed, each with its text before the
    first commit that touched it and after the last, None where the file is absent on that side.

    The commits are read together in three git commands: a batch check, a raw log, a batch read.
    A commit git does not know is left out, an empty text is no commit, and a file whose text is
    the same before and after is not answered.
    """
    asked = list(dict.fromkeys(commit for commit in commits if commit))
    shas = _known(work_tree, asked) if asked else []
    if not shas:
        return {}
    ends: dict[str, list[str]] = {}
    for files in _changes(work_tree, shas).values():
        for path, before, after in files:
            first = ends.setdefault(path, [before, after])
            first[1] = after
    moved = {path: pair for path, pair in ends.items() if pair[0] != pair[1]}
    texts = read_blobs(
        work_tree,
        sorted({blob for pair in moved.values() for blob in pair if blob != _ABSENT}),
    )
    return {
        path: (
            None if before == _ABSENT else texts.get(before),
            None if after == _ABSENT else texts.get(after),
        )
        for path, (before, after) in moved.items()
    }
