"""A git command run in a work tree, and the refusal of one git exits non-zero on.

Every git step of the development runs through it: those of flowgraph.development.git and those
of a release, in flowgraph.development.tag_git, the read of the configuration, in
flowgraph.development.config_git, and the read of the history of a path, in
flowgraph.development.history_git.
"""

import subprocess
from pathlib import Path


class GitError(Exception):
    """A git command that exited non-zero; the message names the command and its error output."""


class MergeConflictError(GitError):
    """A merge a landing refused on a conflict: the message names the files in conflict."""


# The one line a commit or a tag refused for no identity is, in place of the lines of git (B-0038).
NO_IDENTITY = "git has no identity to commit with: set user.name and user.email"
IDENTITY_COMMANDS = ("commit", "tag")
IDENTITY_VARIABLES = ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT")


def has_identity(work_tree: Path) -> bool:
    """Whether git has both identities, as git var of each says, in the work tree; what a commit
    of the work tree is made under."""
    return all(
        subprocess.run(
            ["git", "var", variable], cwd=work_tree, capture_output=True, text=True
        ).returncode
        == 0
        for variable in IDENTITY_VARIABLES
    )


def run_git(work_tree: Path, *args: str, stdin: str = "") -> str:
    """Adapter: the output of the git command run in the work tree, stripped.

    A byte that is no UTF-8 is kept as a lone surrogate, as os.fsdecode reads a file name, and
    handed back to git as the same byte (B-0214).

    Raises GitError naming the command and its error output when it exits non-zero. A commit or a
    tag that git refuses for no identity raises GitError with the one line NO_IDENTITY instead.
    `stdin` is what git reads on its standard input.
    """
    try:
        done = subprocess.run(
            ["git", "-c", "core.quotePath=false", *args],
            cwd=work_tree,
            check=True,
            capture_output=True,
            text=True,
            errors="surrogateescape",
            input=stdin,
        )
    except subprocess.CalledProcessError as error:
        if args and args[0] in IDENTITY_COMMANDS and not has_identity(work_tree):
            raise GitError(NO_IDENTITY) from error
        command = " ".join(["git", *args])
        raise GitError(f"{command} failed: {error.stderr.strip()}") from error
    return done.stdout.strip()
