"""A record pushed to a fake tracker: a Feature, a started Story under it and a removed Bug.

The fake of the port of the tracker records each counterpart it is asked to create and names
them AB#1, AB#2 and on, in the order they come; no socket is opened.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from flowgraph.cli import read_config
from flowgraph.tracker.port import Counterpart, CreateCounterpart, ExternalName, TrackerAccess
from tests.functional.command import Outcome, fgraph

AT = datetime(2026, 1, 1, 12, tzinfo=UTC)

# The tracker table of the record: every kind and bucket mapped, a tag for a Story alone, the
# area, the iteration, the organization and the project set.
MAPPING = (
    "[tracker]\n"
    'name = "azure-devops"\n'
    '"type-feature" = "Epic"\n"type-story" = "Issue"\n"type-bug" = "Bug"\n'
    '"state-backlog" = "To Do"\n"state-in-progress" = "Doing"\n'
    '"state-completed" = "Done"\n"state-removed" = "Removed"\n'
    '"tag-story" = "story"\n'
    'area = "Proj"\niteration = "Proj\\\\Sprint 1"\n'
    'organization = "org"\nproject = "Proj"\n'
)

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
SETUP = (
    ["add", "feature", "A feature", "--criterion", "a criterion"],
    ["add", "story", "A story", "--parent", "F-0001", "--realizes", "1", *CRITERION],
    ["add", "task", "A task", "--parent", "S-0001", "--output", "a file"],
    ["start", "F-0001"],
    [
        *("add", "bug", "A bug", "--observed", "it fails", "--expected", "it runs"),
        *("--steps", "run it", "--seen-on", "0.1.0"),
    ],
    ["remove", "B-0001", "--reason", "not a bug"],
)


@dataclass
class FakeTracker:
    """A tracker that records what it is opened with and each counterpart it creates."""

    opened: list[TrackerAccess] = field(default_factory=list)
    created: list[Counterpart] = field(default_factory=list)

    def open(self, access: TrackerAccess) -> CreateCounterpart:
        """Open the tracker: the access is kept, and the create of this fake given back."""
        self.opened.append(access)
        return self.create

    def create(self, counterpart: Counterpart) -> ExternalName:
        """Keep the counterpart; its name is AB# and its place among those created."""
        self.created.append(counterpart)
        return ExternalName(f"AB#{len(self.created)}")


def run(argv: list[str], cwd: Path, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd at a fixed time, the configuration read, the fake tracker given."""
    return fgraph(
        argv,
        cwd,
        AT,
        load_config=read_config,
        open_tracker=tracker.open,
        wait=lambda _: None,
        width=lambda: None,
    )


def recorded(cwd: Path, mapping: str = MAPPING) -> FakeTracker:
    """A record in cwd with a Feature, a started Story and a removed Bug, the mapping set.

    Returns the fake tracker the record is run with; it has created nothing yet.
    """
    tracker = FakeTracker()
    for argv in SETUP:
        run(argv, cwd, tracker)
    (cwd / ".fgraph" / "config.toml").write_text(mapping, encoding="utf-8")
    return tracker
