"""The git read of the rule that ignores a path, and whether that rule names the record (B-0043).

A record kept untracked on purpose is named by its rule (`.fgraph/`); one a broad rule such as `*`
ignores by accident is not, and a write of it is warned of.
"""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from flowgraph.development.git_command import GitError


@dataclass(frozen=True)
class IgnoreRule:
    """The rule git ignores a path by: its file as git prints it, its line and its pattern."""

    source: str
    line: int
    pattern: str


def ignore_rule(work_tree: Path, path: Path) -> IgnoreRule | None:
    """Adapter: the rule git ignores the path by, tracked or not, or None when none does.

    Read by `git check-ignore -v --no-index`, run in the work tree; a relative path is taken from
    the working directory. Raises GitError naming the command when git cannot tell.
    """
    command = ["git", "check-ignore", "-v", "--no-index", "--", str(path.resolve())]
    done = subprocess.run(command, cwd=work_tree, check=False, capture_output=True, text=True)
    if done.returncode > 1:
        raise GitError(f"{' '.join(command)} failed: {done.stderr.strip()}")
    if done.returncode == 1:
        return None
    rule = done.stdout.split("\t", 1)[0]
    source, line, pattern = rule.split(":", 2)
    return IgnoreRule(source, int(line), pattern)


def names_itself(rule: IgnoreRule, record: Path, top: Path) -> bool:
    """View: whether the rule names the record directory, by its name or its path from the top.

    The pattern is read with one leading and one trailing slash removed; any other rule, as `*`,
    `.*` or `**`, does not name it.
    """
    bare = rule.pattern.removeprefix("/").removesuffix("/")
    names = {record.name}
    if record.is_relative_to(top):
        names.add(record.relative_to(top).as_posix())
    return bare in names
