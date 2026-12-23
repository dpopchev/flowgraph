"""A git repository of a test, held in memory over real folders: the fake of the port OpenGit.

It keeps to what each step of the port answers or raises, the docstrings of WorkTree in
src/flowgraph/development/work_tree.py and of LandingSteps and ReleaseSteps in
src/flowgraph/development/steps.py, for the steps and the refusals the functional tests on it
reach; a refusal none reaches is left out, so a step the fake does not refuse may be one git
would. A commit is the whole tree it holds, so a step reads or writes plain dicts; a worktree is
a real folder, since the commands read the record of one from its files. What merges and what
conflicts is decided by files, never by lines. An origin, when the test gives one, holds
branches and tags of its own.
"""

import hashlib
import shutil
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from fnmatch import fnmatch
from functools import partial
from pathlib import Path
from typing import Any, NoReturn

from flowgraph.development.commit import OpenGit
from flowgraph.development.git_command import NO_IDENTITY, GitError, MergeConflictError
from flowgraph.development.ignore_git import IgnoreRule
from flowgraph.development.steps import CommitAhead, LandingSteps, ReleaseSteps
from flowgraph.development.work_tree import WorkTree

Tree = Mapping[str, bytes]
ORIGIN = "origin"
# The url of the origin a test gives the repository, unless it gives its own.
ORIGIN_URL = "https://dev.azure.com/org/Proj/_git/project"
TAGGED = datetime(2026, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class Commit:
    """A commit: its sha, its message, the files it holds, its parents, all it comes after."""

    sha: str
    message: str
    tree: Tree
    parents: tuple[str, ...]
    after: frozenset[str]


@dataclass(frozen=True)
class Tag:
    """A tag: the commit it is on, its message (empty for a light tag) and when it was made."""

    sha: str
    message: str
    when: datetime


@dataclass
class Origin:
    """The remote of the repository: its branches and its tags, each at a commit of the fake,
    and its url."""

    heads: dict[str, str] = field(default_factory=dict)
    tags: dict[str, Tag] = field(default_factory=dict)
    url: str = ORIGIN_URL


def differs(before: Tree, now: Tree) -> list[str]:
    """The files that are not the same in the two trees, by name."""
    return sorted(name for name in before.keys() | now if before.get(name) != now.get(name))


def read_tree(top: Path) -> dict[str, bytes]:
    """The files of a folder, as paths from it."""
    files = (file for file in top.rglob("*") if file.is_file())
    return {file.relative_to(top).as_posix(): file.read_bytes() for file in files}


def write_tree(top: Path, before: Tree, now: Tree) -> None:
    """Bring the files of the folder from the one tree to the other; any other file stays."""
    for name in differs(before, now):
        if name not in now:
            (top / name).unlink(missing_ok=True)
            continue
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_bytes(now[name])


def refuses(error: str) -> Callable[..., NoReturn]:
    """A step that refuses whatever it is given, as GitError with that text."""

    def refuse(*args: Any, **kwargs: Any) -> NoReturn:
        raise GitError(error)

    return refuse


ROOT = Commit("", "", {}, (), frozenset())


@dataclass
class FakeGit:
    """The repository: its checkout on main, its commits, branches, worktrees, tags and origin."""

    checkout: Path
    commits: dict[str, Commit] = field(default_factory=lambda: {"": ROOT})
    heads: dict[str, str] = field(default_factory=lambda: {"main": ""})
    worktrees: dict[Path, str] = field(default_factory=dict)
    tags: dict[str, Tag] = field(default_factory=dict)
    origin: Origin | None = None
    tracked: set[str] = field(default_factory=set)
    held: tuple[Tree, Commit] | None = None
    rules: list[IgnoreRule] = field(default_factory=list)
    refusing: bool = False
    refusing_commits: str = ""
    config: dict[str, str] = field(default_factory=dict)
    reads: list[tuple[str, ...]] = field(default_factory=list)
    """The commits each read of the files of commits asked for, one entry per git command."""
    source_reads: list[tuple[str, ...]] = field(default_factory=list[tuple[str, ...]])
    """The commits each read of the Python sources of commits asked for, one entry per read."""
    tree_reads: list[str] = field(default_factory=list[str])
    """The ref each read of the tree of a ref asked for, one entry per read."""
    dates: dict[str, datetime] = field(default_factory=dict)
    """The time of each commit a test dated, by its sha; a commit not dated has none."""
    since_reads: list[datetime] = field(default_factory=list)
    """The time each read of the commits since a time asked for, one entry per git command."""
    locates: list[str] = field(default_factory=list)
    """The name of each ask that locates the record or the work tree: open_git, current_branch,
    ignores, find_branches, find_worktree, find_worktrees; one entry per ask."""
    refused_pushes: set[str] = field(default_factory=set[str])
    """The branches of the origin that refuse every push to them, as a policy of the host does."""
    pushes: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    """Each push asked, refused or not: the branch pushed and the branch of the origin it is to."""

    def __post_init__(self) -> None:
        self.checkout.mkdir(parents=True, exist_ok=True)
        self.worktrees[self.checkout] = "main"

    # -- the repository as a test reads and moves it --------------------------------------

    def head(self, top: Path) -> Commit:
        """The commit the folder is on."""
        return self.commits[self.heads[self.worktrees[top]]]

    def at(self, name: str) -> Commit:
        """The commit of a branch, a tag, HEAD (main), a sha whole or short, each with `^` for its
        first parent; GitError for none."""
        if name.endswith("^"):
            return self.commits[self.at(name[:-1]).parents[0]]
        name = "main" if name == "HEAD" else name.removeprefix("refs/heads/")
        remote = name.removeprefix(f"refs/remotes/{ORIGIN}/")
        if self.origin is not None and remote != name and remote in self.origin.heads:
            return self.commits[self.origin.heads[remote]]
        if name in self.heads:
            return self.commits[self.heads[name]]
        if name.removeprefix("refs/tags/") in self.tags:
            return self.commits[self.tags[name.removeprefix("refs/tags/")].sha]
        found = [commit for sha, commit in self.commits.items() if name and sha.startswith(name)]
        if not found:
            raise GitError(f"git rev-parse {name} failed: unknown revision")
        return found[0]

    def subjects(self, name: str) -> list[tuple[str, str]]:
        """The sha and message of each commit of the first-parent history, oldest first."""
        commit, found = self.at(name), []
        while commit.sha:
            found.insert(0, (commit.sha, commit.message))
            commit = self.commits[commit.parents[0]]
        return found

    def commit(self, top: Path, message: str, tree: Tree, *merged: Commit) -> str:
        """Make the commit of the tree on the branch of the folder, after any merged; its sha."""
        head = self.head(top)
        sha = hashlib.sha1(f"{len(self.commits)} {message}".encode()).hexdigest()
        after = head.after.union({head.sha}, *(commit.after | {commit.sha} for commit in merged))
        parents = (head.sha, *(commit.sha for commit in merged))
        self.commits[sha] = Commit(sha, message, dict(tree), parents, after)
        self.heads[self.worktrees[top]] = sha
        return sha

    def commit_all(self, top: Path, message: str, *names: str) -> str:
        """The commit a developer makes of the files named, as the folder has them, or of every
        file of the folder when none is named; its sha."""
        on_disk = read_tree(top)
        if not names:
            return self.commit(top, message, on_disk)
        kept = {name: held for name, held in self.head(top).tree.items() if name not in names}
        return self.commit(top, message, kept | {n: on_disk[n] for n in names if n in on_disk})

    def dated(self, sha: str, when: datetime) -> str:
        """Give the commit the time `when`; its sha."""
        self.dates[sha] = when
        return sha

    def switch(self, top: Path, branch: str) -> None:
        """Make the branch at the commit the folder is on and check it out there."""
        self.heads[branch] = self.head(top).sha
        self.worktrees[top] = branch

    def tag(self, name: str, revision: str, message: str = "") -> None:
        """Tag the commit, annotated when a message is given."""
        self.tags[name] = Tag(self.at(revision).sha, message, TAGGED)

    def track(self, *branches: str) -> Origin:
        """Give the repository an origin holding each branch where it is here, each tracked."""
        self.origin = self.origin or Origin()
        for branch in branches:
            self.origin.heads[branch] = self.heads[branch]
            self.tracked.add(branch)
        return self.origin

    def find_named(self, directory: Path) -> Path | None:
        """The folder the key fgraph.record names under the top of the work tree the directory is
        inside; None outside a work tree, with no key and for an empty value."""
        inside = [path for path in (directory, *directory.parents) if path in self.worktrees]
        value = self.config.get("fgraph.record", "")
        return inside[0] / value if inside and value else None

    def ignore(self, pattern: str, source: str = ".gitignore", line: int = 1) -> None:
        """Add a rule that ignores each path whose name, or whose path from the top, matches."""
        self.rules.append(IgnoreRule(source, line, pattern))

    def remote(self) -> Origin:
        """The origin of the repository; GitError when it has none."""
        if self.origin is None:
            raise GitError(f"the repository has no remote {ORIGIN}")
        return self.origin

    def merge_on_origin(self, branch: str, message: str) -> str:
        """Merge the branch into main on the origin, as the host of a pull request does; the sha."""
        origin = self.remote()
        ours, theirs = self.commits[origin.heads["main"]], self.commits[origin.heads[branch]]
        tree = self.merged_tree(ours, theirs, branch)
        sha = hashlib.sha1(f"{len(self.commits)} {message}".encode()).hexdigest()
        after = ours.after | theirs.after | {ours.sha, theirs.sha}
        self.commits[sha] = Commit(sha, message, tree, (ours.sha, theirs.sha), after)
        origin.heads["main"] = sha
        return sha

    def squash_on_origin(self, branch: str, message: str) -> str:
        """Squash the branch into main on the origin, as a host does: one commit of main alone
        that holds the work of the branch and none of its commits; the sha."""
        origin = self.remote()
        ours, theirs = self.commits[origin.heads["main"]], self.commits[origin.heads[branch]]
        tree = self.merged_tree(ours, theirs, branch)
        sha = hashlib.sha1(f"{len(self.commits)} {message}".encode()).hexdigest()
        self.commits[sha] = Commit(sha, message, tree, (ours.sha,), ours.after | {ours.sha})
        origin.heads["main"] = sha
        return sha

    def commit_on_origin(self, name: str, content: str, message: str) -> str:
        """Commit the file on main on the origin, as another developer does; the sha."""
        origin = self.remote()
        head = self.commits[origin.heads["main"]]
        tree = {**head.tree, name: content.encode()}
        sha = hashlib.sha1(f"{len(self.commits)} {message}".encode()).hexdigest()
        self.commits[sha] = Commit(sha, message, tree, (head.sha,), head.after | {head.sha})
        origin.heads["main"] = sha
        return sha

    def pull(self, top: Path) -> None:
        """Fast-forward the branch of the folder to where the origin holds it."""
        self.fast_forward(top, self.worktrees[top], self.remote().heads[self.worktrees[top]])

    # -- the steps of the port ---------------------------------------------------------------

    def commit_files(self, top: Path, files: Sequence[Path], message: str) -> str:
        if self.refusing_commits:
            raise GitError(self.refusing_commits)
        on_disk = read_tree(top)
        named = {file.as_posix() for file in files}
        kept = {name: held for name, held in self.head(top).tree.items() if name not in named}
        return self.commit(top, message, kept | {n: on_disk[n] for n in named if n in on_disk})

    def ignore_rule(self, top: Path, path: Path) -> IgnoreRule | None:
        found = None
        if not path.resolve().is_relative_to(top):
            raise GitError(f"git check-ignore failed: {path} is outside the repository")
        relative = path.resolve().relative_to(top)
        for rule in self.rules:
            bare = rule.pattern.strip("/")
            if relative.as_posix() == bare or any(fnmatch(part, bare) for part in relative.parts):
                found = rule
        return found

    @contextmanager
    def checked_out_at(self, revision: str) -> Iterator[Path]:
        """The files of the commit in a folder of their own, gone after the block."""
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "before"
            folder.mkdir()
            write_tree(folder, {}, self.at(revision).tree)
            yield folder

    @contextmanager
    def checked_out_with_tests(
        self, parent: str, commit: str, paths: Sequence[str]
    ) -> Iterator[Path]:
        """The files of the parent, those under the paths taken from the commit alone."""

        def under(name: str) -> bool:
            return any(name.startswith(path) for path in paths)

        before, after = self.at(parent).tree, self.at(commit).tree
        tree = {name: held for name, held in before.items() if not under(name)}
        tree |= {name: held for name, held in after.items() if under(name)}
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "before"
            folder.mkdir()
            write_tree(folder, {}, tree)
            yield folder

    def add_worktree(self, top: Path, branch: str, path: Path, at: str) -> None:
        commit = self.head(top) if at == "HEAD" else self.at(at)
        self.heads[branch] = commit.sha
        self.worktrees[path] = branch
        path.mkdir(parents=True)
        write_tree(path, {}, commit.tree)

    def find_worktree(self, branch: str) -> Path | None:
        self.locates.append("find_worktree")
        return next((path for path, on in self.worktrees.items() if on == branch), None)

    def uncommitted(self, top: Path) -> list[str]:
        held = self.head(top).tree
        return [
            name
            for name in differs(held, read_tree(top))
            if name in held or self.ignore_rule(top, top / name) is None
        ]

    def uncommitted_beside_merge(self, top: Path) -> list[str]:
        """The files of the folder that differ from the merge held, else from HEAD."""
        held = self.held[0] if self.held is not None else self.head(top).tree
        return [
            name
            for name in differs(held, read_tree(top))
            if name in held or self.ignore_rule(top, top / name) is None
        ]

    def changed_files_of(self, shas: Iterable[str]) -> dict[str, list[str] | None]:
        asked = tuple(dict.fromkeys(sha for sha in shas if sha))
        self.reads.append(asked)
        return {sha: self.files_of(sha) for sha in asked}

    def sources_of(self, shas: Iterable[str]) -> dict[str, tuple[str | None, str | None]]:
        """The Python files under src/ the commits changed, each with its text before the first
        commit that touched it and after the last, the commits in the order of the history."""
        asked = tuple(dict.fromkeys(sha for sha in shas if sha))
        self.source_reads.append(asked)
        known: list[Commit] = []
        for sha in asked:
            try:
                known.append(self.at(sha))
            except GitError:
                continue
        ends: dict[str, list[str | None]] = {}
        for commit in sorted(known, key=lambda each: len(each.after)):
            before = self.commits[commit.parents[0]].tree
            for name in differs(before, commit.tree):
                if name.startswith("src/") and name.endswith(".py"):
                    held = ends.setdefault(name, [self.text(before, name), None])
                    held[1] = self.text(commit.tree, name)
        return {name: (was, now) for name, (was, now) in ends.items() if was != now}

    def tree_at(self, ref: str, record: str) -> dict[str, str] | None:
        """Every file under src/ and each term file of the record at the ref, with the text of each
        Python file and term file, an empty one for any other; None for a ref the repository does
        not know."""
        self.tree_reads.append(ref)
        try:
            tree = self.at(ref).tree
        except GitError:
            return None
        terms = f"{record}/terms/"
        return {
            name: held.decode(errors="replace")
            if name.endswith(".py") or name.startswith(terms)
            else ""
            for name, held in sorted(tree.items())
            if name.startswith("src/") or (name.startswith(terms) and name.endswith(".toml"))
        }

    def source_files(self, top: Path, regions: Sequence[str]) -> list[str]:
        """The files under the folders of the regions the folder holds that its commit holds or no
        rule ignores; the empty region is the whole folder."""
        held = self.head(top).tree
        return [
            name
            for name in sorted(read_tree(top))
            if name.startswith(tuple(f"{each}/" if each else "" for each in regions))
            and (name in held or self.ignore_rule(top, top / name) is None)
        ]

    @staticmethod
    def text(tree: Tree, name: str) -> str | None:
        """The text of a file of the tree, undecodable bytes replaced; None for no such file."""
        return tree[name].decode(errors="replace") if name in tree else None

    def changed_files(self, sha: str) -> list[str] | None:
        self.reads.append((sha,))
        return self.files_of(sha)

    def changes_since(self, top: Path, since: datetime) -> list[tuple[datetime, list[str]]]:
        """The time and files of each dated commit of the first-parent history of the folder at
        or after since, newest first."""
        self.since_reads.append(since)
        found, commit = [], self.head(top)
        while commit.sha:
            when = self.dates.get(commit.sha)
            if when is not None and when >= since:
                found.append((when, self.files_of(commit.sha) or []))
            commit = self.commits[commit.parents[0]]
        return sorted(found, key=lambda each: each[0], reverse=True)

    def files_of(self, sha: str) -> list[str] | None:
        try:
            commit = self.at(sha)
        except GitError:
            return None
        return differs(self.commits[commit.parents[0]].tree, commit.tree)

    def touched_path(self, top: Path, path: str) -> bool:
        history = [self.head(top), *(self.commits[sha] for sha in self.head(top).after)]
        return any(
            path in (self.changed_files(commit.sha) or []) for commit in history if commit.sha
        )

    def base(self, one: Commit, other: Commit) -> Commit:
        """The last commit both come after or are."""
        both = (one.after | {one.sha}) & (other.after | {other.sha})
        return max((self.commits[sha] for sha in both), key=lambda commit: len(commit.after))

    def brought(self, ours: Commit, theirs: Commit) -> tuple[list[str], list[str]]:
        """The files theirs brings since their base, and those among them both changed."""
        base = self.base(ours, theirs).tree
        brought = [n for n in differs(base, theirs.tree) if n in differs(ours.tree, theirs.tree)]
        return brought, [name for name in brought if name in differs(base, ours.tree)]

    def merged_tree(self, ours: Commit, theirs: Commit, branch: str) -> dict[str, bytes]:
        """The tree of ours with what theirs brought since their base; MergeConflictError when
        both changed a file."""
        brought, conflicts = self.brought(ours, theirs)
        if conflicts:
            raise MergeConflictError(
                f"main and {branch} conflict in {', '.join(conflicts)}"
                " -- nothing is merged; run fgraph sync in its worktree"
            )
        kept = {name: held for name, held in ours.tree.items() if name not in brought}
        return kept | {name: theirs.tree[name] for name in brought if name in theirs.tree}

    def merge(self, top: Path, branch: str) -> str | None:
        ours, theirs = self.head(top), self.at(branch)
        if self.holds(ours.sha, theirs.sha):
            return ours.sha[:7]
        tree = self.merged_tree(ours, theirs, branch)
        if tree == ours.tree:  # a squash taken up earlier: the branch brings no change
            return ours.sha[:7]
        self.held = (tree, theirs)
        write_tree(top, ours.tree, tree)
        return None

    def abort_merge(self, top: Path) -> None:
        if self.held is not None:
            write_tree(top, self.held[0], self.head(top).tree)
        self.held = None

    def commit_held(self, top: Path, message: str, *, squash: bool) -> str:
        if self.held is None:
            raise GitError("git commit failed: no merge is held")
        tree, theirs = self.held
        sha = self.commit(top, message, tree, *(() if squash else (theirs,)))
        self.held = None
        return sha[:7]

    def holds(self, name: str, sha: str) -> bool:
        return sha == self.at(name).sha or sha in self.at(name).after

    def commits_since(self, top: Path, tag: str) -> int:
        head, held = self.head(top), self.at(f"refs/tags/{tag}")
        return len(({head.sha, *head.after}) - ({held.sha, *held.after}))

    def holds_in(self, ref: str, sha: str) -> bool | None:
        if not any(each.startswith(sha) for each in self.commits if sha):
            return None
        return self.holds(ref, self.at(sha).sha)

    def fast_forward(self, top: Path, branch: str, to: str | None = None) -> str:
        tip = self.at(branch) if to is None else self.commits[to]
        write_tree(top, self.head(top).tree, tip.tree)
        self.heads[self.worktrees[top]] = tip.sha
        return tip.sha[:7]

    def remove_worktree(self, path: Path) -> None:
        shutil.rmtree(path)
        del self.worktrees[path]

    def delete_branch(self, branch: str) -> None:
        del self.heads[branch]

    def behind_main(self, branch: str, inside: Path) -> list[str]:
        base = self.base(self.at("main"), self.at(branch)).tree
        differ = differs(self.at(branch).tree, self.at("main").tree)
        changed = [name for name in differs(base, self.at("main").tree) if name in differ]
        return [name for name in changed if not name.startswith(f"{inside.as_posix()}/")]

    def tracked_changes(self, top: Path) -> list[str]:
        return [name for name in self.uncommitted(top) if name in self.head(top).tree]

    def merge_branch(self, top: Path, branch: str, message: str) -> list[str]:
        ours, theirs = self.head(top), self.at(branch)
        conflicts = self.brought(ours, theirs)[1]
        if conflicts:
            return conflicts
        tree = self.merged_tree(ours, theirs, branch)
        write_tree(top, ours.tree, tree)
        self.commit(top, message, tree, theirs)
        return []

    def short_sha(self, top: Path, revision: str) -> str:
        return (self.head(top) if revision == "HEAD" else self.at(revision)).sha[:7]

    def upstream(self, branch: str) -> tuple[str, str]:
        if branch not in self.tracked:
            raise GitError(f"{branch} tracks no branch of a remote to push to")
        return ORIGIN, f"refs/heads/{branch}"

    def tracking_ref(self, branch: str) -> str | None:
        return f"refs/remotes/{ORIGIN}/{branch}" if branch in self.tracked else None

    def push(self, branch: str, beside: str | None = None) -> str:
        self.upstream(beside or branch)
        self.pushes.append((branch, branch))
        if self.refusing or branch in self.refused_pushes:
            raise GitError(f"git push {ORIGIN} {branch} failed: the remote refused it")
        self.remote().heads[branch] = self.heads[branch]
        return ORIGIN

    def remote_tip(self, branch: str, beside: str) -> str | None:
        self.upstream(beside)
        return self.remote().heads.get(branch)

    def delete_remote(self, branch: str, beside: str, tip: str) -> str:
        """Delete the branch of the origin where it is at tip: stale info when it is gone or moved
        and the refusal of a policy when the origin refuses pushes to it."""
        self.upstream(beside)
        command = f"git push --quiet --force-with-lease=refs/heads/{branch}:{tip} {ORIGIN}"
        if self.remote().heads.get(branch) != tip:
            raise GitError(f"{command} failed: ! [rejected] (stale info)")
        if self.refusing or branch in self.refused_pushes:
            raise GitError(f"{command} failed: ! [remote rejected] (TF402455)")
        del self.remote().heads[branch]
        return ORIGIN

    def push_to(self, branch: str, target: str) -> str:
        """Push the branch to the branch target of the origin, a fast-forward alone."""
        self.upstream(branch)
        self.pushes.append((branch, target))
        command = f"git push --quiet {ORIGIN} refs/heads/{branch}:refs/heads/{target} failed"
        if self.refusing or target in self.refused_pushes:
            raise GitError(f"{command}: the remote refused it")
        there = self.remote().heads.get(target)
        if there is not None and not self.holds(branch, there):
            raise GitError(f"{command}: the push is no fast-forward")
        self.remote().heads[target] = self.heads[branch]
        return ORIGIN

    def ahead(self, branch: str) -> list[CommitAhead]:
        """Each commit of the branch its branch of the origin lacks, newest first; a merge with
        the files it changes from every parent."""
        self.upstream(branch)
        theirs = self.commits[self.remote().heads[branch]]
        ours = self.at(branch)
        lacked = ({ours.sha, *ours.after} - {theirs.sha, *theirs.after}) - {""}
        found = sorted((self.commits[sha] for sha in lacked), key=lambda each: -len(each.after))
        return [
            CommitAhead(each.sha, each.message.splitlines()[0], tuple(self.own_files(each)))
            for each in found
        ]

    def own_files(self, commit: Commit) -> list[str]:
        """The files the commit changes from every parent of it."""
        trees = [self.commits[parent].tree for parent in commit.parents]
        names = set(commit.tree).union(*trees)
        return sorted(n for n in names if all(t.get(n) != commit.tree.get(n) for t in trees))

    def catch_up(self, top: Path, branch: str) -> str:
        self.upstream(branch)
        theirs = self.commits[self.remote().heads[branch]]
        ours = self.head(top)
        if ours.sha == theirs.sha or ours.sha in theirs.after:
            return self.fast_forward(top, branch, theirs.sha)
        if theirs.sha in ours.after:  # already up to date, as git merge says: no commit made
            return ours.sha[:7]
        tree = self.merged_tree(ours, theirs, branch)
        write_tree(top, ours.tree, tree)
        return self.commit(top, f"Merge branch '{branch}' of {ORIGIN}", tree, theirs)[:7]

    def remote_url(self, beside: str) -> str:
        self.upstream(beside)
        return self.remote().url

    def make_tag(self, tag: str, message: str, branch: str) -> str:
        self.tag(tag, branch, message)
        return self.tags[tag].sha[:7]

    def push_tag(self, branch: str, tag: str) -> str:
        origin = self.remote()
        if tag in origin.tags:
            raise GitError(f"git push {ORIGIN} {tag} failed: the remote holds the tag")
        origin.tags[tag] = self.tags[tag]
        return ORIGIN

    def open_git(self, directory: Path) -> WorkTree | None:
        """The OpenGit of the repository: the work tree the directory is inside, or None."""
        self.locates.append("open_git")
        inside = [path for path in (directory, *directory.parents) if path in self.worktrees]
        if not inside:
            return None
        top = inside[0]
        return WorkTree(
            path=top,
            commit_files=partial(self.commit_files, top),
            add_worktree=partial(self.add_worktree, top),
            current_branch=lambda: self.located("current_branch", self.worktrees[top]),
            find_branches=lambda like: self.located(
                "find_branches", sorted(name for name in self.heads if fnmatch(name, like))
            ),
            find_worktree=self.find_worktree,
            find_worktrees=lambda: self.located("find_worktrees", list(self.worktrees)),
            ignores=lambda path: self.located("ignores", self.ignore_rule(top, path) is not None),
            ignore_rule=partial(self.ignore_rule, top),
            checked_out_at=self.checked_out_at,
            checked_out_with_tests=self.checked_out_with_tests,
            changed_files=self.changed_files,
            changed_files_of=self.changed_files_of,
            sources_of=self.sources_of,
            tree_at=self.tree_at,
            source_files=partial(self.source_files, top),
            changes_since=partial(self.changes_since, top),
            uncommitted_files=lambda: self.uncommitted(top),
            uncommitted_beside_merge=lambda: self.uncommitted_beside_merge(top),
            branch_files=lambda: differs(
                self.base(self.at("main"), self.head(top)).tree, self.head(top).tree
            ),
            landing=LandingSteps(
                merge=partial(self.merge, top),
                abort_merge=partial(self.abort_merge, top),
                commit_merge=partial(self.commit_held, top, squash=False),
                commit_squash=partial(self.commit_held, top, squash=True),
                can_fast_forward=lambda branch: self.holds(branch, self.head(top).sha),
                fast_forward=partial(self.fast_forward, top),
                remove_worktree=self.remove_worktree,
                delete_branch=self.delete_branch,
                delete_unmerged_branch=self.delete_branch,
                push=self.push,
                upstream=self.upstream,
                publish=self.push,
                remote_tip=self.remote_tip,
                delete_remote=self.delete_remote,
                behind_main=self.behind_main,
                remote_url=self.remote_url,
                catch_up=partial(self.catch_up, top),
                ahead=self.ahead,
                push_to=self.push_to,
            ),
            release=ReleaseSteps(
                find_tags=lambda like: sorted(name for name in self.tags if fnmatch(name, like)),
                holds_commit=lambda tag, sha: self.holds_in(f"refs/tags/{tag}", sha),
                tagged_at=lambda tag: self.tags[tag].when,
                make_tag=self.make_tag,
                push_tag=self.push_tag,
                commits_since=lambda tag: self.commits_since(top, tag),
                differs_from=lambda folder, sha: differs(self.at(sha).tree, read_tree(folder)),
            ),
            touched_path=partial(self.touched_path, top),
            first_parent_subjects=self.subjects,
            holds_in=self.holds_in,
            tracking_ref=self.tracking_ref,
            short_sha=partial(self.short_sha, top),
            tracked_changes=partial(self.tracked_changes, top),
            holds_branch=lambda branch: self.holds(self.worktrees[top], self.at(branch).sha),
            identity_known=lambda: self.refusing_commits != NO_IDENTITY,
            merge_branch=partial(self.merge_branch, top),
        )

    def located[T](self, ask: str, answer: T) -> T:
        """The answer, after noting the ask in locates."""
        self.locates.append(ask)
        return answer

    def open_git_but(self, **steps: Callable[..., Any]) -> OpenGit:
        """The open_git of the repository with the steps given in place of its own, by field."""

        def open_git(directory: Path) -> WorkTree | None:
            work_tree = self.open_git(directory)
            return None if work_tree is None else replace(work_tree, **steps)

        return open_git
