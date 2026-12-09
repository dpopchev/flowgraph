"""The git work tree a record is inside, and open_git, which binds each of its steps to git.

A WorkTree holds the top and every git step fgraph takes there, as callables, so a test hands
one built with the steps it needs alone; open_git is the one place that binds them to git. The
steps of a landing and of a release are in flowgraph.development.steps.
"""

from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from flowgraph.development import (
    before_git,
    commit_git,
    done_git,
    git,
    history_git,
    pull_git,
    tag_git,
    uncommitted_git,
)
from flowgraph.development.branch import MAIN
from flowgraph.development.ignore_git import IgnoreRule, ignore_rule
from flowgraph.development.no_steps import (
    checks_out_nothing,
    holds_no_branch,
    holds_nowhere,
    ignores_nothing,
    keeps_sha,
    knows_no_commit,
    lists_no_change,
    lists_no_subject,
    lists_no_tracked_change,
    merges_nothing,
    names_no_rule,
    touches_no_path,
    tracks_nothing,
)
from flowgraph.development.steps import NO_LANDING, NO_RELEASE, LandingSteps, ReleaseSteps
from flowgraph.development.sync_git import behind_main, holds, merge_branch, uncommitted


@dataclass(frozen=True)
class WorkTree:
    """The git work tree a record is inside: its top and its steps, each bound to it.

    `commit_files` commits the files, relative to the top, alone with a message and returns the
    sha; `short_sha` gives the abbreviation git gives a sha, the sha as it is for none;
    `add_worktree` checks out a new branch at a commit in a new worktree at a path;
    `ignores` is true when a rule git reads names a path, `ignore_rule` gives that rule or None.
    `current_branch` names the branch the
    work tree is on, empty on none; `find_branches` lists the branches matching a pattern;
    `find_worktree` is the worktree of a branch, or None; `find_worktrees` lists every worktree
    of the repository. `changed_files` lists the files a commit changed, as paths from the top, a
    merge commit by what it brought to its first parent, and answers None for a sha git does not
    know. `touched_path` is true when a commit of the history of HEAD changed the file at a path
    from the top, a deleted file too. `uncommitted_files` lists the files changed in the work
    tree and not committed, as paths from the top; `branch_files` the files changed on the branch
    since it left main, committed, as paths from the top (B-0059). `first_parent_subjects` lists
    the sha and subject of each commit of the first-parent history of a commit, oldest first;
    `checked_out_at` checks a commit out detached in a worktree of its own, removed after the
    with (B-0047). `landing` holds the steps only a landing takes, `release` those only a
    release takes. `holds_in` is true when a ref holds a commit, None for a sha git does not
    know; `tracking_ref` names the ref a branch tracks, None for none. Each step raises GitError
    when git refuses it.
    """

    path: Path
    commit_files: Callable[[Sequence[Path], str], str]
    add_worktree: Callable[[str, Path, str], None]
    current_branch: Callable[[], str]
    find_branches: Callable[[str], list[str]]
    find_worktree: Callable[[str], Path | None]
    find_worktrees: Callable[[], list[Path]]
    ignores: Callable[[Path], bool] = ignores_nothing
    changed_files: Callable[[str], list[str] | None] = knows_no_commit
    uncommitted_files: Callable[[], list[str]] = lists_no_change
    branch_files: Callable[[], list[str]] = lists_no_change
    landing: LandingSteps = NO_LANDING
    release: ReleaseSteps = NO_RELEASE
    touched_path: Callable[[str], bool] = touches_no_path
    first_parent_subjects: Callable[[str], list[tuple[str, str]]] = lists_no_subject
    checked_out_at: Callable[[str], AbstractContextManager[Path]] = checks_out_nothing
    ignore_rule: Callable[[Path], IgnoreRule | None] = names_no_rule
    holds_in: Callable[[str, str], bool | None] = holds_nowhere
    tracking_ref: Callable[[str], str | None] = tracks_nothing
    short_sha: Callable[[str], str] = keeps_sha
    tracked_changes: Callable[[], list[str]] = lists_no_tracked_change
    holds_branch: Callable[[str], bool] = holds_no_branch
    merge_branch: Callable[[str, str], list[str]] = merges_nothing


# The git work tree the directory is inside, or None when it is inside none.
OpenGit = Callable[[Path], WorkTree | None]


def open_git(directory: Path) -> WorkTree | None:
    """The git work tree the directory is inside, its steps run by git; None when in none."""
    top = git.work_tree_of(directory)
    if top is None:
        return None
    return WorkTree(
        path=top,
        commit_files=partial(git.commit_files, top),
        add_worktree=partial(git.add_worktree, top),
        current_branch=partial(git.current_branch, top),
        find_branches=partial(git.branches_like, top),
        find_worktree=partial(git.worktree_of_branch, top),
        find_worktrees=partial(git.worktrees, top),
        ignores=partial(git.ignores, top),
        changed_files=partial(git.changed_files, top),
        uncommitted_files=partial(uncommitted_git.uncommitted_files, top),
        branch_files=partial(uncommitted_git.branch_files, top, MAIN),
        landing=LandingSteps(
            merge=partial(git.merge_uncommitted, top),
            abort_merge=partial(git.abort_merge, top),
            commit_merge=partial(git.commit_merge, top),
            commit_squash=partial(git.commit_squash, top),
            can_fast_forward=partial(git.can_fast_forward, top),
            fast_forward=partial(git.fast_forward, top),
            remove_worktree=partial(git.remove_worktree, top),
            delete_branch=partial(git.delete_branch, top),
            delete_unmerged_branch=partial(git.delete_unmerged_branch, top),
            push=partial(git.push, top),
            upstream=partial(git.upstream_of, top),
            publish=partial(pull_git.push_beside, top),
            behind_main=partial(behind_main, top),
        ),
        release=ReleaseSteps(
            find_tags=partial(tag_git.tags_like, top),
            holds_commit=partial(tag_git.holds_commit, top),
            tagged_at=partial(tag_git.tagged_at, top),
            make_tag=partial(tag_git.make_tag, top),
            push_tag=partial(tag_git.push_tag, top),
        ),
        touched_path=partial(history_git.touched_path, top),
        first_parent_subjects=partial(before_git.first_parent_subjects, top),
        checked_out_at=partial(before_git.checked_out_at, top),
        ignore_rule=partial(ignore_rule, top),
        holds_in=partial(done_git.ref_holds, top),
        tracking_ref=partial(done_git.tracking_ref, top),
        short_sha=partial(commit_git.short_sha, top),
        tracked_changes=partial(uncommitted, top),
        holds_branch=partial(holds, top),
        merge_branch=partial(merge_branch, top),
    )
