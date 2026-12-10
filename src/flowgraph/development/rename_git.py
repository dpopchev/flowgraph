"""The git read of the renames in the history of HEAD: each old path, with its last new path.

One git log for the whole history, so nothing is stored; git's default threshold for a rename
applies. A repository with no commit has none.
"""

from pathlib import Path

from flowgraph.development.git_command import GitError, run_git

NUL = "\0"


def renamed_paths(work_tree: Path) -> dict[str, str]:
    """Adapter: the path each old path was last renamed to, read from the history of HEAD.

    The log is newest first, so the first rename of an old path is its latest and the only one
    kept. Raises GitError naming the command when git refuses the log.
    """
    try:
        run_git(work_tree, "rev-parse", "--verify", "--quiet", "HEAD")
    except GitError:
        return {}
    shown = run_git(
        work_tree,
        "log",
        "--no-merges",
        "-M",
        "--diff-filter=R",
        "--name-status",
        "-z",
        "--format=",
        "HEAD",
    )
    tokens = [token.strip("\n") for token in shown.split(NUL)]
    renamed: dict[str, str] = {}
    index = 0
    while index < len(tokens):
        if tokens[index].startswith("R"):
            old, new = tokens[index + 1], tokens[index + 2]
            renamed.setdefault(old, new)
            index += 3
        else:
            index += 1
    return renamed
