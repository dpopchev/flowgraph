"""The git work tree a record is inside, and open_git, which binds each of its steps to git.

A WorkTree holds the top and every git step fgraph takes there, as callables, so a test hands
one built with the steps it needs alone; open_git is the one place that binds them to git. The
steps of a landing and of a release are in flowgraph.development.steps.
"""

from collections.abc import Callable, Iterable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from pathlib import Path

from flowgraph.development import (
    before_git,
    changed_git,
    commit_git,
    done_git,
    git,
    history_git,
    pull_git,
    record_git,
    rename_git,
    since_git,
    tag_git,
    tree_git,
    types_git,
    uncommitted_git,
)
from flowgraph.development.branch import MAIN
from flowgraph.development.git_command import has_identity
from flowgraph.development.gitignore_git import IgnoreChange, ignore_folder
from flowgraph.development.ignore_git import IgnoreRule, ignore_rule
from flowgraph.development.no_steps import (
    checks_out_no_tests,
    checks_out_nothing,
    holds_no_branch,
    holds_nowhere,
    ignores_no_folder,
    ignores_nothing,
    keeps_sha,
    knows_identity,
    knows_no_changes,
    knows_no_commit,
    knows_no_commits,
    lists_no_change,
    lists_no_region_files,
    lists_no_subject,
    lists_no_tracked_change,
    merges_nothing,
    names_no_rule,
    reads_no_sources,
    reads_no_tree,
    renames_nothing,
    touches_no_path,
    tracks_nothing,
)
from flowgraph.development.steps import NO_LANDING, NO_RELEASE, LandingSteps, ReleaseSteps
from flowgraph.development.sync_git import behind_main, holds, merge_branch, uncommitted


@dataclass(frozen=True)
class WorkTree:
    """The git work tree a record is inside: its top and its steps, each bound to it.

    The docstring after each field is the expectation of the step: its arguments, its answer
    and when it refuses. A refusal is GitError, `<the git command> failed: <its error output>`
    unless a line says another; a commit or tag refused for want of an identity says "git has no
    identity to commit with: set user.name and user.email". A step left out has its default, in
    flowgraph.development.no_steps.
    """

    path: Path
    """path -> the top of this work tree."""
    commit_files: Callable[[Sequence[Path], str], str]
    """commit_files(files, message) -> the whole sha of a commit on this branch holding those
    files alone, a file gone a deletion, else staged or changed stays; files that exist and that
    git lists no change make no commit, and the sha of HEAD (B-0198) | refuses (a hook, no
    identity): no commit, the files unstaged."""
    add_worktree: Callable[[str, Path, str], None]
    """add_worktree(branch, path, commit) -> None: a new branch at the commit (a sha or "HEAD"),
    its folder holding every file of the commit, no untracked one | refuses: the branch or the
    folder is there; nothing made."""
    current_branch: Callable[[], str]
    """current_branch() -> the name of the branch | "" on none (detached)."""
    find_branches: Callable[[str], list[str]]
    """find_branches(pattern) -> the names of the branches matching the glob, by name | []."""
    find_worktree: Callable[[str], Path | None]
    """find_worktree(branch) -> the folder the branch is checked out in | None: in none."""
    find_worktrees: Callable[[], list[Path]]
    """find_worktrees() -> the folder of every worktree, the first checkout first."""
    ignores: Callable[[Path], bool] = ignores_nothing
    """ignores(path) -> True when a rule git reads names the path, tracked or not | False |
    refuses: a path outside the work tree."""
    ignore_folder: Callable[[Path], IgnoreChange | None] = ignores_no_folder
    """ignore_folder(folder) -> None: the .gitignore files of the work tree ignore a file under
    the folder, nothing written | the line of the folder added to the .gitignore of the top, as
    gitignore_git says | refuses: git cannot tell."""
    changed_files: Callable[[str], list[str] | None] = knows_no_commit
    """changed_files(commit) -> the paths from the top the commit changed, a merge by what it
    brought to its first parent | None: git knows no commit of that sha."""
    changed_files_of: Callable[[Iterable[str]], dict[str, list[str] | None]] = knows_no_commits
    """changed_files_of(commits) -> each commit given, an empty text left out, with what
    changed_files answers for it, read from git all at once, however many (B-0139)."""
    sources_of: Callable[[Iterable[str]], dict[str, tuple[str | None, str | None]]] = (
        reads_no_sources
    )
    """sources_of(commits) -> each Python file under src/ the commits changed, with its text before
    the first commit that touched it and after the last, None where it is absent on that side,
    in three git commands however many (S-0329); a commit git does not know is left out."""
    tree_at: Callable[[str, str], dict[str, str] | None] = reads_no_tree
    """tree_at(ref, record) -> every path under src/ and each term file of the record folder at the
    ref, by path from the top, with the text of each Python file and term file and an empty one for
    any other file or link, in three git commands however many (S-0331); None for a ref git does
    not know."""
    source_files: Callable[[Sequence[str]], list[str]] = lists_no_region_files
    """source_files(regions) -> the paths under the folders of the regions from the top, sorted,
    once each, of the files git tracks or could add that the disk holds, in one command."""
    changes_since: Callable[[datetime], list[tuple[datetime, list[str]]]] = knows_no_changes
    """changes_since(since) -> the committer time in UTC and the paths from the top of each commit
    of the history of HEAD committed at or after since, a merge by what it brought to its first
    parent, newest first, read with one git command | [] on a repository with no commit."""
    uncommitted_files: Callable[[], list[str]] = lists_no_change
    """uncommitted_files() -> the paths from the top, sorted, once each: tracked and differing
    from HEAD, and untracked not ignored | refuses: a repository with no commit."""
    uncommitted_beside_merge: Callable[[], list[str]] = lists_no_change
    """uncommitted_beside_merge() -> uncommitted_files, the files a held merge staged left out."""
    branch_files: Callable[[], list[str]] = lists_no_change
    """branch_files() -> the paths the commits of this branch changed since it left main, sorted
    | refuses: there is no branch main (B-0059)."""
    landing: LandingSteps = NO_LANDING
    """landing: the steps only a landing takes."""
    release: ReleaseSteps = NO_RELEASE
    """release: the steps only a release takes."""
    touched_path: Callable[[str], bool] = touches_no_path
    """touched_path(path) -> True when a commit in the history of HEAD changed a file of exactly
    that name, deleted or renamed since too | False: none did, or it is no file (S-0080)."""
    renamed: Callable[[], dict[str, str]] = renames_nothing
    """renamed() -> each old path of a rename in the history of HEAD with the path it was last
    renamed to, read by one git log | {} when git knows none or HEAD has no commit."""
    first_parent_subjects: Callable[[str], list[tuple[str, str]]] = lists_no_subject
    """first_parent_subjects(commit) -> the (whole sha, subject) of each commit of its
    first-parent history, oldest first | refuses: an unknown sha."""
    checked_out_at: Callable[[str], AbstractContextManager[Path]] = checks_out_nothing
    """checked_out_at(revision) -> a context manager: the folder of that commit's files, gone
    after the block, also when it raises | refuses on entry or exit (B-0047)."""
    checked_out_with_tests: Callable[[str, str, Sequence[str]], AbstractContextManager[Path]] = (
        checks_out_no_tests
    )
    """checked_out_with_tests(parent, commit, paths) -> a context manager: the folder of the
    parent's files, those under the paths taken from the commit alone (one it deletes gone, one
    it adds there), gone after the block, also when it raises | refuses on entry or exit."""
    ignore_rule: Callable[[Path], IgnoreRule | None] = names_no_rule
    """ignore_rule(path) -> the IgnoreRule(source, line, pattern) of the last rule that matches
    | None: no rule | refuses as ignores."""
    holds_in: Callable[[str, str], bool | None] = holds_nowhere
    """holds_in(ref, commit) -> True: the ref is the commit or comes after it | False | None: git
    knows no such commit | refuses: no such ref."""
    tracking_ref: Callable[[str], str | None] = tracks_nothing
    """tracking_ref(branch) -> "refs/remotes/<remote>/<branch>" | None: it tracks none."""
    short_sha: Callable[[str], str] = keeps_sha
    """short_sha(commit) -> git's abbreviation of it, "HEAD" the sha this work tree is on |
    refuses: an unknown commit."""
    tracked_changes: Callable[[], list[str]] = lists_no_tracked_change
    """tracked_changes() -> the tracked files changed since HEAD; an untracked one is none."""
    identity_known: Callable[[], bool] = knows_identity
    """identity_known() -> True when git has both identities for a commit of this work tree,
    as git var of each says | False: a commit would be refused for no identity."""
    holds_branch: Callable[[str], bool] = holds_no_branch
    """holds_branch(branch) -> True when HEAD holds every commit of it | False | refuses: no
    such branch."""
    merge_branch: Callable[[str, str], list[str]] = merges_nothing
    """merge_branch(branch, message) -> []: one merge commit, never a fast-forward | the files
    in conflict: nothing merged | refuses with no file in conflict (an untracked file in the
    way)."""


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
        changed_files_of=partial(changed_git.changed_files_of, top),
        sources_of=partial(types_git.sources_of, top),
        tree_at=partial(tree_git.tree_at, top),
        source_files=partial(tree_git.source_files, top),
        changes_since=partial(since_git.changes_since, top),
        uncommitted_files=partial(uncommitted_git.uncommitted_files, top),
        uncommitted_beside_merge=partial(uncommitted_git.uncommitted_beside_merge, top),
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
            remote_tip=partial(pull_git.remote_tip, top),
            delete_remote=partial(pull_git.delete_remote, top),
            behind_main=partial(behind_main, top),
            catch_up=partial(pull_git.catch_up, top),
            remote_url=partial(pull_git.remote_url, top),
            ahead=partial(record_git.ahead, top),
            push_to=partial(record_git.push_to, top),
        ),
        release=ReleaseSteps(
            find_tags=partial(tag_git.tags_like, top),
            holds_commit=partial(tag_git.holds_commit, top),
            tagged_at=partial(tag_git.tagged_at, top),
            make_tag=partial(tag_git.make_tag, top),
            push_tag=partial(tag_git.push_tag, top),
            commits_since=partial(tag_git.commits_since, top),
            differs_from=partial(tag_git.differs_from, top),
        ),
        touched_path=partial(history_git.touched_path, top),
        renamed=partial(rename_git.renamed_paths, top),
        first_parent_subjects=partial(before_git.first_parent_subjects, top),
        checked_out_at=partial(before_git.checked_out_at, top),
        checked_out_with_tests=partial(before_git.checked_out_with_tests, top),
        ignore_rule=partial(ignore_rule, top),
        ignore_folder=partial(ignore_folder, top),
        holds_in=partial(done_git.ref_holds, top),
        tracking_ref=partial(done_git.tracking_ref, top),
        short_sha=partial(commit_git.short_sha, top),
        tracked_changes=partial(uncommitted, top),
        identity_known=partial(has_identity, top),
        holds_branch=partial(holds, top),
        merge_branch=partial(merge_branch, top),
    )
