"""The git steps of a record-pull-request: the commits main holds beyond its remote, and main
pushed to a branch of that remote."""

from pathlib import Path

from flowgraph.development.git import upstream_of
from flowgraph.development.git_command import run_git
from flowgraph.development.steps import CommitAhead

# What opens each commit git log lists, and what parts its sha from its subject.
_START = "\x1e"
_PART = "\x1f"


def _commit_ahead(block: str) -> CommitAhead:
    """The commit one block of the log holds: its line of sha and subject, then its files."""
    head, _, names = block.partition("\n")
    sha, _, subject = head.partition(_PART)
    return CommitAhead(sha, subject, tuple(name for name in names.splitlines() if name))


def ahead(work_tree: Path, branch: str) -> list[CommitAhead]:
    """Adapter: each commit the branch holds that the branch it tracks lacks, newest first.

    Fetches that branch first. A commit with one parent lists the files it changes from it, a
    merge those it changes from every parent (`git log -c`), so a merge that only joins two
    lines lists none. Raises GitError when the branch tracks none, and naming the command when
    git refuses the fetch.
    """
    remote, ref = upstream_of(work_tree, branch)
    run_git(work_tree, "fetch", "--quiet", remote, ref)
    listed = run_git(
        work_tree,
        "-c",
        "core.quotePath=false",
        "log",
        "-c",
        "--name-only",
        f"--format={_START}%H{_PART}%s",
        f"FETCH_HEAD..refs/heads/{branch}",
    )
    return [_commit_ahead(block.strip("\n")) for block in listed.split(_START) if block.strip()]


def push_to(work_tree: Path, branch: str, target: str) -> str:
    """Adapter: push the branch to the branch `target` of the remote it tracks; that remote.

    Makes no local branch and sets no upstream. Raises GitError when the branch tracks none, and
    naming the command when git refuses the push, as one that is no fast-forward.
    """
    remote, _ = upstream_of(work_tree, branch)
    run_git(work_tree, "push", "--quiet", remote, f"refs/heads/{branch}:refs/heads/{target}")
    return remote
