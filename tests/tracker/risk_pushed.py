"""A record with Risks, mapped to the fake tracker: the setup the tests of S-0324 share.

The record holds a Term, a Feature, a Story under it, a Risk under the Feature that depends on the
Story and is about the Term, a Bug filed during that Risk, and a Risk that stands alone. No git and
no socket is used (tests/tracker/pushed.py).
"""

from pathlib import Path

from tests.tracker.pushed import CRITERION, MAPPING, FakeTracker, run, token_line

RISK_KEYS = '"type-risk" = "Issue"\n"tag-risk" = "risk"\n'
SETUP = (
    ["add", "term", "ci", "--means", "continuous integration"],
    ["add", "feature", "A feature", "--criterion", "a criterion"],
    ["add", "story", "A story", "--parent", "F-0001", "--realizes", "1", *CRITERION],
    [
        *("add", "risk", "The push is refused", "--trigger", "land exits 1"),
        *("--impact", "main drifts", "--response", "read the exit", "--parent", "F-0001"),
        *("--depends-on", "S-0001", "--about", "ci", "--description", "a free text"),
    ],
    [
        *("add", "bug", "A bug", "--observed", "it fails", "--expected", "it runs"),
        *("--steps", "run it", "--seen-on", "0.1.0", "--filed-during", "R-0001"),
    ],
    ["add", "risk", "A standalone event", "--trigger", "t", "--impact", "i"],
)


def recorded(cwd: Path, keys: str = RISK_KEYS) -> FakeTracker:
    """The record above in cwd with the mapping of the tracker and the keys of the Risk given.

    Returns the fake tracker it is run with; it has created nothing yet.
    """
    tracker = FakeTracker()
    for argv in SETUP:
        run(argv, cwd, tracker)
    (cwd / ".fgraph" / "config.toml").write_text(MAPPING + keys + token_line(cwd), encoding="utf-8")
    return tracker
