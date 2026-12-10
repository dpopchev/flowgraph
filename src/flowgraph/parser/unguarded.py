"""The warning of an add of a Task whose brief names only files under the test paths.

Such a Task's check cannot show red at fgraph complete: the red proof takes every file under
development.test_paths from the commit given, so the check passes at the parent of its first work
commit. The brief -- title, expected output and description -- is read as fgraph commit reads it
(path_words, cut at Out of bounds).
"""

from collections.abc import Iterable

from flowgraph.development.named_files import OUT_OF_BOUNDS, path_words

LINE = (
    "fgraph: warning: {task} cannot show red at fgraph complete: its description names only files "
    "under development.test_paths, and the red proof takes every file under development.test_paths "
    "from the commit given; if its check is meant to pass on its first run, remove {task} and "
    "add it again with fgraph add task --guard\n"
)


def named_paths(texts: Iterable[str]) -> list[str]:
    """The words of the texts that look like paths: each holds a slash or a dot, sorted."""
    words = frozenset().union(*(path_words(text.partition(OUT_OF_BOUNDS)[0]) for text in texts))
    return sorted(word for word in words if "/" in word or "." in word)


def under_test_paths(path: str, test_paths: Iterable[str]) -> bool:
    """Whether the path is one of the test paths or lies under a directory of them."""
    return any(path == test or path.startswith(test.rstrip("/") + "/") for test in test_paths)


def unguarded_warning(
    kind: str,
    guard: bool,
    texts: tuple[str, ...],
    enabled: bool,
    test_paths: tuple[str, ...],
    out: str,
) -> str:
    """The warning of an add of a Task, its ID read from the output out, else ""; one line.

    It warns when the development is on, the Task is no guard, and its brief names at least one
    path and every path it names is under a test path. Nothing else warns.
    """
    if not enabled or guard or kind != "task":
        return ""
    paths = named_paths(texts)
    if not paths or not all(under_test_paths(path, test_paths) for path in paths):
        return ""
    for line in out.splitlines():
        if line.startswith("added "):
            task = line.removeprefix("added ").split()[0]
            return LINE.format(task=task)
    return ""
