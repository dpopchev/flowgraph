"""The commit of a write of the record: fgraph commits the files the write changed, alone.

Every write shares this one step. With the development on and the mode branch, not the trunk,
the start of a work item also checks its branch out at that commit, in a worktree of its own.
Outside a git work tree a write is left as its files, and so is the write of a record git
ignores, whose start branches at HEAD, and every write of a record whose configuration turns
the commits off. A commit whose files all sit under the record is typed fgraph, in place of the
chore its message holds; the rule is by the files, never by the command. A record a broad rule
ignores by accident, not one a rule names, is warned of after the write (B-0043). The steps of a
landing and of a release are in development.steps.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from flowgraph.development.branch import branch_of
from flowgraph.development.git import GitError
from flowgraph.development.ignore_git import names_itself
from flowgraph.development.steps import NO_LANDING as NO_LANDING
from flowgraph.development.steps import LandingSteps as LandingSteps
from flowgraph.development.steps import ReleaseSteps as ReleaseSteps
from flowgraph.development.work_tree import OpenGit as OpenGit
from flowgraph.development.work_tree import WorkTree as WorkTree
from flowgraph.development.work_tree import open_git as open_git
from flowgraph.item.commands import ToBranch, Written
from flowgraph.record import Config, branched
from flowgraph.store.store import Store
from flowgraph.work_item import work_item_id_text

# Where the branch of a start is checked out when the write of the record made no commit.
HEAD = "HEAD"


@dataclass(frozen=True)
class Said:
    """What fgraph says of a command: its lines on the output, a warning on the error output, and
    `status`, the exit status the command ends with: 0 unless the command answers by it."""

    out: str
    warning: str = ""
    status: int = 0


def kept_in(record: Path, open_git: OpenGit) -> WorkTree | None:
    """The git work tree that keeps the record: None outside one, and None when git ignores it.

    No branch scopes the writes of a record no work tree keeps, and no worktree holds a copy.
    """
    work_tree = open_git(record)
    if work_tree is None or work_tree.ignores(record):
        return None
    return work_tree


def _ignored_warning(work_tree: WorkTree, record: Path, top: Path) -> str:
    """The warning of a record a rule git reads ignores without naming it; empty otherwise."""
    rule = work_tree.ignore_rule(record)
    if rule is None or names_itself(rule, record.resolve(), top):
        return ""
    return (
        f"fgraph: warning: nothing committed: {record} is ignored by git by the rule "
        f"{rule.pattern} of {rule.source}:{rule.line}\n"
    )


def record_subject(message: str, files: Sequence[Path], folder: Path) -> str:
    """The subject typed fgraph when it is a chore and every file sits under the record folder.

    Any other subject, and a commit with a file outside the folder, is returned as given.
    """
    if message.startswith("chore: ") and all(file.is_relative_to(folder) for file in files):
        return "fgraph: " + message.removeprefix("chore: ")
    return message


def commit_written(
    written: Written, store: Store, record: Path, open_git: OpenGit, config: Config
) -> Said:
    """Commit the files the write changed under its message; what fgraph says of the write.

    Outside a git work tree nothing is committed, and only the start of a work item warns, that
    no branch was made. For a record git ignores nothing is committed either, and the branch of
    a start is checked out at HEAD. A write that changed no file makes no commit. With the
    development off or on the trunk the start of a work item is a write as any other: no
    branch, no worktree and no warning. With the commits off in the configuration a write is
    left as that of a record git ignores. With the commits on, a record git ignores by a rule
    that does not name it, as `*`, adds the warning that nothing was committed, to the branch
    line of a start too; a rule that names it, and the commits off, add none. Raises GitError
    naming the git command when git refuses a step: a commit refused puts the files back as they
    were, a worktree refused leaves the start as it is, committed or written.
    """
    to_branch = written.branch if branched(config.development) else None
    work_tree = open_git(record)
    if work_tree is None:
        if to_branch is None:
            return Said(written.out)
        warning = f"fgraph: warning: no branch made: {record} is not inside a git work tree\n"
        return Said(written.out, warning)
    top = work_tree.path.resolve()
    warning = ""
    if not config.git.commit or work_tree.ignores(record):
        at = HEAD
        if config.git.commit:
            warning = _ignored_warning(work_tree, record, top)
    else:
        files = [file.resolve().relative_to(top) for file in store.find_changed_files()]
        if written.also:
            listed = {Path(name) for name in work_tree.uncommitted_files()}
            named = [(record / name).resolve().relative_to(top) for name in written.also]
            files += [file for file in named if file in listed and file not in files]
        if not files:
            return Said(written.out)
        try:
            folder = record.resolve().relative_to(top)
            at = work_tree.commit_files(files, record_subject(written.message, files, folder))
        except GitError:
            store.restore_files()
            raise
        store.forget_files()
    if to_branch is None:
        return Said(written.out, warning)
    return Said(written.out + branch_started(to_branch, work_tree, at), warning)


def branch_started(to_branch: ToBranch, work_tree: WorkTree, at: str = HEAD) -> str:
    """Check the branch of a started work item out at the commit, in a worktree of its own.

    Returns the line that names the branch and its worktree. Raises GitError when git refuses
    the worktree, naming the work item started, at the commit when it is one of the record.
    """
    made = branch_of(to_branch.item, to_branch.slug, work_tree.path.resolve())
    try:
        work_tree.add_worktree(made.name, made.path, at)
    except GitError as error:
        where = "" if at == HEAD else f" at {at[:7]}"
        started = f"{work_item_id_text(to_branch.item)} is started{where}"
        raise GitError(f"{error} -- {started}, its branch is not") from error
    return f"branch {made.name} in {made.path}\n"
